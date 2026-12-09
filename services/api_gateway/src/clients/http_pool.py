"""Shared, pooled HTTP clients for service-to-service calls.

Creating an ``AsyncClient`` per request builds a new SSL context and a new TCP
connection every time; under load that dominated the gateway's CPU. ``pooled_client``
is a drop-in replacement for ``async with httpx2.AsyncClient(...) as client`` that
reuses one keep-alive client per (event loop, base_url, timeout) and never closes it
at the end of the block.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

import httpx2

_LIMITS = httpx2.Limits(max_connections=200, max_keepalive_connections=50)
_clients: dict[tuple, httpx2.AsyncClient] = {}


def _get(base_url: str = '', timeout: Any = None, **kwargs: Any) -> httpx2.AsyncClient:
    loop = asyncio.get_running_loop()
    key = (id(loop), base_url, repr(timeout), tuple(sorted(kwargs)))
    client = _clients.get(key)
    if client is None or client.is_closed:
        client = httpx2.AsyncClient(base_url=base_url, timeout=timeout, limits=_LIMITS, **kwargs)
        _clients[key] = client
    return client


@asynccontextmanager
async def pooled_client(*, base_url: str = '', timeout: Any = None, **kwargs: Any) -> AsyncIterator[httpx2.AsyncClient]:
    yield _get(base_url=base_url, timeout=timeout, **kwargs)


async def close_all() -> None:
    clients = list(_clients.values())
    _clients.clear()
    for client in clients:
        await client.aclose()
