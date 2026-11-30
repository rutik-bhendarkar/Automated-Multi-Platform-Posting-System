-- Migration 0001: persistent idempotency store.
--
-- This table records every posting attempt keyed by the Idempotency-Key header
-- so that retries after a timeout cannot accidentally publish duplicate posts.
-- The store lives in SQLite (file given by DATABASE_URL) and survives
-- application restarts. No credential values are stored here.

CREATE TABLE IF NOT EXISTS idempotency_records (
    idempotency_key      TEXT PRIMARY KEY,
    payload_hash         TEXT NOT NULL,
    request_payload      TEXT,          -- the posted message, kept to support safe reconciliation
    state                TEXT NOT NULL CHECK (
        state IN ('pending', 'processing', 'succeeded', 'failed', 'indeterminate')
    ),
    created_at           TEXT NOT NULL,
    updated_at           TEXT NOT NULL,
    response_status      TEXT,          -- HTTP status returned to the caller
    response_body        TEXT,          -- JSON body returned to the caller (replayed on reuse)
    platform_states      TEXT,          -- JSON: { platform: {status, uncertain, error} }
    error_category       TEXT           -- high-level failure category for audit/reconciliation
);

CREATE INDEX IF NOT EXISTS idx_idempotency_records_state
    ON idempotency_records(state);
CREATE INDEX IF NOT EXISTS idx_idempotency_records_updated_at
    ON idempotency_records(updated_at);