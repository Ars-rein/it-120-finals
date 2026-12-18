"""Chooses which repository implementation the application uses."""
from dataclasses import dataclass

from app.repositories.base import DocumentRepository, FolderRepository, UserRepository


@dataclass
class Repositories:
    users: UserRepository
    folders: FolderRepository
    documents: DocumentRepository


def postgres_repositories(pool) -> Repositories:
    from app.repositories.postgres import (
        PostgresDocumentRepository, PostgresFolderRepository, PostgresUserRepository)
    return Repositories(PostgresUserRepository(pool), PostgresFolderRepository(pool),
                        PostgresDocumentRepository(pool))


def memory_repositories() -> Repositories:
    from app.repositories.memory import (
        MemoryDocumentRepository, MemoryFolderRepository, MemoryUserRepository)
    users, folders = MemoryUserRepository(), MemoryFolderRepository()
    return Repositories(users, folders, MemoryDocumentRepository(users, folders))
