from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from repositories import messages_repo, outbox_repo


def _parse_graph_message(msg: dict) -> tuple[str, str | None, str, datetime]:
    pid = msg.get('id') or ''
    from_a = ((msg.get('from') or {}).get('user') or {}).get('displayName')
    body = ((msg.get('body') or {}).get('content')) or ''
    created = msg.get('createdDateTime') or datetime.utcnow().isoformat()
    try:
        received = datetime.fromisoformat(created.replace('Z', '+00:00'))
    except ValueError:
        received = datetime.utcnow()
    return pid, from_a, body, received


async def ingest_chat_messages(
    session: AsyncSession,
    *,
    user_id: str,
    account_key: str,
    chat_id: str,
    graph_messages: list[dict],
) -> int:
    new_count = 0
    for msg in graph_messages:
        pid, from_a, body, received = _parse_graph_message(msg)
        if not pid:
            continue
        message_id, inserted = await messages_repo.upsert_message(
            session,
            user_id=user_id,
            chat_id=chat_id,
            provider_message_id=pid,
            from_address=from_a,
            body_text=body[:8000],
            received_at=received,
        )
        if inserted:
            await outbox_repo.enqueue_ingested(
                session,
                user_id=user_id,
                account_key=account_key,
                chat_id=chat_id,
                message_id=str(message_id),
                provider_message_id=pid,
            )
            new_count += 1
    return new_count
