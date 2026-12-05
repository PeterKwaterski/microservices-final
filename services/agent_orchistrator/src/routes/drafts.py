from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from clients.email_client import EmailClientError, get_thread
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext, require_caller
from schemas.emails import GenerateDraftRequest, GeneratedDraftContent
from services.context_flow import fetch_context_for_thread, publish_proposed_facts
from services.draft import extract_facts_for_thread, generate_draft_for_thread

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
        context = await fetch_context_for_thread(caller, thread)
        draft = await generate_draft_for_thread(
            llm, thread, reply_id, prompt_block=context.prompt_block
        )
        facts = await extract_facts_for_thread(
            llm, thread, prompt_block=context.prompt_block
        )
        await publish_proposed_facts(
            caller,
            source='draft_generation',
            source_id=str(body.thread_id),
            facts=facts,
            mailbox_email=caller.email,
        )
        return draft
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e