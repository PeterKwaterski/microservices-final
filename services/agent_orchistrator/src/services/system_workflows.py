SYSTEM_CLASSIFY_INSTRUCTIONS = (
    'Sorts new email: junk goes to Junk, routine mail gets a reply drafted and goes to Review, '
    'and anything that needs you stays in the inbox, marked as needing attention.'
)

SYSTEM_TEAMS_INSTRUCTIONS = (
    'Marks new Teams messages that need you, and drafts replies to routine ones.'
)

SYSTEM_TEAMS_COMPILED = {
    'version': 1,
    'tools_available': ['teams.get', 'teams.classify_and_extract', 'teams.apply_status'],
    'steps': [
        {
            'id': 'fetch',
            'type': 'tool',
            'tool': 'teams.get',
            'inputs': {'message_id': '{{event.message_id}}'},
        },
        {
            'id': 'classify',
            'type': 'tool',
            'tool': 'teams.classify_and_extract',
            'inputs': {'message_id': '{{event.message_id}}'},
        },
        {
            'id': 'act',
            'type': 'tool',
            'tool': 'teams.apply_status',
            'inputs': {
                'message_id': '{{event.message_id}}',
                'category': '{{steps.classify.category}}',
            },
        },
    ],
}

SYSTEM_BRIEFING_INSTRUCTIONS = (
    'Every morning at 8:00 UTC, summarises what came in and what still needs you.'
)

SYSTEM_CLASSIFY_COMPILED = {
    'version': 1,
    'tools_available': [
        'email.get',
        'email.classify_and_extract',
        'email.publish_facts',
        'email.apply_category',
    ],
    'steps': [
        {
            'id': 'fetch',
            'type': 'tool',
            'tool': 'email.get',
            'inputs': {'email_id': '{{event.email_id}}'},
        },
        {
            'id': 'context',
            'type': 'tool',
            'tool': 'context.query',
            'inputs': {'query_text': '{{steps.fetch.context_query}}'},
        },
        {
            'id': 'classify',
            'type': 'tool',
            'tool': 'email.classify_and_extract',
            'inputs': {
                'email_id': '{{event.email_id}}',
                'prompt_block': '{{steps.context.prompt_block}}',
            },
        },
        {
            'id': 'facts',
            'type': 'tool',
            'tool': 'email.publish_facts',
            'inputs': {
                'source': 'email_ingest',
                'source_id': '{{event.email_id}}',
                'facts': '{{steps.classify.proposed_facts}}',
            },
        },
        {
            'id': 'act',
            'type': 'tool',
            'tool': 'email.apply_category',
            'inputs': {
                'email_id': '{{event.email_id}}',
                'category': '{{steps.classify.category}}',
                'prompt_block': '{{steps.context.prompt_block}}',
            },
        },
    ],
}

SYSTEM_BRIEFING_COMPILED = {
    'version': 1,
    'tools_available': [
        'email.aggregate_stats',
        'teams.aggregate_stats',
        'github.aggregate_stats',
        'briefing.merge_channel_stats',
        'context.query',
        'llm.narrative_briefing',
        'briefing.save_snapshot',
    ],
    'steps': [
        {
            'id': 'stats',
            'type': 'tool',
            'tool': 'email.aggregate_stats',
            'inputs': {},
        },
        {
            'id': 'teams_stats',
            'type': 'tool',
            'tool': 'teams.aggregate_stats',
            'inputs': {},
        },
        {
            'id': 'github_stats',
            'type': 'tool',
            'tool': 'github.aggregate_stats',
            'inputs': {},
        },
        {
            'id': 'merge',
            'type': 'tool',
            'tool': 'briefing.merge_channel_stats',
            'inputs': {},
        },
        {
            'id': 'memory',
            'type': 'tool',
            'tool': 'context.query',
            'inputs': {
                'query_text': 'user preferences priorities and standing decisions for work email',
                'limit': 12,
            },
        },
        {
            'id': 'narrative',
            'type': 'tool',
            'tool': 'llm.narrative_briefing',
            'inputs': {
                'stats': '{{steps.merge}}',
                'prompt_block': '{{steps.memory.prompt_block}}',
            },
        },
        {
            'id': 'save',
            'type': 'tool',
            'tool': 'briefing.save_snapshot',
            'inputs': {
                'narrative_markdown': '{{steps.narrative.narrative_markdown}}',
                'structured_payload': '{{steps.merge}}',
            },
        },
    ],
}


SYSTEM_GITHUB_ISSUES_INSTRUCTIONS = (
    'When someone asks for an issue, task or bug report, opens it in the repo the conversation '
    'is about. Only repos you selected on the Accounts page are used.'
)


def _github_issues_compiled(source: str, id_field: str) -> dict:
    return {
        'version': 1,
        'tools_available': ['github.plan_issue', 'github.create_issue'],
        'steps': [
            {
                'id': 'plan',
                'type': 'tool',
                'tool': 'github.plan_issue',
                'inputs': {'source': source, id_field: f'{{{{event.{id_field}}}}}'},
            },
            {
                'id': 'create',
                'type': 'tool',
                'tool': 'github.create_issue',
                'when': 'steps.plan.should_create',
                'inputs': {
                    'owner': '{{steps.plan.owner}}',
                    'repo': '{{steps.plan.repo}}',
                    'title': '{{steps.plan.title}}',
                    'body': '{{steps.plan.body}}',
                    'source_channel': '{{steps.plan.source_channel}}',
                    'source_id': '{{steps.plan.source_id}}',
                },
            },
        ],
    }


SYSTEM_GITHUB_ISSUES_EMAIL_COMPILED = _github_issues_compiled('email', 'email_id')
SYSTEM_GITHUB_ISSUES_TEAMS_COMPILED = _github_issues_compiled('teams', 'message_id')
