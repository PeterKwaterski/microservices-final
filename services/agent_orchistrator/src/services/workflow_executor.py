from __future__ import annotations

import json
import logging
import re
from typing import Any

from db.models import Workflow
from schemas.workflows import CompiledWorkflow
from services.tools.execution_context import ExecutionContext
from services.tools.registry import invoke_tool

logger = logging.getLogger(__name__)

_TEMPLATE = re.compile(r'\{\{([^}]+)\}\}')


def _resolve_path(ctx: ExecutionContext, path: str) -> Any:
    path = path.strip()
    if path.startswith('event.'):
        return _dig(ctx.event, path[len('event.') :])
    if path.startswith('steps.'):
        return _dig(ctx.step_results, path[len('steps.') :])
    return _dig(ctx.step_results, path)


def _dig(data: Any, dotted: str) -> Any:
    current = data
    for part in dotted.split('.'):
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _resolve_value(ctx: ExecutionContext, value: Any) -> Any:
    if isinstance(value, str):
        if '{{' not in value:
            return value

        def repl(match: re.Match[str]) -> str:
            resolved = _resolve_path(ctx, match.group(1))
            if resolved is None:
                return ''
            if isinstance(resolved, (dict, list)):
                return json.dumps(resolved)
            return str(resolved)

        full_match = _TEMPLATE.fullmatch(value.strip())
        if full_match:
            resolved = _resolve_path(ctx, full_match.group(1))
            return resolved
        return _TEMPLATE.sub(repl, value)
    if isinstance(value, dict):
        return {k: _resolve_value(ctx, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_value(ctx, item) for item in value]
    return value


def _eval_when(ctx: ExecutionContext, expression: str) -> bool:
    expr = expression.strip()
    if not expr:
        return True
    for op in ('!=', '=='):
        if op in expr:
            left, right = expr.split(op, 1)
            left_val = str(_resolve_path(ctx, left.strip()) or left.strip()).lower()
            right_val = right.strip().strip('"').strip("'").lower()
            if op == '!=':
                return left_val != right_val
            return left_val == right_val
    value = _resolve_path(ctx, expr)
    if isinstance(value, str):
        return value.strip().lower() not in ('', 'false', 'no', '0', 'none')
    return bool(value)


async def execute_workflow(workflow: Workflow, ctx: ExecutionContext) -> None:
    if not workflow.compiled_steps:
        raise ValueError('workflow has no compiled steps')
    ctx.workflow_id = workflow.id
    compiled = CompiledWorkflow.model_validate(workflow.compiled_steps)
    ctx.step_results.clear()
    for step in compiled.steps:
        if step.when and not _eval_when(ctx, step.when):
            continue
        inputs = _resolve_value(ctx, step.inputs)
        if not isinstance(inputs, dict):
            inputs = {}
        logger.info(
            'workflow=%s step=%s tool=%s user=%s',
            workflow.id,
            step.id,
            step.tool,
            ctx.caller.user_id,
        )
        result = await invoke_tool(ctx, step.tool, inputs)
        ctx.step_results[step.id] = result
