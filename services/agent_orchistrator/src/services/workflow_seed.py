from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Workflow
from repositories import workflows_repo
from services.system_workflows import (
    SYSTEM_BRIEFING_COMPILED,
    SYSTEM_BRIEFING_INSTRUCTIONS,
    SYSTEM_CLASSIFY_COMPILED,
    SYSTEM_CLASSIFY_INSTRUCTIONS,
    SYSTEM_TEAMS_COMPILED,
    SYSTEM_TEAMS_INSTRUCTIONS,
)


async def ensure_system_workflows(session: AsyncSession, user_id: str) -> None:
    definitions = [
        {
            'system_key': 'email_classify',
            'name': 'Email classification & assistant',
            'instructions': SYSTEM_CLASSIFY_INSTRUCTIONS,
            'trigger_type': 'email_ingest',
            'priority': 10,
            'compiled_steps': SYSTEM_CLASSIFY_COMPILED,
        },
        {
            'system_key': 'teams_chat_assistant',
            'name': 'Teams chat assistant',
            'instructions': SYSTEM_TEAMS_INSTRUCTIONS,
            'trigger_type': 'teams_ingest',
            'priority': 15,
            'compiled_steps': SYSTEM_TEAMS_COMPILED,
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
            continue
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