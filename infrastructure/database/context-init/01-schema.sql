CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS context_facts (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    fact_type TEXT NOT NULL,
    entity TEXT,
    summary TEXT NOT NULL,
    embedding vector(1536) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT true,
    superseded_by_id UUID REFERENCES context_facts (id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id)
);

CREATE INDEX IF NOT EXISTS context_facts_user_active_idx
    ON context_facts (user_id)
    WHERE active = true;

CREATE INDEX IF NOT EXISTS context_facts_embedding_hnsw_idx
    ON context_facts USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE TABLE IF NOT EXISTS context_ingest_dedup (
    user_id TEXT NOT NULL,
    dedupe_key TEXT NOT NULL,
    fact_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, dedupe_key)
);