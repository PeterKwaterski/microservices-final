SYSTEM_CLASSIFY_INSTRUCTIONS = (
    'When a new email arrives, classify it, store durable facts, and act: '
    'junk mail is moved to junk; draft-ready mail gets an AI draft and moves to review; '
    'needs_attention stays in inbox.'
)

SYSTEM_BRIEFING_INSTRUCTIONS = (
    'Each morning, aggregate mailbox stats, load relevant memory, and write a helpful briefing.'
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
                'stats': '{{steps.stats}}',
                'prompt_block': '{{steps.memory.prompt_block}}',
            },
        },
        {
            'id': 'save',
            'type': 'tool',
            'tool': 'briefing.save_snapshot',
            'inputs': {
                'narrative_markdown': '{{steps.narrative.narrative_markdown}}',
                'structured_payload': '{{steps.stats}}',
            },
        },
    ],
}