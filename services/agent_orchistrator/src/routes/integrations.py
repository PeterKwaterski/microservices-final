from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import UserMcpConnection
from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from repositories import mcp_repo
from schemas.workflows import McpCatalogItem, McpConnectionCreate, McpConnectionResponse
from services.mcp.connection_manager import get_connection_manager

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


@protected.get('/integrations/mcp/catalog', response_model=list[McpCatalogItem])
async def list_catalog_route(session: AsyncSession = Depends(get_db)):
    rows = await mcp_repo.list_catalog(session)
    return [
        McpCatalogItem(
            id=row.id,
            display_name=row.display_name,
            description=row.description,
            connector_type=row.connector_type,
            config_schema=row.config_schema,
            builtin_tools=row.builtin_tools,
        )
        for row in rows
        if row.id != 'builtin_email'
    ]


@protected.get('/integrations/mcp', response_model=list[McpConnectionResponse])
async def list_connections_route(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    rows = await mcp_repo.list_user_connections(session, caller.user_id)
    return [
        McpConnectionResponse(
            id=row.id,
            catalog_id=row.catalog_id,
            display_name=row.display_name,
            endpoint_url=row.endpoint_url,
            enabled=row.enabled,
            tool_manifest=row.tool_manifest,
        )
        for row in rows
    ]


@protected.post('/integrations/mcp', response_model=McpConnectionResponse, status_code=201)
async def create_connection_route(
    body: McpConnectionCreate,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    catalog = await mcp_repo.get_catalog_item(session, body.catalog_id)
    if catalog is None:
        raise HTTPException(status_code=404, detail='Unknown catalog item')
    encrypted = None
    if body.config:
        encrypted = mcp_repo.encrypt_config(body.config)
    row = await mcp_repo.insert_connection(
        session,
        UserMcpConnection(
            user_id=caller.user_id,
            catalog_id=body.catalog_id,
            display_name=body.display_name,
            endpoint_url=body.endpoint_url,
            encrypted_config=encrypted,
            enabled=body.enabled,
        ),
    )
    manager = get_connection_manager()
    await manager.discover_tools(session, row.id, caller.user_id)
    return McpConnectionResponse(
        id=row.id,
        catalog_id=row.catalog_id,
        display_name=row.display_name,
        endpoint_url=row.endpoint_url,
        enabled=row.enabled,
        tool_manifest=row.tool_manifest,
    )


@protected.delete('/integrations/mcp/{connection_id}', status_code=204)
async def delete_connection_route(
    connection_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    ok = await mcp_repo.delete_connection(session, caller.user_id, connection_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Connection not found')


@protected.post('/integrations/mcp/{connection_id}/test')
async def test_connection_route(
    connection_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    manager = get_connection_manager()
    tools = await manager.discover_tools(session, connection_id, caller.user_id)
    return {'tools': tools}


router.include_router(protected)