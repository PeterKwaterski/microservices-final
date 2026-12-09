from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from uuid import UUID

from schemas.context import (
    ContextQueryRequest,
    ContextQueryResponse,
    FactDeactivateRequest,
    FactsListItem,
    FactsListResponse,
)
from repositories import facts_repo
from services.query import query_context

protected = APIRouter(prefix='/internal/context', dependencies=[Depends(require_caller)])


@protected.post('/query', response_model=ContextQueryResponse)
async def context_query_route(
    body: ContextQueryRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    if body.user_id != caller.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='user_id must match caller',
        )
    return await query_context(
        session,
        user_id=body.user_id,
        query_text=body.query_text,
        limit=body.limit,
        fact_types=body.fact_types,
    )


@protected.get('/facts', response_model=FactsListResponse)
async def list_facts_route(
    user_id: str,
    page: int = 1,
    page_size: int = 50,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    if user_id != caller.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='user_id must match caller',
        )
    rows, total = await facts_repo.list_active_facts(
        session, user_id=user_id, page=page, page_size=page_size
    )
    return FactsListResponse(
        items=[
            FactsListItem(
                id=row.id,
                fact_type=row.fact_type,
                summary=row.summary,
                entity=row.entity,
                source=row.source,
                created_at=row.created_at,
            )
            for row in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@protected.post('/facts/{fact_id}/deactivate', status_code=204)
async def deactivate_fact_route(
    fact_id: UUID,
    body: FactDeactivateRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    if body.user_id != caller.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='user_id mismatch')
    ok = await facts_repo.deactivate_fact(session, user_id=body.user_id, fact_id=fact_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Fact not found')
