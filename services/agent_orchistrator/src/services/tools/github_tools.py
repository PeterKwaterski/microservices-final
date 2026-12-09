import logging
from typing import Any
from uuid import UUID

import httpx2

from clients import context_client, email_client, teams_client
from clients.llm.openai_provider import get_llm_provider
from config import GITHUB_SERVICE_URL
from middleware.internal_auth import CallerContext
from services.tools.execution_context import ExecutionContext

logger = logging.getLogger(__name__)

def _headers(caller: CallerContext) -> dict[str, str]:
    h = {'X-User-Id': caller.user_id}
    if caller.email:
        h['X-User-Email'] = caller.email
    return h


async def tool_create_issue(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=60.0) as client:
        r = await client.post('/github/issues', json=inputs, headers=_headers(ctx.caller))
        r.raise_for_status()
        return r.json()


async def _granted_repos(caller: CallerContext) -> list[str]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=30.0) as client:
        r = await client.get('/github/repos/granted', headers=_headers(caller))
        r.raise_for_status()
        return [f"{g['owner']}/{g['repo']}" for g in r.json().get('items', [])]


async def _email_conversation(caller: CallerContext, email_id: UUID) -> str:
    thread = await email_client.get_thread_by_email_id(caller, email_id)
    return get_llm_provider().thread_text(thread)


async def _teams_conversation(caller: CallerContext, message_id: str, chat_id: str | None) -> str:
    message = await teams_client.get_message(caller, UUID(message_id))
    history = await teams_client.list_chat_messages(caller, chat_id or message.chat_id)
    if not any(str(m.get('message_id')) == message_id for m in history):
        history.append({'from_address': message.from_address, 'body_text': message.body_text})
    return '\n'.join(
        f"---\nFrom: {m.get('from_address') or 'unknown'}\n{(m.get('body_text') or '')[:2000]}"
        for m in history
    )


def _match_repo(choice: str | None, repos: list[str]) -> str | None:
    if choice:
        for repo in repos:
            if repo.lower() == choice.strip().lower():
                return repo
    return repos[0] if len(repos) == 1 else None


async def tool_plan_issue(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    """Decide whether the triggering email/Teams message asks for an issue, and where."""
    source = str(inputs.get('source') or ('teams' if ctx.event.get('chat_id') else 'email'))
    if source == 'teams':
        source_id = str(inputs.get('message_id') or ctx.event.get('message_id'))
    else:
        source_id = str(inputs.get('email_id') or ctx.event.get('email_id'))
    result: dict[str, Any] = {
        'should_create': False, 'owner': None, 'repo': None, 'title': '', 'body': '',
        'source_channel': source, 'source_id': source_id,
    }
    repos = await _granted_repos(ctx.caller)
    if not repos:
        return {**result, 'reason': 'no GitHub repos granted'}
    if source == 'teams':
        conversation = await _teams_conversation(ctx.caller, source_id, ctx.event.get('chat_id'))
    else:
        conversation = await _email_conversation(ctx.caller, UUID(source_id))
    try:
        memory = await context_client.query_context(ctx.caller, conversation[-4000:])
        prompt_block = memory.prompt_block
    except context_client.ContextClientError:
        prompt_block = ''
    plan = await get_llm_provider().plan_issue(
        conversation=conversation,
        repos=repos,
        channel='Microsoft Teams chat' if source == 'teams' else 'email thread',
        prompt_block=prompt_block,
        guidance=str(inputs.get('guidance') or ''),
    )
    repo = _match_repo(plan['repo'], repos)
    should = bool(plan['should_create'] and plan['title'] and repo)
    reason = plan['reason'] if repo or not plan['should_create'] else 'could not tell which repo'
    logger.info(
        'issue plan source=%s id=%s should_create=%s repo=%s reason=%s',
        source, source_id, should, repo, reason,
    )
    owner, _, name = (repo or '/').partition('/')
    return {
        **result,
        'should_create': should,
        'owner': owner or None,
        'repo': name or None,
        'title': plan['title'],
        'body': plan['body'],
        'reason': reason,
    }


async def tool_list_issues(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=60.0) as client:
        r = await client.get('/github/issues', params=inputs, headers=_headers(ctx.caller))
        r.raise_for_status()
        return {'items': r.json().get('items', [])}


async def tool_aggregate_stats(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=30.0) as client:
        r = await client.get('/github/stats', headers=_headers(ctx.caller))
        r.raise_for_status()
        return r.json()


GITHUB_TOOLS = {
    'github.plan_issue': tool_plan_issue,
    # Older name kept so previously compiled workflows still run.
    'github.plan_issue_from_email': tool_plan_issue,
    'github.create_issue': tool_create_issue,
    'github.list_issues': tool_list_issues,
    'github.aggregate_stats': tool_aggregate_stats,
}


# Shown to the workflow compiler (name -> description), so it can plan GitHub steps.
GITHUB_TOOL_DESCRIPTIONS = {
    'github.plan_issue': (
        'Read the triggering email thread or Teams chat and decide if it asks for a GitHub '
        'issue; picks the repo from the user\'s granted repos using the conversation and '
        'memory. inputs: {"source": "email"|"teams", "email_id"/"message_id": from the event, '
        '"guidance": optional}. Returns should_create, owner, repo, title, body, source_channel, '
        'source_id. Gate the create step with when: "steps.<this id>.should_create".'
    ),
    'github.create_issue': (
        'Create an issue in a repo the user granted. inputs: {"owner", "repo", "title", '
        '"body", "source_channel", "source_id"}; take every field from a github.plan_issue '
        'step via templates (do not hardcode the repo unless the user names one).'
    ),
    'github.list_issues': 'List synced GitHub issues. inputs: optional {"owner", "repo", "state"}.',
}
