import logging

from fastapi import APIRouter, Request, Response

from worker.jobs.delta_sync import run_teams_delta_sweep

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post('/webhooks/microsoft/teams')
async def teams_webhook(request: Request):
    query = request.query_params
    if 'validationToken' in query:
        return Response(content=query['validationToken'], media_type='text/plain')
    body = await request.json()
    notifications = body.get('value') or []
    if notifications:
        logger.info('teams webhook notifications=%s', len(notifications))
        await run_teams_delta_sweep()
    return {'status': 'ok'}
