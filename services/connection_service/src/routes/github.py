from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from repositories import connections_repo, github_repos_repo
from schemas.connections import (
    GithubRepoGrantItem,
    GithubRepoGrantResponse,
    SetGithubReposRequest,
)

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


async def _active_github_connection(session: AsyncSession, user_id: str):
    rows = await connections_repo.list_connections(session, user_id)
    return next((r for r in rows if r.provider == 'github' and r.status == 'active'), None)


def _grant_response(grants) -> GithubRepoGrantResponse:
    return GithubRepoGrantResponse(
        items=[
            GithubRepoGrantItem(owner=g.owner, repo=g.repo, repo_id=g.repo_id) for g in grants
        ]
    )


@protected.put('/connections/github/repos', response_model=GithubRepoGrantResponse)
async def set_github_repos(
    body: SetGithubReposRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    gh = await _active_github_connection(session, caller.user_id)
    if gh is None:
        raise HTTPException(status_code=404, detail='GitHub connection not found')
    grants = await github_repos_repo.set_grants(
        session,
        gh.id,
        [(r.owner, r.repo, r.repo_id) for r in body.repos],
    )
    return _grant_response(grants)


@protected.get('/connections/github/repos', response_model=GithubRepoGrantResponse)
async def list_github_repos(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    gh = await _active_github_connection(session, caller.user_id)
    if gh is None:
        return GithubRepoGrantResponse(items=[])
    grants = await github_repos_repo.list_grants(session, gh.id)
    return _grant_response(grants)


router.include_router(protected)
