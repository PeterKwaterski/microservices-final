from typing import Literal

from config import (
    AGENT_FOLDER_JUNK,
    AGENT_FOLDER_REVIEW,
    INBOX_FOLDER_NAMES,
    SENT_FOLDER_NAMES,
)

FolderSemantic = Literal['review', 'junk', 'inbox', 'sent', 'needs_attention']


def resolve_semantic_folder_names(semantic: FolderSemantic) -> list[str] | None:
    if semantic == 'review':
        return [AGENT_FOLDER_REVIEW]
    if semantic == 'junk':
        return [AGENT_FOLDER_JUNK]
    if semantic == 'sent':
        return list(SENT_FOLDER_NAMES)
    if semantic in ('inbox', 'needs_attention'):
        return list(INBOX_FOLDER_NAMES)
    return None


def semantic_excluded_folder_names(semantic: FolderSemantic) -> list[str]:
    if semantic == 'needs_attention':
        return [AGENT_FOLDER_REVIEW, AGENT_FOLDER_JUNK, *SENT_FOLDER_NAMES]
    if semantic == 'inbox':
        return [AGENT_FOLDER_REVIEW, AGENT_FOLDER_JUNK]
    return []
