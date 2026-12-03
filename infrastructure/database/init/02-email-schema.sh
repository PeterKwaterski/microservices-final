#!/bin/bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "email_db" << 'EOSQL'
CREATE TABLE IF NOT EXISTS email_connections (
    user_id TEXT NOT NULL,
    provider_key TEXT NOT NULL,
    provider TEXT NOT NULL CHECK (provider IN ('microsoft', 'google')),
    PRIMARY KEY (user_id, provider_key)
);

CREATE TABLE IF NOT EXISTS email_summaries (
    user_id TEXT NOT NULL,
    email_id UUID NOT NULL DEFAULT gen_random_uuid(),
    subject TEXT,
    from_address TEXT,
    "to" TEXT,
    snippet TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    read BOOLEAN NOT NULL DEFAULT false,
    PRIMARY KEY (user_id, email_id)
);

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
    PRIMARY KEY (user_id, draft_id)
);
EOSQL