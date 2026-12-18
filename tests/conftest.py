"""Every service test runs twice: once per repository implementation."""
import os

import pytest

from app.db import open_pool
from app.repositories import memory_repositories, postgres_repositories
from app.services.auth_service import AuthService
from app.services.document_service import DocumentService
from app.services.folder_service import FolderService
from app.services.storage import FileStorage


@pytest.fixture(scope="session")
def pool():
    host = os.environ.get("TEST_DB_HOST")
    if not host:
        pytest.skip("TEST_DB_HOST is not set, so PostgreSQL is not available")
    pool = open_pool({"host": host, "port": os.environ.get("TEST_DB_PORT", "5432"),
                      "dbname": "orgdocs_test", "user": "orgdocs_test",
                      "password": os.environ["TEST_DB_PASSWORD"]})
    yield pool
    pool.close()


@pytest.fixture(params=["memory", "postgres"])
def repositories(request):
    if request.param == "memory":
        return memory_repositories()
    pool = request.getfixturevalue("pool")
    with pool.connection() as conn:
        conn.execute("TRUNCATE documents, folders, users RESTART IDENTITY")
    return postgres_repositories(pool)


@pytest.fixture
def storage(tmp_path):
    return FileStorage(tmp_path / "uploads")


@pytest.fixture
def auth(repositories):
    return AuthService(repositories.users)


@pytest.fixture
def folders(repositories):
    return FolderService(repositories.folders)


@pytest.fixture
def documents(repositories, storage):
    return DocumentService(repositories.documents, repositories.folders, storage)


@pytest.fixture
def ana(auth):
    return auth.register("Ana Cruz", "ana", "password-1")


@pytest.fixture
def ben(auth):
    return auth.register("Ben Reyes", "ben", "password-2")
