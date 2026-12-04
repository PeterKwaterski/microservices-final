import asyncio
import logging

from fastapi import APIRouter, BackgroundTasks, Request, Response

from worker.jobs.webhook_ingest import ingest_google_pubsub, ingest_graph_notification

logger = logging.getLogger(__name__)

router = APIRouter()


async def run_graph_ingest(subscription_id: str, payload: dict) -> None:
    try:
        await ingest_graph_notification(subscription_id, payload)
    except Exception:
        logger.exception('graph webhook ingest failed subscription_id=%s', subscription_id)


async def run_google_ingest(payload: dict) -> None:
    try:
        await ingest_google_pubsub(payload)
    except Exception:
        logger.exception('google pubsub ingest failed')


def schedule_graph_ingest(subscription_id: str, payload: dict) -> None:
    asyncio.create_task(run_graph_ingest(subscription_id, payload))


def schedule_google_ingest(payload: dict) -> None:
    asyncio.create_task(run_google_ingest(payload))


@router.post('/webhooks/microsoft/graph')
async def microsoft_graph_webhook(request: Request, background_tasks: BackgroundTasks):
    validation_token = request.query_params.get('validationToken')
    if validation_token:
        return Response(content=validation_token, media_type='text/plain')

    payload = await request.json()
    values = payload.get('value', []) or []
    subscription_id = None
    if values:
        subscription_id = values[0].get('subscriptionId')
    if subscription_id:
        background_tasks.add_task(schedule_graph_ingest, subscription_id, payload)
    else:
        logger.warning('graph webhook missing subscriptionId')
    return Response(status_code=202)


@router.post('/webhooks/google/pubsub')
async def google_pubsub_webhook(request: Request, background_tasks: BackgroundTasks):
    payload = await request.json()
    background_tasks.add_task(schedule_google_ingest, payload)
    return Response(status_code=204)