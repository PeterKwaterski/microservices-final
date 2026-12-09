import base64
import html
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from config import AGENT_FOLDER_JUNK, AGENT_FOLDER_REVIEW
from providers.types import TRASH_FOLDER, IngestedMessage


def header_map(payload: dict) -> dict[str, str]:
    headers = payload.get('headers', [])
    result: dict[str, str] = {}
    for header in headers:
        name = header.get('name', '').lower()
        value = header.get('value', '')
        if name:
            result[name] = value
    return result


def decode_body_data(data: str | None) -> str:
    if not data:
        return ''
    padded = data + '=' * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode('utf-8', errors='replace')


def walk_parts(part: dict, text_parts: list[str], html_parts: list[str]) -> None:
    mime = part.get('mimeType', '')
    body = part.get('body', {})
    if mime == 'text/plain' and body.get('data'):
        text_parts.append(decode_body_data(body['data']))
    elif mime == 'text/html' and body.get('data'):
        html_parts.append(decode_body_data(body['data']))
    for child in part.get('parts', []) or []:
        walk_parts(child, text_parts, html_parts)


def parse_received_at(internal_date: str | None, date_header: str | None) -> datetime:
    if internal_date:
        try:
            return datetime.fromtimestamp(int(internal_date) / 1000, tz=UTC)
        except (TypeError, ValueError):
            pass
    if date_header:
        try:
            parsed = parsedate_to_datetime(date_header)
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=UTC)
            return parsed
        except (TypeError, ValueError):
            pass
    return datetime.now(UTC)


def infer_gmail_folder_name(
    label_ids: list[str], label_names: dict[str, str] | None = None
) -> str:
    """Map Gmail labels to our folder. The agent's own labels (Junk / Review) win over
    INBOX: review mail keeps its INBOX label, so checking INBOX first would undo the move."""
    names = {(label_names or {}).get(label_id, label_id) for label_id in label_ids}
    if 'TRASH' in label_ids:
        return TRASH_FOLDER
    if AGENT_FOLDER_JUNK in names:
        return AGENT_FOLDER_JUNK
    if AGENT_FOLDER_REVIEW in names:
        return AGENT_FOLDER_REVIEW
    if 'INBOX' in label_ids:
        return 'INBOX'
    if 'SENT' in label_ids:
        return 'SENT'
    return 'INBOX'


def gmail_message_to_ingested(
    resource: dict,
    *,
    folder: str | None,
) -> IngestedMessage:
    payload = resource.get('payload', {})
    headers = header_map(payload)
    text_parts: list[str] = []
    html_parts: list[str] = []
    walk_parts(payload, text_parts, html_parts)

    label_ids = resource.get('labelIds', []) or []
    read = 'UNREAD' not in label_ids

    return IngestedMessage(
        provider_message_id=resource['id'],
        provider_thread_key=resource.get('threadId'),
        folder=folder,
        subject=headers.get('subject'),
        from_address=headers.get('from'),
        to_address=headers.get('to'),
        cc=headers.get('cc'),
        bcc=headers.get('bcc'),
        snippet=html.unescape(resource.get('snippet') or '') or None,  # Gmail snippets are HTML-escaped
        body_text='\n'.join(text_parts).strip() or None,
        body_html='\n'.join(html_parts).strip() or None,
        received_at=parse_received_at(resource.get('internalDate'), headers.get('date')),
        read=read,
    )
