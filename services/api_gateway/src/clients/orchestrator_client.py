import httpx2

from config import AGENT_ORCHESTRATOR_URL, TIMEOUT
from clients.http_pool import pooled_client


class OrchestratorClientError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT else 30.0
    return httpx2.Timeout(seconds)


async def request(
    method: str,
    path: str,
    *,
    headers: dict[str, str],
    json: dict | None = None,
    params: dict | None = None,
) -> httpx2.Response:
    async with pooled_client(
        base_url=AGENT_ORCHESTRATOR_URL,
        timeout=timeout(),
    ) as client:
        response = await client.request(
            method,
            path,
            headers=headers,
            json=json,
            params=params,
        )
        if response.status_code >= 400:
            raise OrchestratorClientError(
                response.text or 'orchestrator error',
                response.status_code,
            )
        return response
