import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

import config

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
        background_tasks.add_task(run_graph_ingest, subscription_id, payload)
    else:
        logger.warning('graph webhook missing subscriptionId')
    return Response(status_code=202)


def verify_pubsub_push(authorization: str | None) -> None:
    """Check the Google-signed ID token Pub/Sub attaches when push authentication is enabled."""
    audience = config.GOOGLE_PUBSUB_PUSH_AUDIENCE
    if not audience:
        return  # authentication not configured on the subscription
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='missing push token')
    try:
        claims = id_token.verify_oauth2_token(
            authorization.removeprefix('Bearer '), google_requests.Request(), audience=audience
        )
    except ValueError as e:
        raise HTTPException(status_code=401, detail='invalid push token') from e
    expected = config.GOOGLE_PUBSUB_PUSH_SERVICE_ACCOUNT
    if expected and (claims.get('email') != expected or not claims.get('email_verified')):
        raise HTTPException(status_code=401, detail='unexpected push sender')


@router.post('/webhooks/google/pubsub')
async def google_pubsub_webhook(request: Request, background_tasks: BackgroundTasks):
    verify_pubsub_push(request.headers.get('authorization'))
    payload = await request.json()
    background_tasks.add_task(run_google_ingest, payload)
    return Response(status_code=204)
