from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from clients.email_client import EmailClientError, get_thread
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext, require_caller
from schemas.emails import GenerateDraftRequest, GeneratedDraftContent
from services.draft import generate_draft_for_thread

router = APIRouter()
protected = APIRouter(prefix='/drafts', dependencies=[Depends(require_caller)])

router.include_router(protected)


@protected.post('/generate', response_model=GeneratedDraftContent)
async def generate_draft_route(
    body: GenerateDraftRequest,
    caller: CallerContext = Depends(require_caller),
):
    try:
        thread = await get_thread(caller, body.thread_id)
    except EmailClientError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    if not thread.messages:
        raise HTTPException(status_code=404, detail='Thread has no messages')
    reply_id = thread.messages[-1].summary.email_id
    llm = get_llm_provider()
    try:
        return await generate_draft_for_thread(llm, thread, reply_id)
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e