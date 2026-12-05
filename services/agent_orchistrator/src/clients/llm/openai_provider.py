import json
from uuid import UUID

from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_CLASSIFY_MODEL, OPENAI_MODEL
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