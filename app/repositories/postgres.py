"""Repository pattern: the PostgreSQL implementation.

This is the only file in the application that contains SQL.
"""
from psycopg import errors
from psycopg.rows import dict_row

from app.models import Document, DocumentQuery, Folder, User
from app.repositories.base import (
    DocumentRepository, DuplicateError, FolderRepository, UserRepository)


class _PostgresRepository:
    def __init__(self, pool):
        self._pool = pool

    def _fetch_all(self, sql, params=()):
        with self._pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, params).fetchall()

    def _fetch_one(self, sql, params=()):
        with self._pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, params).fetchone()

    def _run(self, sql, params=()):
        with self._pool.connection() as conn:
            conn.execute(sql, params)


class PostgresUserRepository(_PostgresRepository, UserRepository):
    def add(self, user):
        try:
            row = self._fetch_one(
                "INSERT INTO users (username, full_name, password_hash)"
                " VALUES (%s, %s, %s) RETURNING *",
                (user.username, user.full_name, user.password_hash))
        except errors.UniqueViolation as exc:
            raise DuplicateError(user.username) from exc
        return self._to_user(row)

    def get(self, user_id):
        return self._to_user(self._fetch_one("SELECT * FROM users WHERE id = %s", (user_id,)))

    def find_by_username(self, username):
        return self._to_user(self._fetch_one(
            "SELECT * FROM users WHERE username = %s", (username,)))

    @staticmethod
    def _to_user(row):
        if row is None:
            return None
        return User(id=row["id"], username=row["username"],
                    full_name=row["full_name"], password_hash=row["password_hash"])


class PostgresFolderRepository(_PostgresRepository, FolderRepository):
    _SELECT = """
        SELECT f.id, f.name, f.color, f.created_by,
               (SELECT count(*) FROM documents d
                 WHERE d.folder_id = f.id AND d.deleted_at IS NULL) AS document_count
          FROM folders f
    """

    def add(self, folder):
        try:
            row = self._fetch_one(
                "INSERT INTO folders (name, color, created_by) VALUES (%s, %s, %s) RETURNING id",
                (folder.name, folder.color, folder.created_by))
        except errors.UniqueViolation as exc:
            raise DuplicateError(folder.name) from exc
        return self.get(row["id"])

    def get(self, folder_id):
        row = self._fetch_one(self._SELECT + " WHERE f.id = %s", (folder_id,))
        return Folder(**row) if row else None

    def list_all(self):
        return [Folder(**row) for row in self._fetch_all(
            self._SELECT + " ORDER BY lower(f.name), f.id")]

    def rename(self, folder_id, name):
        try:
            self._run("UPDATE folders SET name = %s WHERE id = %s", (name, folder_id))
        except errors.UniqueViolation as exc:
            raise DuplicateError(name) from exc

    def delete_if_empty(self, folder_id):
        try:
            self._run("DELETE FROM folders WHERE id = %s", (folder_id,))
        except (errors.ForeignKeyViolation, errors.RestrictViolation):
            return False
        return True


class PostgresDocumentRepository(_PostgresRepository, DocumentRepository):
    _SELECT = """
        SELECT d.*, u.full_name AS uploader_name,
               f.name AS folder_name, f.color AS folder_color
          FROM documents d
          JOIN users u ON u.id = d.uploader_id
          LEFT JOIN folders f ON f.id = d.folder_id
    """
    # Fixed choices only, so user input never reaches ORDER BY.
    _ORDER = {
        "newest": "d.uploaded_at DESC, d.id DESC",
        "oldest": "d.uploaded_at, d.id",
        "title": "lower(d.title), d.id",
        "largest": "d.size_bytes DESC, d.id DESC",
    }

    def add(self, document):
        row = self._fetch_one(
            "INSERT INTO documents (title, description, original_name, stored_name,"
            " extension, size_bytes, folder_id, uploader_id, tags)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (document.title, document.description, document.original_name,
             document.stored_name, document.extension, document.size_bytes,
             document.folder_id, document.uploader_id, document.tags))
        return self.get(row["id"])

    def get(self, document_id):
        row = self._fetch_one(self._SELECT + " WHERE d.id = %s", (document_id,))
        return Document(**row) if row else None

    def search(self, query: DocumentQuery):
        where, params = [], []
        if query.trashed_by is not None:
            where.append("d.deleted_at IS NOT NULL AND d.uploader_id = %s")
            params.append(query.trashed_by)
        else:
            where.append("d.deleted_at IS NULL")
        # Every word must appear somewhere in the document's details.
        for word in query.text.split():
            where.append(
                "concat_ws(' ', d.title, d.description, d.original_name,"
                " array_to_string(d.tags, ' ')) ILIKE %s")
            params.append(f"%{self._escape_like(word)}%")
        if query.unfiled:
            where.append("d.folder_id IS NULL")
        elif query.folder_id is not None:
            where.append("d.folder_id = %s")
            params.append(query.folder_id)
        if query.extensions:
            where.append("d.extension = ANY(%s)")
            params.append(list(query.extensions))
        if query.tag:
            where.append("%s = ANY(d.tags)")
            params.append(query.tag)
        order = self._ORDER.get(query.sort, self._ORDER["newest"])
        sql = f"{self._SELECT} WHERE {' AND '.join(where)} ORDER BY {order}"
        return [Document(**row) for row in self._fetch_all(sql, params)]

    def update_details(self, document):
        self._run(
            "UPDATE documents SET title = %s, description = %s, folder_id = %s,"
            " tags = %s, updated_at = now() WHERE id = %s",
            (document.title, document.description, document.folder_id,
             document.tags, document.id))

    def set_trashed(self, document_id, trashed):
        self._run(
            "UPDATE documents SET deleted_at = CASE WHEN %s THEN now() END WHERE id = %s",
            (trashed, document_id))

    def delete(self, document_id):
        self._run("DELETE FROM documents WHERE id = %s", (document_id,))

    def count_by_folder(self):
        return {row["folder_id"]: row["total"] for row in self._fetch_all(
            "SELECT folder_id, count(*) AS total FROM documents"
            " WHERE deleted_at IS NULL GROUP BY folder_id")}

    def list_tags(self):
        return [row["tag"] for row in self._fetch_all(
            "SELECT DISTINCT unnest(tags) AS tag FROM documents"
            " WHERE deleted_at IS NULL ORDER BY tag")]

    @staticmethod
    def _escape_like(word):
        return word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
