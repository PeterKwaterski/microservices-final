import json
import logging
from uuid import UUID

from config import DRAFT_SEND_MAX_RETRIES, KAFKA_TOPIC_DRAFT_SEND_DLQ
from db.session import async_session_factory
from repositories.drafts_repo import (
    get_draft,
    mark_draft_send_failed,
    mark_draft_send_sent,
    update_draft_fields,
)
from schemas.emails import DraftSendOverrides
from services.send_queue import send_draft_for_user
from worker.jobs.common import mailbox_advisory_lock
from worker.kafka.producer import get_producer, publish_event

logger = logging.getLogger(__name__)


async def handle_draft_send(payload: dict, *, attempt: int = 1) -> None:
    user_id = payload.get('user_id')
    draft_id_raw = payload.get('draft_id')
    overrides_data = payload.get('overrides')
    if not user_id or not draft_id_raw:
        logger.warning('draft.send missing fields payload=%s', payload)
        return

    draft_id = UUID(str(draft_id_raw))
    overrides = (
        DraftSendOverrides.model_validate(overrides_data) if overrides_data else None
    )

    async with async_session_factory() as session:
        draft = await get_draft(session, user_id, draft_id)
        if draft is None:
            logger.warning('draft.send unknown draft_id=%s user=%s', draft_id, user_id)
            return
        if draft.send_status == 'sent':
            return

        mailbox_email = draft.to_address or ''
        lock_email = mailbox_email or f'draft:{draft_id}'
        async with mailbox_advisory_lock(session, user_id, lock_email):
            if draft.send_status == 'sent':
                return
            if overrides is not None and overrides.model_dump(exclude_none=True):
                updated = await update_draft_fields(session, user_id, draft_id, overrides)
                if updated is not None:
                    draft = updated

            try:
                provider_message_id = await send_draft_for_user(
                    session, user_id, draft, overrides
                )
                await mark_draft_send_sent(
                    session, draft, provider_message_id=provider_message_id
                )
                await session.commit()
            except Exception as e:
                await session.rollback()
                if attempt >= DRAFT_SEND_MAX_RETRIES:
                    draft = await get_draft(session, user_id, draft_id)
                    if draft is not None:
                        await mark_draft_send_failed(session, draft, error=str(e))
                        await session.commit()
                    producer = await get_producer()
                    await publish_event(
                        producer,
                        topic=KAFKA_TOPIC_DRAFT_SEND_DLQ,
                        key=user_id,
                        value=json.dumps(payload).encode('utf-8'),
                    )
                    logger.exception('draft.send moved to dlq draft_id=%s', draft_id)
                    return
                raise
