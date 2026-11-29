BEGIN;

CREATE TABLE IF NOT EXISTS ingestion_jobs (
    job_id UUID PRIMARY KEY,
    document_id UUID NOT NULL,
    filename TEXT NOT NULL,
    source TEXT NOT NULL,
    user_id BIGINT NOT NULL REFERENCES app_users(id),

    status TEXT NOT NULL DEFAULT 'receiving'
        CHECK (status IN (
            'receiving',
            'queued',
            'processing',
            'completed',
            'failed'
        )),

    total_pages INTEGER NOT NULL DEFAULT 0,
    last_completed_page INTEGER NOT NULL DEFAULT 0,
    next_chunk_index INTEGER NOT NULL DEFAULT 0,
    total_chunks INTEGER NOT NULL DEFAULT 0,

    attempt_count INTEGER NOT NULL DEFAULT 0,
    worker_id TEXT,
    locked_at TIMESTAMPTZ,

    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS ingestion_job_pages (
    job_id UUID NOT NULL
        REFERENCES ingestion_jobs(job_id)
        ON DELETE CASCADE,

    page_number INTEGER NOT NULL CHECK (page_number > 0),
    lesson_title TEXT,
    page_text TEXT NOT NULL,

    PRIMARY KEY (job_id, page_number)
);

CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_status_created
    ON ingestion_jobs(status, created_at);

CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_user
    ON ingestion_jobs(user_id);

COMMIT;
