import json
from typing import Any
from uuid import UUID

from clients.llm.openai_provider import get_llm_provider
from db.session import async_session_factory, _ensure_engine
from repositories import briefing_repo
from services.tools.execution_context import ExecutionContext


async def tool_merge_channel_stats(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    email = ctx.step_results.get('stats')
    if isinstance(email, dict) and email:
        merged['email'] = email
    teams_step = ctx.step_results.get('teams_stats') or {}
    if isinstance(teams_step, dict):
        teams = teams_step.get('teams', teams_step)
        if teams:
            merged['teams'] = teams
    github_step = ctx.step_results.get('github_stats') or {}
    if isinstance(github_step, dict) and github_step:
        merged['github'] = github_step
    return merged


async def tool_narrative_briefing(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    stats = inputs.get('stats') or ctx.step_results.get('stats') or {}
    if 'teams' not in stats and ctx.step_results.get('teams_stats'):
        stats = {**stats, 'teams': ctx.step_results['teams_stats']}
    if 'github' not in stats and ctx.step_results.get('github_stats'):
        stats = {**stats, 'github': ctx.step_results['github_stats']}
    prompt_block = str(inputs.get('prompt_block') or '')
    llm = get_llm_provider()
    narrative = await llm.generate_briefing_narrative(
        stats=stats,
        prompt_block=prompt_block,
    )
    return {'narrative_markdown': narrative}


async def tool_save_snapshot(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    narrative = str(inputs.get('narrative_markdown') or '')
    payload = inputs.get('structured_payload') or {}
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            payload = {'raw': payload}
    _ensure_engine()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        row = await briefing_repo.save_snapshot(
            session,
            user_id=ctx.caller.user_id,
            workflow_id=ctx.workflow_id,
            narrative_markdown=narrative,
            structured_payload=payload if isinstance(payload, dict) else {'data': payload},
        )
        await session.commit()
        return {'snapshot_id': str(row.id), 'generated_at': row.generated_at.isoformat()}