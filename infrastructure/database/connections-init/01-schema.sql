CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE provider_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    account_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    encrypted_refresh_token TEXT NOT NULL,
    encrypted_access_token TEXT,
    access_token_expires_at TIMESTAMPTZ,
    provider_account_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT provider_connections_user_account_uq UNIQUE (user_id, provider, account_key),
    CONSTRAINT provider_connections_provider_chk CHECK (provider IN ('google', 'microsoft', 'github'))
);

CREATE INDEX provider_connections_user_idx ON provider_connections (user_id, status);

CREATE TABLE connection_capabilities (
    connection_id UUID NOT NULL REFERENCES provider_connections (id) ON DELETE CASCADE,
    capability TEXT NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT true,
    PRIMARY KEY (connection_id, capability),
    CONSTRAINT connection_capabilities_cap_chk CHECK (
        capability IN ('mail', 'teams_chat', 'github_api')
    )
);

CREATE TABLE github_repo_grants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id UUID NOT NULL REFERENCES provider_connections (id) ON DELETE CASCADE,
    owner TEXT NOT NULL,
    repo TEXT NOT NULL,
    repo_id BIGINT,
    granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT github_repo_grants_uq UNIQUE (connection_id, owner, repo)
);