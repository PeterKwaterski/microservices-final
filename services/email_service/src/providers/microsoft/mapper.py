from datetime import UTC, datetime

from providers.types import IngestedMessage


def parse_graph_datetime(value: str | None) -> datetime:
    if not value:
        return datetime.now(UTC)
    try:
        if value.endswith('Z'):
            value = value.replace('Z', '+00:00')
        return datetime.fromisoformat(value)
    except ValueError:
        return datetime.now(UTC)


def address_field(field: dict | None) -> str | None:
    if not field:
        return None
    return field.get('emailAddress', {}).get('address')


def address_list(field: dict | None) -> str | None:
    if not field:
        return None
    recipients = field if isinstance(field, list) else []
    addresses = []
    for recipient in recipients:
        addr = recipient.get('emailAddress', {}).get('address')
        if addr:
            addresses.append(addr)
    return ', '.join(addresses) if addresses else None


def graph_message_to_ingested(resource: dict, *, folder: str | None) -> IngestedMessage:
    body = resource.get('body', {}) or {}
    content_type = (body.get('contentType') or '').lower()
    content = body.get('content')
    body_text = content if content_type == 'text' else None
    body_html = content if content_type == 'html' else None

    return IngestedMessage(
        provider_message_id=resource['id'],
        provider_thread_key=resource.get('conversationId'),
        folder=folder or resource.get('parentFolderId'),
        subject=resource.get('subject'),
        from_address=address_field(resource.get('from')),
        to_address=address_list(resource.get('toRecipients')),
        cc=address_list(resource.get('ccRecipients')),
        bcc=address_list(resource.get('bccRecipients')),
        snippet=resource.get('bodyPreview'),
        body_text=body_text,
        body_html=body_html,
        received_at=parse_graph_datetime(resource.get('receivedDateTime')),
        read=bool(resource.get('isRead')),
    )
