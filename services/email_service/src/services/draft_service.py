from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext
from schemas.emails import CreateDraftRequest, DraftResponse, SendDraftResponse


async def create_draft(
    caller: CallerContext,
    session: AsyncSession,
    body: CreateDraftRequest,
) -> DraftResponse:
    raise NotImplementedError


async def send_draft(
    caller: CallerContext,
    session: AsyncSession,
    draft_id: UUID,
) -> SendDraftResponse:
    raise NotImplementedError