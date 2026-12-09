#!/bin/bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "email_db" << 'EOSQL'
CREATE TABLE IF NOT EXISTS email_connections (
    user_id TEXT NOT NULL,
    mailbox_email TEXT NOT NULL,
    provider TEXT NOT NULL CHECK (provider IN ('microsoft', 'google')),
    status TEXT NOT NULL DEFAULT 'active',
    encrypted_refresh_token TEXT NOT NULL,
    encrypted_access_token TEXT,
    access_token_expires_at TIMESTAMPTZ,
    provider_account_id TEXT,
    backfill_completed_at TIMESTAMPTZ,
    backfill_error TEXT,
    backfill_max_messages INTEGER,
    backfill_imported_count INTEGER NOT NULL DEFAULT 0,
    backfill_target_count INTEGER,
    PRIMARY KEY (user_id, mailbox_email)
);

CREATE TABLE IF NOT EXISTS email_summaries (
    user_id TEXT NOT NULL,
    email_id UUID NOT NULL DEFAULT gen_random_uuid(),
    connection_mailbox_email TEXT,
    provider_message_id TEXT,
    subject TEXT,
    from_address TEXT,
    "to" TEXT,
    snippet TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    read BOOLEAN NOT NULL DEFAULT false,
    deleted_at TIMESTAMPTZ,
    agent_category TEXT,
    PRIMARY KEY (user_id, email_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS email_summaries_provider_message_uq
    ON email_summaries (user_id, connection_mailbox_email, provider_message_id)
    WHERE provider_message_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS emails (
    user_id TEXT NOT NULL,
    email_id UUID NOT NULL,
    folder TEXT,
    cc TEXT,
    bcc TEXT,
    body_text TEXT,
    body_html TEXT,
    PRIMARY KEY (user_id, email_id),
    FOREIGN KEY (user_id, email_id) REFERENCES email_summaries (user_id, email_id)
);

CREATE TABLE IF NOT EXISTS threads (
    user_id TEXT NOT NULL,
    thread_id UUID NOT NULL,
    email_id UUID NOT NULL,
    PRIMARY KEY (user_id, thread_id, email_id),
    FOREIGN KEY (user_id, email_id) REFERENCES email_summaries (user_id, email_id)
);

CREATE TABLE IF NOT EXISTS provider_thread_keys (
    user_id TEXT NOT NULL,
    connection_mailbox_email TEXT NOT NULL,
    provider_thread_key TEXT NOT NULL,
    thread_id UUID NOT NULL,
    PRIMARY KEY (user_id, connection_mailbox_email, provider_thread_key)
);

CREATE TABLE IF NOT EXISTS outbox_events (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    aggregate_type TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ,
    PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS outbox_events_unpublished_idx
    ON outbox_events (created_at)
    WHERE published_at IS NULL;

CREATE TABLE IF NOT EXISTS mailbox_sync_state (
    user_id TEXT NOT NULL,
    mailbox_email TEXT NOT NULL,
    provider TEXT NOT NULL,
    gmail_history_id TEXT,
    watch_expiration TIMESTAMPTZ,
    graph_subscription_id TEXT,
    graph_delta_link TEXT,
    graph_client_state TEXT,
    subscription_expires_at TIMESTAMPTZ,
    last_webhook_at TIMESTAMPTZ,
    last_error TEXT,
    PRIMARY KEY (user_id, mailbox_email),
    FOREIGN KEY (user_id, mailbox_email) REFERENCES email_connections (user_id, mailbox_email)
);

CREATE TABLE IF NOT EXISTS drafts (
    user_id TEXT NOT NULL,
    draft_id UUID NOT NULL DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL,
    reply_id UUID,
    "to" TEXT,
    cc TEXT,
    bcc TEXT,
    subject TEXT,
    body_text TEXT,
    body_html TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    send_status TEXT NOT NULL DEFAULT 'idle',
    send_error TEXT,
    sent_provider_message_id TEXT,
    send_requested_at TIMESTAMPTZ,
    PRIMARY KEY (user_id, draft_id)
);

CREATE TABLE IF NOT EXISTS agent_mail_failures (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    email_id UUID NOT NULL,
    mailbox_email TEXT,
    action TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}',
    error TEXT NOT NULL,
    retry_count INT NOT NULL DEFAULT 0,
    next_retry_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX IF NOT EXISTS agent_mail_failures_open_uq
    ON agent_mail_failures (user_id, email_id, action)
    WHERE resolved_at IS NULL;

CREATE INDEX IF NOT EXISTS agent_mail_failures_pending_idx
    ON agent_mail_failures (next_retry_at)
    WHERE resolved_at IS NULL;
EOSQL
