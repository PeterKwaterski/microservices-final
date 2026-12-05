from uuid import UUID

import httpx2
from pydantic import ValidationError

from config import AGENT_ORCHESTRATOR_URL, DRAFT_GENERATION_TIMEOUT, TIMEOUT
from exceptions import UpstreamLlmError
from middleware.internal_auth import CallerContext
from schemas.emails import GeneratedDraftContent


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT is not None else 5.0
    return httpx2.Timeout(seconds)


def draft_generation_timeout() -> httpx2.Timeout:
    return httpx2.Timeout(DRAFT_GENERATION_TIMEOUT)


def outbound_headers(caller: CallerContext) -> dict[str, str]:
    headers: dict[str, str] = {'X-User-Id': caller.user_id}
    if caller.email:
        headers['X-User-Email'] = caller.email
    if caller.authorization:
        headers['Authorization'] = caller.authorization
    return headers


async def generate_draft(caller: CallerContext, thread_id: UUID) -> GeneratedDraftContent:
    if not AGENT_ORCHESTRATOR_URL:
        raise UpstreamLlmError('Agent orchestrator URL is not configured', status_code=503)
    payload = {'thread_id': str(thread_id)}
    headers = outbound_headers(caller)
    try:
        async with httpx2.AsyncClient(
            base_url=AGENT_ORCHESTRATOR_URL,
            timeout=draft_generation_timeout(),
        ) as client:
            response = await client.post('/drafts/generate', json=payload, headers=headers)
            response.raise_for_status()
            return GeneratedDraftContent.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamLlmError(f'Agent orchestrator error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamLlmError('Agent orchestrator timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamLlmError(f'Agent orchestrator unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamLlmError('Invalid response from agent orchestrator', status_code=502) from e