import asyncio
import hashlib
import hmac
import contextlib
import json
import logging
from contextlib import asynccontextmanager

import httpx2
from aiokafka import AIOKafkaProducer
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from observability import bootstrap_observability
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from clients.connection_broker import fetch_tokens, list_granted_repos, list_user_ids_for_repo
from config import GITHUB_WEBHOOK_SECRET, KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_ISSUE_INGESTED
from db.session import get_db, init_db
from worker.poll_issues import run_poll_loop
from routes.user_data import router as user_data_router

logger = logging.getLogger(__name__)
_poll_stop = asyncio.Event()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    poll_task = asyncio.create_task(run_poll_loop(_poll_stop))
    yield
    _poll_stop.set()
    poll_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await poll_task


app = FastAPI(lifespan=lifespan)
app.include_router(user_data_router)
bootstrap_observability(app, default_service_name='github-service')


async def _kafka_issue_event(event: dict) -> None:
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    await producer.start()
    try:
        await producer.send_and_wait(
            KAFKA_TOPIC_ISSUE_INGESTED,
            json.dumps(event).encode('utf-8'),
        )
    finally:
        await producer.stop()


class CreateIssueBody(BaseModel):
    owner: str
    repo: str
    title: str
    body: str = ''
    source_channel: str | None = None
    source_id: str | None = None


@app.post('/github/issues')
async def create_issue(
    body: CreateIssueBody,
    x_user_id: str = Header(..., alias='X-User-Id'),
    session: AsyncSession = Depends(get_db),
):
    grants = await list_granted_repos(x_user_id)
    if not any(g['owner'] == body.owner and g['repo'] == body.repo for g in grants):
        raise HTTPException(status_code=403, detail='Repo not granted')
    if body.source_channel and body.source_id:
        # Idempotent per source message: a retried or replayed event must not open a second issue.
        existing = await session.execute(
            text(
                'SELECT owner, repo, issue_number FROM github_issue_links '
                'WHERE user_id = :uid AND source_channel = :ch AND source_id = :sid LIMIT 1'
            ),
            {'uid': x_user_id, 'ch': body.source_channel, 'sid': body.source_id},
        )
        link = existing.mappings().first()
        if link is not None:
            return {
                'owner': link['owner'],
                'repo': link['repo'],
                'number': link['issue_number'],
                'url': f"https://github.com/{link['owner']}/{link['repo']}/issues/{link['issue_number']}",
                'duplicate': True,
            }
    bundle = await fetch_tokens(x_user_id)
    token = bundle.access_token or bundle.refresh_token
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f'https://api.github.com/repos/{body.owner}/{body.repo}/issues',
            headers={
                'Authorization': f'Bearer {token}',
                'Accept': 'application/vnd.github+json',
            },
            json={'title': body.title, 'body': body.body},
        )
        r.raise_for_status()
        issue = r.json()
    await session.execute(
        text(
            """
            INSERT INTO github_issues (user_id, owner, repo, issue_number, title, state, body_snapshot)
            VALUES (:uid, :owner, :repo, :num, :title, :state, :body)
            ON CONFLICT (user_id, owner, repo, issue_number) DO UPDATE SET title = EXCLUDED.title, state = EXCLUDED.state
            """
        ),
        {
            'uid': x_user_id,
            'owner': body.owner,
            'repo': body.repo,
            'num': issue['number'],
            'title': issue.get('title', ''),
            'state': issue.get('state', 'open'),
            'body': (issue.get('body') or '')[:4000],
        },
    )
    if body.source_channel and body.source_id:
        await session.execute(
            text(
                'INSERT INTO github_issue_links (user_id, owner, repo, issue_number, source_channel, source_id) VALUES (:uid,:o,:r,:n,:ch,:sid)'
            ),
            {
                'uid': x_user_id,
                'o': body.owner,
                'r': body.repo,
                'n': issue['number'],
                'ch': body.source_channel,
                'sid': body.source_id,
            },
        )
    return {'owner': body.owner, 'repo': body.repo, 'number': issue['number'], 'url': issue.get('html_url')}


@app.get('/github/repos/granted')
async def granted_repos(x_user_id: str = Header(..., alias='X-User-Id')):
    """Repos the user allowed the assistant to use (the agent picks issue targets from these)."""
    return {'items': await list_granted_repos(x_user_id)}


@app.get('/github/issues')
async def list_issues(
    x_user_id: str = Header(..., alias='X-User-Id'),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        text(
            'SELECT owner, repo, issue_number, title, state, updated_at FROM github_issues WHERE user_id = :uid ORDER BY updated_at DESC LIMIT 50'
        ),
        {'uid': x_user_id},
    )
    return {'items': [dict(r) for r in result.mappings().all()]}


@app.get('/github/stats')
async def stats(x_user_id: str = Header(..., alias='X-User-Id'), session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        text(
            'SELECT state, COUNT(*) FROM github_issues WHERE user_id = :uid GROUP BY state'
        ),
        {'uid': x_user_id},
    )
    counts = {row[0]: row[1] for row in result.all()}
    return {'open_issues': counts.get('open', 0), 'closed_issues': counts.get('closed', 0)}


@app.get('/github/repos/browse')
async def browse_repos(
    x_user_id: str = Header(..., alias='X-User-Id'),
    q: str = Query('', max_length=120),
):
    bundle = await fetch_tokens(x_user_id)
    token = bundle.access_token or bundle.refresh_token
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.get(
            'https://api.github.com/user/repos',
            headers={
                'Authorization': f'Bearer {token}',
                'Accept': 'application/vnd.github+json',
            },
            params={'per_page': 100, 'sort': 'updated', 'affiliation': 'owner,collaborator'},
        )
        r.raise_for_status()
        repos = r.json()
    needle = q.strip().lower()
    items = []
    for repo in repos:
        full = repo.get('full_name') or ''
        if needle and needle not in full.lower():
            continue
        owner, name = full.split('/', 1) if '/' in full else ('', full)
        items.append(
            {
                'owner': owner or (repo.get('owner') or {}).get('login'),
                'repo': name or repo.get('name'),
                'repo_id': repo.get('id'),
                'full_name': full,
                'private': repo.get('private', False),
            }
        )
    return {'items': items[:50]}


@app.post('/webhooks/github')
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(None),
    session: AsyncSession = Depends(get_db),
):
    raw = await request.body()
    if GITHUB_WEBHOOK_SECRET:
        # With a secret configured every delivery must be signed; unsigned requests are forgeries.
        sig = 'sha256=' + hmac.new(GITHUB_WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
        if not x_hub_signature_256 or not hmac.compare_digest(sig, x_hub_signature_256):
            raise HTTPException(status_code=401, detail='bad signature')
    payload = json.loads(raw)
    action = payload.get('action')
    issue = payload.get('issue') or {}
    repo = (payload.get('repository') or {})
    if not issue or not repo:
        return {'ok': True}
    owner = repo.get('owner', {}).get('login')
    name = repo.get('name')
    if not owner or not name:
        return {'ok': True}
    user_ids = await list_user_ids_for_repo(owner, name)
    if not user_ids:
        return {'ok': True}
    for user_id in user_ids:
        await session.execute(
            text(
                """
                INSERT INTO github_issues (user_id, owner, repo, issue_number, title, state, body_snapshot)
                VALUES (:uid, :owner, :repo, :num, :title, :state, :body)
                ON CONFLICT (user_id, owner, repo, issue_number) DO UPDATE
                SET title = EXCLUDED.title, state = EXCLUDED.state, updated_at = now()
                """
            ),
            {
                'uid': user_id,
                'owner': owner,
                'repo': name,
                'num': issue.get('number'),
                'title': issue.get('title', ''),
                'state': issue.get('state', 'open'),
                'body': (issue.get('body') or '')[:4000],
            },
        )
        await _kafka_issue_event(
            {
                'event_version': 1,
                'user_id': user_id,
                'owner': owner,
                'repo': name,
                'issue_number': issue.get('number'),
                'action': action,
                'title': issue.get('title'),
                'state': issue.get('state'),
            }
        )
    await session.commit()
    return {'ok': True}


@app.get('/health')
async def health():
    return {'status': 'healthy'}
