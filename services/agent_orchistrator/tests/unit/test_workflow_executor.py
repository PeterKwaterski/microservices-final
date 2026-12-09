from unittest.mock import AsyncMock, patch

import pytest

from middleware.internal_auth import CallerContext
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import _eval_when, _resolve_value


pytestmark = pytest.mark.unit


def test_resolve_event_template():
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email='a@b.com', authorization=None),
        event={'email_id': 'abc'},
    )
    assert _resolve_value(ctx, '{{event.email_id}}') == 'abc'


def test_eval_when_not_equal():
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email=None, authorization=None),
        event={},
        step_results={'s1': {'category': 'junk'}},
    )
    assert _eval_when(ctx, 'steps.s1.category != needs_attention') is True


@pytest.mark.asyncio
async def test_execute_workflow_calls_tools_in_order():
    from db.models import Workflow
    from services.workflow_executor import execute_workflow

    workflow = Workflow(
        user_id='u1',
        name='test',
        instructions='',
        trigger_type='manual',
        priority=1,
        enabled=True,
        compiled_steps={
            'version': 1,
            'tools_available': ['email.get'],
            'steps': [
                {'id': 's1', 'type': 'tool', 'tool': 'email.get', 'inputs': {'email_id': '{{event.email_id}}'}},
            ],
        },
    )
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email='m@example.com', authorization=None),
        event={'email_id': '11111111-1111-4111-8111-111111111111'},
    )
    with patch('services.workflow_executor.invoke_tool', new=AsyncMock(return_value={'ok': True})) as inv:
        await execute_workflow(workflow, ctx)
    inv.assert_awaited_once()
    assert ctx.step_results['s1']['ok'] is True


@pytest.mark.parametrize(
    ('should_create', 'expression', 'expected'),
    [
        (True, 'steps.plan.should_create', True),
        (False, 'steps.plan.should_create', False),
        (True, 'steps.plan.should_create == true', True),
        (True, 'steps.plan.should_create == True', True),
        (False, 'steps.plan.should_create == true', False),
    ],
)
def test_eval_when_boolean_gates(should_create, expression, expected):
    # Compiled plans gate github.create_issue on the planner's should_create flag; the
    # compiler may write the condition bare or as == true/True.
    ctx = ExecutionContext(
        caller=CallerContext(user_id='u1', email=None, authorization=None),
        event={},
        step_results={'plan': {'should_create': should_create}},
    )
    assert _eval_when(ctx, expression) is expected
