from collections.abc import Awaitable, Callable
from typing import Any

from services.tools import briefing_tools, email_tools, mcp_tools
from services.tools.execution_context import ExecutionContext

ToolHandler = Callable[[ExecutionContext, dict[str, Any]], Awaitable[dict[str, Any]]]

BUILTIN_TOOLS: dict[str, ToolHandler] = {
    'email.get': email_tools.tool_email_get,
    'email.classify_and_extract': email_tools.tool_classify_and_extract,
    'email.publish_facts': email_tools.tool_publish_facts,
    'email.apply_category': email_tools.tool_apply_category,
    'email.list_summaries': email_tools.tool_list_summaries,
    'email.aggregate_stats': email_tools.tool_aggregate_stats,
    'context.query': email_tools.tool_context_query,
    'llm.narrative_briefing': briefing_tools.tool_narrative_briefing,
    'briefing.save_snapshot': briefing_tools.tool_save_snapshot,
}


async def invoke_tool(
    ctx: ExecutionContext,
    tool_name: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    if tool_name in BUILTIN_TOOLS:
        return await BUILTIN_TOOLS[tool_name](ctx, inputs)
    return await mcp_tools.invoke_mcp_tool(ctx, tool_name, inputs)