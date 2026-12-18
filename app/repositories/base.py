"""Repository pattern: the contracts.

Services depend only on these abstract classes. They never know whether the
data sits in PostgreSQL (postgres.py) or in memory (memory.py).
"""
from abc import ABC, abstractmethod

from app.models import Document, DocumentQuery, Folder, User


class DuplicateError(Exception):
    """A record with the same unique name already exists."""


class UserRepository(ABC):
    @abstractmethod
    def add(self, user: User) -> User: ...

    @abstractmethod
    def get(self, user_id: int) -> User | None: ...

    @abstractmethod
    def find_by_username(self, username: str) -> User | None: ...


class FolderRepository(ABC):
    @abstractmethod
    def add(self, folder: Folder) -> Folder: ...

    @abstractmethod
    def get(self, folder_id: int) -> Folder | None: ...

    @abstractmethod
    def list_all(self) -> list[Folder]: ...

    @abstractmethod
    def rename(self, folder_id: int, name: str) -> None: ...

    @abstractmethod
    def delete_if_empty(self, folder_id: int) -> bool:
        """Delete the folder. Return False if documents still use it."""


class DocumentRepository(ABC):
    @abstractmethod
    def add(self, document: Document) -> Document: ...

    @abstractmethod
    def get(self, document_id: int) -> Document | None: ...

    @abstractmethod
    def search(self, query: DocumentQuery) -> list[Document]: ...

    @abstractmethod
    def update_details(self, document: Document) -> None: ...

    @abstractmethod
    def set_trashed(self, document_id: int, trashed: bool) -> None: ...

    @abstractmethod
    def delete(self, document_id: int) -> None: ...

    @abstractmethod
    def count_by_folder(self) -> dict[int | None, int]:
        """How many documents each folder has. None stands for unfiled."""

    @abstractmethod
    def list_tags(self) -> list[str]: ...
