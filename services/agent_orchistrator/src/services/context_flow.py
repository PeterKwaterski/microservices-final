import json
import logging
from datetime import datetime, timezone

from clients import context_client
from middleware.internal_auth import CallerContext
from schemas.context import ContextQueryResponse, FactSource, FactsProposedEvent, ProposedFact
from schemas.emails import EmailDetail, ThreadResponse
from worker.kafka.producer import get_producer, publish_event

from config import KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED

logger = logging.getLogger(__name__)


def build_query_text_from_email(email: EmailDetail) -> str:
    summary = email.summary
    body = (email.body_text or email.body_html or summary.snippet or '')[:4000]
    return (
        f'Subject: {summary.subject}\n'
        f'From: {summary.from_address}\n'
        f'To: {summary.to}\n'
        f'Body excerpt:\n{body}'
    )


def build_query_text_from_thread(thread: ThreadResponse) -> str:
    parts: list[str] = []
    for msg in thread.messages:
        s = msg.summary
        body = (msg.body_text or msg.body_html or s.snippet or '')[:2000]
        parts.append(
            f'From: {s.from_address}\nTo: {s.to}\nSubject: {s.subject}\n{body}'
        )
    return '\n---\n'.join(parts)


async def fetch_context_for_email(caller: CallerContext, email: EmailDetail) -> ContextQueryResponse:
    try:
        return await context_client.query_context(
            caller,
            build_query_text_from_email(email),
        )
    except context_client.ContextClientError as e:
        logger.warning('context query failed: %s', e.message)
        return ContextQueryResponse()


async def fetch_context_for_thread(caller: CallerContext, thread: ThreadResponse) -> ContextQueryResponse:
    try:
        return await context_client.query_context(
            caller,
            build_query_text_from_thread(thread),
        )
    except context_client.ContextClientError as e:
        logger.warning('context query failed: %s', e.message)
        return ContextQueryResponse()


async def publish_proposed_facts(
    caller: CallerContext,
    *,
    source: FactSource,
    source_id: str,
    facts: list[ProposedFact],
    mailbox_email: str | None = None,
) -> None:
    if not facts:
        return
    event = FactsProposedEvent(
        user_id=caller.user_id,
        source=source,
        source_id=source_id,
        mailbox_email=mailbox_email,
        occurred_at=datetime.now(timezone.utc).isoformat(),
        facts=facts,
    )
    payload = json.dumps(event.model_dump(mode='json')).encode('utf-8')
    try:
        producer = await get_producer()
        await publish_event(
            producer,
            topic=KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED,
            key=caller.user_id,
            value=payload,
        )
    except Exception:
        logger.exception('failed to publish context.facts.proposed source_id=%s', source_id)