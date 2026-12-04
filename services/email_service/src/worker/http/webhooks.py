import logging

from fastapi import APIRouter, Request, Response

from worker.jobs.webhook_ingest import ingest_google_pubsub, ingest_graph_notification

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post('/webhooks/microsoft/graph')
async def microsoft_graph_webhook(request: Request):
    validation_token = request.query_params.get('validationToken')
    if validation_token:
        return Response(content=validation_token, media_type='text/plain')

    payload = await request.json()
    values = payload.get('value', []) or []
    subscription_id = None
    if values:
        subscription_id = values[0].get('subscriptionId')
    if subscription_id:
        await ingest_graph_notification(subscription_id, payload)
    else:
        logger.warning('graph webhook missing subscriptionId')
    return Response(status_code=202)


@router.post('/webhooks/google/pubsub')
async def google_pubsub_webhook(request: Request):
    payload = await request.json()
    await ingest_google_pubsub(payload)
    return Response(status_code=204)