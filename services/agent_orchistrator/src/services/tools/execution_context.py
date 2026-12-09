from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from middleware.internal_auth import CallerContext
from schemas.emails import IngestedEventPayload


@dataclass
class ExecutionContext:
    caller: CallerContext
    event: dict[str, Any]
    step_results: dict[str, Any] = field(default_factory=dict)
    cache: dict[str, Any] = field(default_factory=dict)
    workflow_id: UUID | None = None

    @classmethod
    def from_ingest(cls, payload: IngestedEventPayload) -> ExecutionContext:
        caller = CallerContext(
            user_id=payload.user_id,
            email=payload.mailbox_email,
            authorization=None,
        )
        return cls(caller=caller, event=payload.model_dump(mode='json'))

    @classmethod
    def from_manual(
        cls,
        *,
        user_id: str,
        email: str | None,
        email_id: str | None = None,
        mailbox_email: str | None = None,
    ) -> ExecutionContext:
        caller = CallerContext(user_id=user_id, email=email or mailbox_email, authorization=None)
        event: dict[str, Any] = {
            'user_id': user_id,
            'mailbox_email': mailbox_email or email or '',
            'email_id': email_id or '',
            'source': 'manual',
        }
        return cls(caller=caller, event=event)

    @classmethod
    def from_schedule(cls, *, user_id: str, email: str | None) -> ExecutionContext:
        caller = CallerContext(user_id=user_id, email=email, authorization=None)
        return cls(
            caller=caller,
            event={'user_id': user_id, 'mailbox_email': email or '', 'source': 'schedule'},
        )
