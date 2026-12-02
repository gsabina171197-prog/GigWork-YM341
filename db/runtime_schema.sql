-- Actual v1.3 runtime persistence. Independent of the normalized target schema.
CREATE TABLE IF NOT EXISTS gigwork_runtime_state (
    id SMALLINT PRIMARY KEY CHECK (id = 1),
    revision BIGINT NOT NULL DEFAULT 0 CHECK (revision >= 0),
    payload JSONB CHECK (payload IS NULL OR jsonb_typeof(payload) = 'object'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
