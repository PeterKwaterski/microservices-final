from fastapi import APIRouter, Depends

from middleware.internal_auth import CallerContext, require_caller
from db.session import get_db

router = APIRouter()
protected = APIRouter(prefix='/draft', tags=['emails'], dependencies=[Depends(require_caller)])

router.include_router(protected)

@protected.post('/create')
async def create_draft(caller: CallerContext=Depends(require_caller)):
    pass

@protected.post('/send')
async def send_draft(caller: CallerContext=Depends(require_caller), draft_id: str | None=None):
    pass