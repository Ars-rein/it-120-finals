-- Runs once, when the database volume is empty.

CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(40)  NOT NULL UNIQUE,
    full_name     VARCHAR(80)  NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE folders (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(40) NOT NULL,
    color      VARCHAR(12) NOT NULL,
    created_by INTEGER     NOT NULL REFERENCES users (id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX folders_name_unique ON folders (lower(name));

CREATE TABLE documents (
    id            SERIAL PRIMARY KEY,
    title         VARCHAR(150) NOT NULL,
    description   TEXT         NOT NULL DEFAULT '',
    original_name VARCHAR(255) NOT NULL,
    stored_name   VARCHAR(60)  NOT NULL UNIQUE,
    extension     VARCHAR(10)  NOT NULL,
    size_bytes    BIGINT       NOT NULL,
    folder_id     INTEGER      REFERENCES folders (id) ON DELETE RESTRICT,
    uploader_id   INTEGER      NOT NULL REFERENCES users (id),
    tags          TEXT[]       NOT NULL DEFAULT '{}',
    uploaded_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    deleted_at    TIMESTAMPTZ
);
CREATE INDEX documents_folder_idx ON documents (folder_id);
CREATE INDEX documents_uploaded_idx ON documents (uploaded_at DESC);
