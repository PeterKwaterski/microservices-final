from schemas.emails import ClassifyAndExtractResult, EmailDetail

_REPLY_CUES = (
    'please reply',
    'write a reply',
    'write me a reply',
    'send a reply',
    'respond to this',
    'respond to my email',
    'get back to me',
    'let me know',
    'waiting for your reply',
    'would appreciate a reply',
)


def _email_text(email: EmailDetail) -> str:
    parts = [
        email.summary.subject or '',
        email.body_text or '',
        email.summary.snippet or '',
    ]
    return '\n'.join(parts).lower()


def apply_reply_request_heuristics(
    email: EmailDetail,
    result: ClassifyAndExtractResult,
) -> ClassifyAndExtractResult:
    """Prefer draft_ready when the message clearly asks for a reply."""
    if result.category != 'needs_attention':
        return result
    text = _email_text(email)
    if not any(cue in text for cue in _REPLY_CUES):
        return result
    return ClassifyAndExtractResult(
        category='draft_ready',
        proposed_facts=[],
    )
