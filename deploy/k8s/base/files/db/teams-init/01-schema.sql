CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE teams_chats (
    user_id TEXT NOT NULL,
    chat_id TEXT NOT NULL,
    account_key TEXT NOT NULL,
    topic TEXT,
    chat_type TEXT,
    last_message_at TIMESTAMPTZ,
    PRIMARY KEY (user_id, chat_id)
);

CREATE TABLE teams_messages (
    user_id TEXT NOT NULL,
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id TEXT NOT NULL,
    provider_message_id TEXT NOT NULL,
    from_address TEXT,
    body_text TEXT NOT NULL DEFAULT '',
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    read BOOLEAN NOT NULL DEFAULT false,
    agent_status TEXT NOT NULL DEFAULT 'none',
  CONSTRAINT teams_messages_agent_status_chk CHECK (agent_status IN ('none', 'needs_attention', 'draft_ready')),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT teams_messages_provider_uq UNIQUE (user_id, chat_id, provider_message_id)
);

CREATE INDEX teams_messages_user_chat_idx ON teams_messages (user_id, chat_id, received_at DESC);
CREATE INDEX teams_messages_attention_idx ON teams_messages (user_id, agent_status) WHERE agent_status = 'needs_attention';

CREATE TABLE teams_drafts (
    user_id TEXT NOT NULL,
    chat_id TEXT NOT NULL,
    draft_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reply_to_provider_message_id TEXT,
    body_text TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE teams_outbox (
    id BIGSERIAL PRIMARY KEY,
    aggregate_type TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ
);

CREATE TABLE teams_sync_state (
    user_id TEXT NOT NULL,
    account_key TEXT NOT NULL,
    chat_id TEXT NOT NULL DEFAULT '',
    delta_link TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, account_key, chat_id)
);

CREATE TABLE teams_subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    account_key TEXT NOT NULL,
    subscription_id TEXT NOT NULL,
    resource TEXT NOT NULL,
    expiration_at TIMESTAMPTZ NOT NULL,
    UNIQUE (user_id, subscription_id)
);