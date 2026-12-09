import logging
from typing import Any

from services.mcp.connection_manager import get_connection_manager
from services.tools.execution_context import ExecutionContext

logger = logging.getLogger(__name__)


async def invoke_mcp_tool(
    ctx: ExecutionContext,
    tool_name: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    manager = get_connection_manager()
    return await manager.call_tool(ctx.caller.user_id, tool_name, inputs)
