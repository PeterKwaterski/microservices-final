import logging

import openai

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from clients.email_client import EmailClientError, get_thread
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext, require_caller
from schemas.emails import GenerateDraftRequest, GeneratedDraftContent
from services.context_flow import fetch_context_for_thread, publish_proposed_facts
from services.draft import extract_facts_for_thread, generate_draft_for_thread

logger = logging.getLogger(__name__)

router = APIRouter()
protected = APIRouter(prefix='/drafts', dependencies=[Depends(require_caller)])

router.include_router(protected)


@protected.post('/generate', response_model=GeneratedDraftContent)
async def generate_draft_route(
    body: GenerateDraftRequest,
    background: BackgroundTasks,
    caller: CallerContext = Depends(require_caller),
):
    try:
        thread = await get_thread(caller, body.thread_id)
    except EmailClientError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    if not thread.messages:
        raise HTTPException(status_code=404, detail='Thread has no messages')
    reply_id = thread.messages[-1].summary.email_id
    try:
        llm = get_llm_provider()
        context = await fetch_context_for_thread(caller, thread)
        draft = await generate_draft_for_thread(
            llm, thread, reply_id, prompt_block=context.prompt_block
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except openai.APITimeoutError as e:
        raise HTTPException(status_code=504, detail='LLM request timed out') from e
    except openai.OpenAIError as e:
        logger.exception('LLM draft generation failed for thread %s', body.thread_id)
        raise HTTPException(status_code=502, detail=f'LLM provider error: {e}') from e

    # Memory extraction is a side effect; run it after responding so it never
    # delays or fails the reply the user is waiting on.
    background.add_task(
        _extract_and_publish_facts, llm, caller, thread, body.thread_id, context.prompt_block
    )
    return draft


async def _extract_and_publish_facts(llm, caller, thread, thread_id, prompt_block: str) -> None:
    try:
        facts = await extract_facts_for_thread(llm, thread, prompt_block=prompt_block)
        await publish_proposed_facts(
            caller,
            source='draft_generation',
            source_id=str(thread_id),
            facts=facts,
            mailbox_email=thread.mailbox_email or caller.email,
        )
    except Exception:
        logger.exception('Fact extraction after draft generation failed for thread %s', thread_id)
