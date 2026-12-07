from sqlalchemy.ext.asyncio import AsyncSession

from repositories import mcp_repo


async def resolved_tool_catalog(session: AsyncSession, user_id: str) -> list[dict[str, str]]:
    catalog = await mcp_repo.list_catalog(session)
    tools: list[dict[str, str]] = []
    for item in catalog:
        if item.id == 'builtin_email':
            for tool in item.builtin_tools or []:
                if isinstance(tool, dict) and tool.get('name'):
                    tools.append(
                        {
                            'name': str(tool['name']),
                            'description': str(tool.get('description') or ''),
                        }
                    )
    connections = await mcp_repo.list_user_connections(session, user_id)
    for conn in connections:
        if not conn.enabled:
            continue
        prefix = conn.catalog_id
        for tool in conn.tool_manifest or []:
            if isinstance(tool, dict) and tool.get('name'):
                tools.append(
                    {
                        'name': f'mcp.{prefix}.{tool["name"]}',
                        'description': str(tool.get('description') or ''),
                    }
                )
    return tools