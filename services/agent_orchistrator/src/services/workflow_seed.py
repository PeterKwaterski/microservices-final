from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Workflow
from repositories import workflows_repo
from services.system_workflows import (
    SYSTEM_BRIEFING_COMPILED,
    SYSTEM_BRIEFING_INSTRUCTIONS,
    SYSTEM_CLASSIFY_COMPILED,
    SYSTEM_CLASSIFY_INSTRUCTIONS,
    SYSTEM_GITHUB_ISSUES_EMAIL_COMPILED,
    SYSTEM_GITHUB_ISSUES_INSTRUCTIONS,
    SYSTEM_GITHUB_ISSUES_TEAMS_COMPILED,
    SYSTEM_TEAMS_COMPILED,
    SYSTEM_TEAMS_INSTRUCTIONS,
)


async def ensure_system_workflows(session: AsyncSession, user_id: str) -> None:
    definitions = [
        {
            'system_key': 'email_classify',
            'name': 'Sort new email',
            'instructions': SYSTEM_CLASSIFY_INSTRUCTIONS,
            'trigger_type': 'email_ingest',
            'priority': 10,
            'compiled_steps': SYSTEM_CLASSIFY_COMPILED,
        },
        {
            'system_key': 'teams_chat_assistant',
            'name': 'Triage Teams messages',
            'instructions': SYSTEM_TEAMS_INSTRUCTIONS,
            'trigger_type': 'teams_ingest',
            'priority': 15,
            'compiled_steps': SYSTEM_TEAMS_COMPILED,
        },
        # Runs after classification (lower priority number runs first).
        {
            'system_key': 'email_github_issues',
            'name': 'Create GitHub issues from email',
            'instructions': SYSTEM_GITHUB_ISSUES_INSTRUCTIONS,
            'trigger_type': 'email_ingest',
            'priority': 20,
            'compiled_steps': SYSTEM_GITHUB_ISSUES_EMAIL_COMPILED,
        },
        {
            'system_key': 'teams_github_issues',
            'name': 'Create GitHub issues from Teams',
            'instructions': SYSTEM_GITHUB_ISSUES_INSTRUCTIONS,
            'trigger_type': 'teams_ingest',
            'priority': 25,
            'compiled_steps': SYSTEM_GITHUB_ISSUES_TEAMS_COMPILED,
        },
        {
            'system_key': 'daily_briefing',
            'name': 'Daily briefing',
            'instructions': SYSTEM_BRIEFING_INSTRUCTIONS,
            'trigger_type': 'schedule',
            'cron_expression': '0 8 * * *',
            'timezone': 'UTC',
            'priority': 100,
            'compiled_steps': SYSTEM_BRIEFING_COMPILED,
        },
    ]
    for definition in definitions:
        existing = await workflows_repo.get_by_system_key(
            session, user_id, definition['system_key']
        )
        if existing is not None:
            # Keep built-in names and descriptions current for accounts seeded earlier.
            if existing.name != definition['name'] or existing.instructions != definition['instructions']:
                existing.name = definition['name']
                existing.instructions = definition['instructions']
                await session.flush()
            continue
        # Several Kafka events for a new user can arrive at once (e.g. backfill); if another
        # consumer seeds the same workflow first, the unique key fires and that's fine.
        try:
            async with session.begin_nested():
                await workflows_repo.insert_workflow(
                    session,
                    Workflow(
                        user_id=user_id,
                        name=definition['name'],
                        instructions=definition['instructions'],
                        trigger_type=definition['trigger_type'],
                        cron_expression=definition.get('cron_expression'),
                        timezone=definition.get('timezone', 'UTC'),
                        priority=definition['priority'],
                        enabled=True,
                        is_system=True,
                        system_key=definition['system_key'],
                        compiled_steps=definition['compiled_steps'],
                        compile_error=None,
                    ),
                )
        except IntegrityError:
            continue
