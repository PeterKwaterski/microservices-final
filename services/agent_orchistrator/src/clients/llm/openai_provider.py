import json
from uuid import UUID

from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_CLASSIFY_MODEL, OPENAI_MODEL
from schemas.emails import (
    ClassificationResult,
    EmailDetail,
    GeneratedDraftContent,
    ThreadResponse,
)

CLASSIFY_PROMPT = """You classify inbound email for a personal assistant.
Given subject, snippet, from, and to only, choose exactly one category:
- junk: marketing spam, newsletters the user likely ignores, scams, irrelevant bulk mail
- needs_attention: requires human judgment, sensitive, ambiguous, or high-stakes
- draft_ready: routine mail the assistant can draft a polite reply for

Respond with JSON only: {"category": "junk"|"needs_attention"|"draft_ready"}"""


class OpenAiProvider:
    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise ValueError('OPENAI_API_KEY is not configured')
        self._client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    async def classify(self, email: EmailDetail) -> ClassificationResult:
        summary = email.summary
        user_content = (
            f"Subject: {summary.subject}\n"
            f"From: {summary.from_address}\n"
            f"To: {summary.to}\n"
            f"Snippet: {summary.snippet}"
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_CLASSIFY_MODEL,
            messages=[
                {'role': 'system', 'content': CLASSIFY_PROMPT},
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
        return ClassificationResult(category=category)

    async def generate_draft(
        self,
        thread: ThreadResponse,
        *,
        reply_id: UUID,
    ) -> GeneratedDraftContent:
        lines: list[str] = []
        for msg in thread.messages:
            s = msg.summary
            body = msg.body_text or msg.body_html or s.snippet
            lines.append(
                f"---\nFrom: {s.from_address}\nTo: {s.to}\nSubject: {s.subject}\n\n{body}\n"
            )
        thread_text = '\n'.join(lines)
        last = thread.messages[-1].summary if thread.messages else None
        reply_to = last.from_address if last else ''
        subject = last.subject if last else 'Re:'
        if subject and not subject.lower().startswith('re:'):
            subject = f'Re: {subject}'

        system = (
            'Draft a concise professional email reply as the mailbox owner. '
            'Return JSON with keys: to, cc, bcc, subject, body_text, body_html (optional).'
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {'role': 'system', 'content': system},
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


def get_llm_provider() -> OpenAiProvider:
    return OpenAiProvider()