from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.context import ContextQueryRequest, ContextQueryResponse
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