import json
from uuid import UUID

from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_CLASSIFY_MODEL, OPENAI_COMPILE_MODEL, OPENAI_MODEL
from schemas.context import ProposedFact
from schemas.emails import (
    ClassifyAndExtractResult,
    EmailDetail,
    GeneratedDraftContent,
    ThreadResponse,
)

CLASSIFY_AND_EXTRACT_PROMPT = """You classify inbound email for a personal assistant and extract durable long-term facts.

Category (exactly one):
- junk: marketing spam, newsletters the user likely ignores, scams, irrelevant bulk mail
- needs_attention: requires human judgment, sensitive, ambiguous, or high-stakes
- draft_ready: routine mail the assistant can draft a polite reply for

Long-term facts: only store durable, user-useful information (preferences, relationships, standing decisions).
Do not store secrets, one-off scheduling, or spam. Each summary must stand alone without the email.
entity names the person/org when applicable.

Respond with JSON only:
{"category":"junk"|"needs_attention"|"draft_ready","proposed_facts":[{"fact_type":"preference|relationship|constraint|other","summary":"...","entity":null or "...","confidence":0.0-1.0,"evidence":"short quote or null"}]}
Use an empty proposed_facts array when nothing should be stored."""

EXTRACT_FACTS_PROMPT = """Extract durable long-term facts from this email thread for the mailbox owner.
Only user-useful facts (preferences, relationships, standing decisions). No secrets or one-off logistics.
Each summary must stand alone. entity names person/org when applicable.

Respond with JSON only:
{"proposed_facts":[{"fact_type":"...","summary":"...","entity":null or "...","confidence":0.0-1.0,"evidence":"..."}]}"""


def system_with_context(base: str, prompt_block: str) -> str:
    if not prompt_block.strip():
        return base
    return f'{base}\n\n{prompt_block}'


class OpenAiProvider:
    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise ValueError('OPENAI_API_KEY is not configured')
        self._client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    def _parse_proposed_facts(self, raw: list | None) -> list[ProposedFact]:
        if not raw:
            return []
        facts: list[ProposedFact] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            summary = (item.get('summary') or '').strip()
            if not summary:
                continue
            try:
                facts.append(
                    ProposedFact(
                        fact_type=str(item.get('fact_type') or 'other'),
                        summary=summary,
                        entity=item.get('entity'),
                        confidence=float(item.get('confidence', 0.5)),
                        evidence=item.get('evidence'),
                    )
                )
            except (TypeError, ValueError):
                continue
        return facts

    async def classify_and_extract(
        self,
        email: EmailDetail,
        *,
        prompt_block: str = '',
    ) -> ClassifyAndExtractResult:
        summary = email.summary
        user_content = (
            f"Subject: {summary.subject}\n"
            f"From: {summary.from_address}\n"
            f"To: {summary.to}\n"
            f"Snippet: {summary.snippet}\n"
            f"Body: {(email.body_text or email.body_html or '')[:6000]}"
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_CLASSIFY_MODEL,
            messages=[
                {
                    'role': 'system',
                    'content': system_with_context(CLASSIFY_AND_EXTRACT_PROMPT, prompt_block),
                },
                {'role': 'user', 'content': user_content},
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        text = response.choices[0].message.content or '{}'
        data = json.loads(text)
        category = data.get('category', 'needs_attention')
        if category not in {'junk', 'needs_attention', 'draft_ready'}:
            category = 'needs_attention'
        return ClassifyAndExtractResult(
            category=category,
            proposed_facts=self._parse_proposed_facts(data.get('proposed_facts')),
        )

    async def extract_facts_from_thread(
        self,
        thread: ThreadResponse,
        *,
        prompt_block: str = '',
    ) -> list[ProposedFact]:
        thread_text = self._thread_text(thread)
        response = await self._client.chat.completions.create(
            model=OPENAI_CLASSIFY_MODEL,
            messages=[
                {
                    'role': 'system',
                    'content': system_with_context(EXTRACT_FACTS_PROMPT, prompt_block),
                },
                {'role': 'user', 'content': thread_text},
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        text = response.choices[0].message.content or '{}'
        data = json.loads(text)
        return self._parse_proposed_facts(data.get('proposed_facts'))

    async def generate_draft(
        self,
        thread: ThreadResponse,
        *,
        reply_id: UUID,
        prompt_block: str = '',
    ) -> GeneratedDraftContent:
        thread_text = self._thread_text(thread)
        last = thread.messages[-1].summary if thread.messages else None
        reply_to = last.from_address if last else ''
        subject = last.subject if last else 'Re:'
        if subject and not subject.lower().startswith('re:'):
            subject = f'Re: {subject}'

        system_base = (
            'Draft a concise professional email reply as the mailbox owner. '
            'Return JSON with keys: to, cc, bcc, subject, body_text, body_html (optional).'
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {'role': 'system', 'content': system_with_context(system_base, prompt_block)},
                {'role': 'user', 'content': thread_text},
            ],
            response_format={'type': 'json_object'},
            temperature=0.4,
        )
        text = response.choices[0].message.content or '{}'
        data = json.loads(text)
        return GeneratedDraftContent(
            to=data.get('to') or reply_to,
            cc=data.get('cc'),
            bcc=data.get('bcc'),
            subject=data.get('subject') or subject,
            body_text=data.get('body_text') or '',
            body_html=data.get('body_html'),
            reply_id=reply_id,
        )

    async def classify_teams_message(self, message, *, prompt_block: str = '') -> str:
        body = message.body_text if hasattr(message, 'body_text') else str(message)
        system = (
            'Classify Teams chat message for assistant. Categories: draft_ready, needs_attention, ignore. JSON: {"category":"..."}'
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_CLASSIFY_MODEL,
            messages=[
                {'role': 'system', 'content': system_with_context(system, prompt_block)},
                {'role': 'user', 'content': body[:6000]},
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        import json as _json

        data = _json.loads(response.choices[0].message.content or '{}')
        cat = data.get('category', 'needs_attention')
        if cat not in {'draft_ready', 'needs_attention', 'ignore'}:
            cat = 'needs_attention'
        return cat

    async def generate_teams_reply(self, thread_text: str) -> str:
        response = await self._client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {'role': 'system', 'content': 'Draft a concise Teams chat reply.'},
                {'role': 'user', 'content': thread_text[:6000]},
            ],
            temperature=0.4,
        )
        return (response.choices[0].message.content or '').strip()

    async def generate_briefing_narrative(
        self,
        *,
        stats: dict,
        prompt_block: str = '',
    ) -> str:
        system_base = (
            'You are a proactive workplace assistant. Write a concise, actionable morning briefing '
            'in markdown for the user based on mailbox stats and memory. Use short sections and bullets.'
        )
        user_content = f'Mailbox stats JSON:\n{json.dumps(stats, default=str)}'
        response = await self._client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {'role': 'system', 'content': system_with_context(system_base, prompt_block)},
                {'role': 'user', 'content': user_content},
            ],
            temperature=0.5,
        )
        return (response.choices[0].message.content or '').strip()

    async def compile_workflow_steps(
        self,
        *,
        name: str,
        instructions: str,
        trigger_type: str,
        tool_catalog: list[dict[str, str]],
    ) -> dict:
        tools_text = '\n'.join(
            f"- {t['name']}: {t.get('description', '')}" for t in tool_catalog
        )
        system = f"""You compile user workflow instructions into a JSON execution plan.
Available tools:
{tools_text}

Rules:
- steps must be type "tool" with unique ids s1, s2, ...
- use template refs like {{{{event.email_id}}}} and {{{{steps.s1.category}}}}
- only use listed tools
- trigger_type is {trigger_type}

Respond with JSON only matching: {{"version":1,"tools_available":["..."],"steps":[{{"id":"s1","type":"tool","tool":"...","inputs":{{}}}}]}}"""
        response = await self._client.chat.completions.create(
            model=OPENAI_COMPILE_MODEL,
            messages=[
                {'role': 'system', 'content': system},
                {
                    'role': 'user',
                    'content': f'Workflow name: {name}\nInstructions:\n{instructions}',
                },
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        text = response.choices[0].message.content or '{}'
        return json.loads(text)

    async def parse_memory_command(
        self,
        *,
        instruction: str,
        facts: list[dict],
        prompt_block: str = '',
    ) -> dict:
        system = (
            'Apply the user instruction to their memory facts. '
            'Return JSON: {"deactivate_ids":["uuid",...],"proposed_facts":[{"fact_type":"...","summary":"...","entity":null,"confidence":0.9,"evidence":null}],"message":"..."}'
        )
        user = (
            f'Instruction: {instruction}\n\nActive facts:\n'
            f'{json.dumps(facts, default=str)}'
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_CLASSIFY_MODEL,
            messages=[
                {'role': 'system', 'content': system_with_context(system, prompt_block)},
                {'role': 'user', 'content': user},
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        return json.loads(response.choices[0].message.content or '{}')

    def _thread_text(self, thread: ThreadResponse) -> str:
        lines: list[str] = []
        for msg in thread.messages:
            s = msg.summary
            body = msg.body_text or msg.body_html or s.snippet
            lines.append(
                f"---\nFrom: {s.from_address}\nTo: {s.to}\nSubject: {s.subject}\n\n{body}\n"
            )
        return '\n'.join(lines)


def get_llm_provider() -> OpenAiProvider:
    return OpenAiProvider()