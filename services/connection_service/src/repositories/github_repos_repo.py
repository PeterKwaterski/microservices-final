import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import GithubRepoGrant, ProviderConnection


async def set_grants(
    session: AsyncSession,
    connection_id: uuid.UUID,
    repos: list[tuple[str, str, int | None]],
) -> list[GithubRepoGrant]:
    await session.execute(
        delete(GithubRepoGrant).where(GithubRepoGrant.connection_id == connection_id)
    )
    rows: list[GithubRepoGrant] = []
    for owner, repo, repo_id in repos:
        row = GithubRepoGrant(
            connection_id=connection_id,
            owner=owner,
            repo=repo,
            repo_id=repo_id,
        )
        session.add(row)
        rows.append(row)
    await session.flush()
    return rows


async def list_grants(
    session: AsyncSession, connection_id: uuid.UUID
) -> list[GithubRepoGrant]:
    stmt = select(GithubRepoGrant).where(GithubRepoGrant.connection_id == connection_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def list_user_ids_for_repo(
    session: AsyncSession, owner: str, repo: str
) -> list[str]:
    stmt = (
        select(ProviderConnection.user_id)
        .join(GithubRepoGrant, GithubRepoGrant.connection_id == ProviderConnection.id)
        .where(
            GithubRepoGrant.owner == owner,
            GithubRepoGrant.repo == repo,
            ProviderConnection.status == 'active',
        )
        .distinct()
    )
    result = await session.execute(stmt)
    return [row[0] for row in result.all()]


async def list_all_grant_targets(session: AsyncSession) -> list[dict[str, str]]:
    stmt = (
        select(ProviderConnection.user_id, GithubRepoGrant.owner, GithubRepoGrant.repo)
        .join(GithubRepoGrant, GithubRepoGrant.connection_id == ProviderConnection.id)
        .where(ProviderConnection.status == 'active', ProviderConnection.provider == 'github')
    )
    result = await session.execute(stmt)
    return [
        {'user_id': row[0], 'owner': row[1], 'repo': row[2]}
        for row in result.all()
    ]
