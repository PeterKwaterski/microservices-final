from unittest.mock import AsyncMock, patch

import pytest

from middleware.internal_auth import CallerContext
from services.tools.execution_context import ExecutionContext
from services.tools.github_tools import _match_repo, tool_plan_issue

pytestmark = pytest.mark.unit

REPOS = ['PeterKwaterski/microservices-final', 'PeterKwaterski/toml-final-project']


def test_match_repo_accepts_only_granted_repos():
    assert _match_repo('peterkwaterski/MICROSERVICES-final', REPOS) == REPOS[0]
    assert _match_repo('someone/else', REPOS) is None
    assert _match_repo(None, REPOS) is None
    # With a single grant there is nothing to infer.
    assert _match_repo(None, REPOS[:1]) == REPOS[0]


@pytest.mark.asyncio
async def test_plan_issue_skips_when_no_repos_granted():
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email=None, authorization=None),
        event={'email_id': '00000000-0000-0000-0000-000000000001'},
    )
    with patch('services.tools.github_tools._granted_repos', new=AsyncMock(return_value=[])):
        plan = await tool_plan_issue(ctx, {'source': 'email'})
    assert plan['should_create'] is False
    assert plan['reason'] == 'no GitHub repos granted'


@pytest.mark.asyncio
async def test_plan_issue_rejects_ungranted_repo_choice():
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email=None, authorization=None),
        event={'chat_id': 'c1', 'message_id': '00000000-0000-0000-0000-000000000002'},
    )
    llm = AsyncMock()
    llm.plan_issue.return_value = {
        'should_create': True, 'repo': 'evil/repo', 'title': 'Do it', 'body': '', 'reason': 'asked',
    }
    with (
        patch('services.tools.github_tools._granted_repos', new=AsyncMock(return_value=REPOS)),
        patch('services.tools.github_tools._teams_conversation', new=AsyncMock(return_value='...')),
        patch('services.tools.github_tools.context_client.query_context', new=AsyncMock()),
        patch('services.tools.github_tools.get_llm_provider', return_value=llm),
    ):
        plan = await tool_plan_issue(ctx, {})
    assert plan['source_channel'] == 'teams'
    assert plan['should_create'] is False
    assert plan['reason'] == 'could not tell which repo'
