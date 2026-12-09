from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from config import CRON_SECRET
from db.session import get_db
from services.schedule_runner import run_due_scheduled_workflows

router = APIRouter()


@router.post('/cron/workflows/run')
async def cron_run_workflows(
    user_id: str | None = None,
    authorization: str | None = Header(None),
    session: AsyncSession = Depends(get_db),
):
    token = ''
    if authorization and authorization.lower().startswith('bearer '):
        token = authorization[7:].strip()
    if not CRON_SECRET or token != CRON_SECRET:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid cron secret')
    ran = await run_due_scheduled_workflows(session, user_id=user_id)
    return {'workflows_ran': ran}
