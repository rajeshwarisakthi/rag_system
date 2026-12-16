BEGIN;

CREATE TABLE IF NOT EXISTS document_pages (
    page_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    document_id UUID NOT NULL,
    source TEXT NOT NULL,
    user_id BIGINT NOT NULL,
    collection_id UUID,

    page_number INTEGER NOT NULL CHECK (page_number > 0),
    printed_page_number TEXT,

    lesson_title TEXT,
    chapter_number TEXT,
    chapter_title TEXT,
    section_title TEXT,

    page_text TEXT NOT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT document_pages_unique
        UNIQUE (document_id, page_number)
);

CREATE INDEX IF NOT EXISTS idx_document_pages_document_page
    ON document_pages(document_id, page_number);

CREATE INDEX IF NOT EXISTS idx_document_pages_owner_collection
    ON document_pages(user_id, collection_id);

CREATE INDEX IF NOT EXISTS idx_document_pages_source
    ON document_pages(source);

-- Backfill completed ingestion jobs.
INSERT INTO document_pages (
    document_id,
    source,
    user_id,
    collection_id,
    page_number,
    printed_page_number,
    lesson_title,
    page_text
)
SELECT
    j.document_id,
    j.source,
    j.user_id,
    j.collection_id,
    p.page_number,
    p.printed_page_number,
    p.lesson_title,
    p.page_text
FROM ingestion_job_pages AS p
JOIN ingestion_jobs AS j
    ON j.job_id = p.job_id
WHERE j.status = 'completed'
ON CONFLICT (document_id, page_number)
DO UPDATE SET
    source = EXCLUDED.source,
    user_id = EXCLUDED.user_id,
    collection_id = EXCLUDED.collection_id,
    printed_page_number = EXCLUDED.printed_page_number,
    lesson_title = EXCLUDED.lesson_title,
    page_text = EXCLUDED.page_text,
    updated_at = NOW();

COMMIT;
