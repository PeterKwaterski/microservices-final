import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone

import httpx2
from aiokafka import AIOKafkaProducer
from sqlalchemy import text

from clients.connection_broker import fetch_tokens, list_poll_targets
from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_ISSUE_INGESTED
from db.session import factory as async_session_factory, init_db

logger = logging.getLogger(__name__)

_last_poll: dict[str, datetime] = {}


async def _publish_issue_event(user_id: str, issue: dict, owner: str, repo: str) -> None:
    event = {
        'event_version': 1,
        'user_id': user_id,
        'owner': owner,
        'repo': repo,
        'issue_number': issue.get('number'),
        'action': 'polled',
        'title': issue.get('title'),
        'state': issue.get('state'),
    }
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    await producer.start()
    try:
        await producer.send_and_wait(KAFKA_TOPIC_ISSUE_INGESTED, json.dumps(event).encode('utf-8'))
    finally:
        await producer.stop()


async def poll_granted_repos_once() -> None:
    targets = await list_poll_targets()
    if not targets:
        return
    await init_db()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        by_user: dict[str, list[tuple[str, str]]] = {}
        for row in targets:
            by_user.setdefault(row['user_id'], []).append((row['owner'], row['repo']))
        for user_id, repos in by_user.items():
            try:
                bundle = await fetch_tokens(user_id)
            except Exception:
                logger.exception('poll skip user=%s no token', user_id)
                continue
            token = bundle.access_token or bundle.refresh_token
            async with httpx2.AsyncClient(timeout=60.0) as client:
                for owner, repo in repos:
                    key = f'{user_id}:{owner}/{repo}'
                    since = _last_poll.get(key, datetime.now(timezone.utc) - timedelta(hours=24))
                    r = await client.get(
                        f'https://api.github.com/repos/{owner}/{repo}/issues',
                        headers={
                            'Authorization': f'Bearer {token}',
                            'Accept': 'application/vnd.github+json',
                        },
                        params={'since': since.isoformat(), 'state': 'all', 'per_page': 30},
                    )
                    if r.status_code >= 400:
                        logger.warning('poll failed %s/%s status=%s', owner, repo, r.status_code)
                        continue
                    issues = [i for i in r.json() if 'pull_request' not in i]
                    for issue in issues:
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
                                'repo': repo,
                                'num': issue['number'],
                                'title': issue.get('title', ''),
                                'state': issue.get('state', 'open'),
                                'body': (issue.get('body') or '')[:4000],
                            },
                        )
                        await _publish_issue_event(user_id, issue, owner, repo)
                    _last_poll[key] = datetime.now(timezone.utc)
        await session.commit()


async def run_poll_loop(stop_event: asyncio.Event, interval_sec: int = 300) -> None:
    while not stop_event.is_set():
        try:
            await poll_granted_repos_once()
        except Exception:
            logger.exception('github poll loop failed')
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_sec)
        except TimeoutError:
            pass
