import json
import logging
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from config import GITHUB_MCP_SSE_URL, SLACK_MCP_SSE_URL
from db.session import async_session_factory, _ensure_engine
from repositories import mcp_repo

logger = logging.getLogger(__name__)

_manager: ConnectionManager | None = None


class ConnectionManager:
    async def discover_tools(
        self, session: AsyncSession, connection_id: UUID, user_id: str
    ) -> list[dict[str, Any]]:
        conn = await mcp_repo.get_connection(session, user_id, connection_id)
        if conn is None:
            return []
        if conn.catalog_id == 'builtin_email':
            catalog = await mcp_repo.get_catalog_item(session, conn.catalog_id)
            return list(catalog.builtin_tools) if catalog else []
        config = mcp_repo.decrypt_config(conn.encrypted_config)
        sse_url = conn.endpoint_url or config.get('sse_url') or _default_sse(conn.catalog_id)
        if not sse_url:
            return _placeholder_manifest(conn.catalog_id)
        try:
            tools = await _list_mcp_tools_sse(sse_url, config)
            conn.tool_manifest = tools
            await session.flush()
            return tools
        except Exception:
            logger.exception('MCP tool discovery failed connection=%s', connection_id)
            return _placeholder_manifest(conn.catalog_id)

    async def call_tool(
        self, user_id: str, tool_name: str, inputs: dict[str, Any]
    ) -> dict[str, Any]:
        if not tool_name.startswith('mcp.'):
            raise ValueError(f'not an mcp tool: {tool_name}')
        parts = tool_name.split('.', 2)
        if len(parts) < 3:
            raise ValueError(f'invalid mcp tool name {tool_name}')
        catalog_id, mcp_tool = parts[1], parts[2]
        _ensure_engine()
        assert async_session_factory is not None
        async with async_session_factory() as session:
            connections = await mcp_repo.list_user_connections(session, user_id)
            conn = next(
                (c for c in connections if c.catalog_id == catalog_id and c.enabled),
                None,
            )
            if conn is None:
                raise ValueError(f'no enabled connection for {catalog_id}')
            config = mcp_repo.decrypt_config(conn.encrypted_config)
            sse_url = conn.endpoint_url or config.get('sse_url') or _default_sse(catalog_id)
            if not sse_url:
                return {
                    'status': 'skipped',
                    'reason': f'MCP server URL not configured for {catalog_id}',
                    'tool': mcp_tool,
                    'inputs': inputs,
                }
            return await _call_mcp_tool_sse(sse_url, config, mcp_tool, inputs)


def _default_sse(catalog_id: str) -> str:
    if catalog_id == 'github':
        return GITHUB_MCP_SSE_URL
    if catalog_id == 'slack':
        return SLACK_MCP_SSE_URL
    return ''


def _placeholder_manifest(catalog_id: str) -> list[dict[str, str]]:
    if catalog_id == 'github':
        return [
            {'name': 'create_issue', 'description': 'Create a GitHub issue'},
            {'name': 'list_pull_requests', 'description': 'List pull requests'},
        ]
    if catalog_id == 'slack':
        return [{'name': 'post_message', 'description': 'Post a Slack channel message'}]
    return [{'name': 'invoke', 'description': 'Generic MCP tool'}]


async def _list_mcp_tools_sse(sse_url: str, config: dict[str, Any]) -> list[dict[str, Any]]:
    from mcp import ClientSession
    from mcp.client.sse import sse_client

    headers = _auth_headers(config)
    async with sse_client(sse_url, headers=headers) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            return [
                {'name': tool.name, 'description': tool.description or ''}
                for tool in listed.tools
            ]


async def _call_mcp_tool_sse(
    sse_url: str,
    config: dict[str, Any],
    tool_name: str,
    inputs: dict[str, Any],
) -> dict[str, Any]:
    from mcp import ClientSession
    from mcp.client.sse import sse_client

    headers = _auth_headers(config)
    async with sse_client(sse_url, headers=headers) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, inputs)
            content = []
            for block in result.content:
                text = getattr(block, 'text', None)
                if text:
                    content.append(text)
            return {'content': content, 'isError': bool(result.isError)}


def _auth_headers(config: dict[str, Any]) -> dict[str, str]:
    headers: dict[str, str] = {}
    extra = config.get('headers')
    if isinstance(extra, dict):
        headers.update({str(k): str(v) for k, v in extra.items()})
    token = config.get('api_token') or config.get('bot_token')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    return headers


def get_connection_manager() -> ConnectionManager:
    global _manager
    if _manager is None:
        _manager = ConnectionManager()
    return _manager