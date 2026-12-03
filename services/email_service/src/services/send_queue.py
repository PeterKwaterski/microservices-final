from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Draft
from middleware.internal_auth import CallerContext
from schemas.emails import SendDraftResponse


async def queue_draft_send(
    caller: CallerContext,
    session: AsyncSession,
    draft: Draft,
) -> SendDraftResponse:
    del caller, session, draft
    return SendDraftResponse(message_id=uuid4(), status='queued')