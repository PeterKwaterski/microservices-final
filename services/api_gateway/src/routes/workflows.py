from fastapi import APIRouter, Body, Depends, Header, HTTPException, status

from config import AGENT_ORCHESTRATOR_URL, CRON_SECRET
from middleware.authentication import get_current_user
from schemas.emails import UserContext
from services.orchestrator_gateway import proxy_empty, proxy_json
from clients.http_pool import pooled_client

router = APIRouter()
protected = APIRouter(dependencies=[Depends(get_current_user)])
public_cron = APIRouter()

@protected.get('/workflows')
async def list_workflows(current_user: UserContext = Depends(get_current_user)):
    return await proxy_json(current_user, 'GET', '/workflows')


@protected.post('/workflows', status_code=201)
async def create_workflow(
    body: dict = Body(...),
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'POST', '/workflows', json=body)


@protected.patch('/workflows/{workflow_id}')
async def update_workflow(
    workflow_id: str,
    body: dict = Body(...),
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'PATCH', f'/workflows/{workflow_id}', json=body)


@protected.delete('/workflows/{workflow_id}', status_code=204)
async def delete_workflow(
    workflow_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    await proxy_empty(current_user, 'DELETE', f'/workflows/{workflow_id}')


@protected.post('/workflows/{workflow_id}/compile')
async def compile_workflow(
    workflow_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'POST', f'/workflows/{workflow_id}/compile')


@protected.post('/workflows/{workflow_id}/run')
async def run_workflow(
    workflow_id: str,
    body: dict = Body(default_factory=dict),
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'POST', f'/workflows/{workflow_id}/run', json=body)


@protected.get('/integrations/mcp/catalog')
async def mcp_catalog(current_user: UserContext = Depends(get_current_user)):
    return await proxy_json(current_user, 'GET', '/integrations/mcp/catalog')


@protected.get('/integrations/mcp')
async def mcp_connections(current_user: UserContext = Depends(get_current_user)):
    return await proxy_json(current_user, 'GET', '/integrations/mcp')


@protected.post('/integrations/mcp', status_code=201)
async def create_mcp(
    body: dict = Body(...),
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'POST', '/integrations/mcp', json=body)


@protected.delete('/integrations/mcp/{connection_id}', status_code=204)
async def delete_mcp(
    connection_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    await proxy_empty(current_user, 'DELETE', f'/integrations/mcp/{connection_id}')


@protected.post('/integrations/mcp/{connection_id}/test')
async def test_mcp(
    connection_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(
        current_user, 'POST', f'/integrations/mcp/{connection_id}/test'
    )


@protected.get('/briefing/latest')
async def briefing_latest(current_user: UserContext = Depends(get_current_user)):
    return await proxy_json(current_user, 'GET', '/briefing/latest')


@protected.get('/memory/facts')
async def memory_facts(
    page: int = 1,
    page_size: int = 50,
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(
        current_user,
        'GET',
        '/memory/facts',
        params={'page': page, 'page_size': page_size},
    )


@protected.post('/memory/facts/{fact_id}/deactivate', status_code=204)
async def memory_deactivate(
    fact_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    await proxy_empty(
        current_user, 'POST', f'/memory/facts/{fact_id}/deactivate'
    )


@protected.post('/memory/command')
async def memory_command(
    body: dict = Body(...),
    current_user: UserContext = Depends(get_current_user),
):
    return await proxy_json(current_user, 'POST', '/memory/command', json=body)


@public_cron.post('/cron/workflows/run')
async def cron_workflows(
    user_id: str | None = None,
    authorization: str | None = Header(None),
):
    token = ''
    if authorization and authorization.lower().startswith('bearer '):
        token = authorization[7:].strip()
    if not CRON_SECRET or token != CRON_SECRET:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid cron secret')
    async with pooled_client(
        base_url=AGENT_ORCHESTRATOR_URL,
        timeout=30.0,
    ) as client:
        response = await client.post(
            '/cron/workflows/run',
            params={'user_id': user_id} if user_id else None,
            headers={'Authorization': f'Bearer {CRON_SECRET}'},
        )
        if response.status_code >= 400:
            raise HTTPException(status_code=response.status_code, detail=response.text)
        return response.json()


router.include_router(protected)
router.include_router(public_cron)
