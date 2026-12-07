from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import require_service
from schemas.connections import TokenBundleResponse
from services import connection_service as svc

router = APIRouter(prefix='/internal')


@router.get('/connections/token', response_model=TokenBundleResponse)
async def get_token_by_account(
    user_id: str,
    account_key: str,
    _service: str = Depends(require_service),
    session: AsyncSession = Depends(get_db),
):
    return await svc.token_bundle_for_account(session, user_id, account_key.lower())


@router.get('/connections/{connection_id}/token', response_model=TokenBundleResponse)
async def get_token_by_id(
    connection_id: UUID,
    user_id: str = Query(...),
    _service: str = Depends(require_service),
    session: AsyncSession = Depends(get_db),
):
    from repositories import connections_repo

    row = await connections_repo.get_connection_by_id(session, connection_id, user_id)
    if row is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail='Connection not found')
    return await svc.token_bundle_for_account(session, user_id, row.account_key)


@router.get('/github/repo-users')
async def github_repo_users(
    owner: str,
    repo: str,
    _service: str = Depends(require_service),
    session: AsyncSession = Depends(get_db),
):
    from repositories import github_repos_repo

    user_ids = await github_repos_repo.list_user_ids_for_repo(session, owner, repo)
    return {'user_ids': user_ids}


@router.get('/github/grant-targets')
async def github_grant_targets(
    _service: str = Depends(require_service),
    session: AsyncSession = Depends(get_db),
):
    from repositories import github_repos_repo

    return {'items': await github_repos_repo.list_all_grant_targets(session)}