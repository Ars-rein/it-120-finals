"""Plain data objects passed between the layers. They know nothing about SQL."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class User:
    username: str
    full_name: str
    password_hash: str
    id: int | None = None


@dataclass
class Folder:
    name: str
    created_by: int
    color: str = "red"
    id: int | None = None
    document_count: int = 0


@dataclass
class Document:
    title: str
    original_name: str
    stored_name: str
    extension: str
    size_bytes: int
    uploader_id: int
    description: str = ""
    folder_id: int | None = None
    tags: list[str] = field(default_factory=list)
    id: int | None = None
    uploaded_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
    # Filled in by the repository when a document is read.
    uploader_name: str = ""
    folder_name: str | None = None
    folder_color: str | None = None


@dataclass
class DocumentQuery:
    """What the user is looking for. Each repository decides how to find it."""
    text: str = ""
    folder_id: int | None = None
    unfiled: bool = False
    extensions: tuple[str, ...] = ()
    tag: str = ""
    sort: str = "newest"
    trashed_by: int | None = None  # set to a user id to list that user's trash
