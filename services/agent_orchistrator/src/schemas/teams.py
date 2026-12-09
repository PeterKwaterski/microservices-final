from pydantic import BaseModel


class TeamsIngestedEventPayload(BaseModel):
    event_version: int = 1
    user_id: str
    account_key: str
    chat_id: str
    message_id: str
    provider_message_id: str
    occurred_at: str
    source: str = 'sync'
