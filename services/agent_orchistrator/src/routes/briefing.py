from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from repositories import briefing_repo
from schemas.workflows import BriefingLatestResponse
from services.workflow_seed import ensure_system_workflows

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


@protected.get('/briefing/latest', response_model=BriefingLatestResponse)
async def latest_briefing_route(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    await ensure_system_workflows(session, caller.user_id)
    row = await briefing_repo.latest_for_user(session, caller.user_id)
    if row is None:
        return BriefingLatestResponse(
            narrative_markdown='No briefing yet. Run the Daily briefing workflow or wait for the schedule.',
            structured_payload={},
            generated_at=None,
        )
    return BriefingLatestResponse(
        narrative_markdown=row.narrative_markdown,
        structured_payload=row.structured_payload,
        generated_at=row.generated_at,
    )


router.include_router(protected)
