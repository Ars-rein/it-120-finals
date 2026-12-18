"""Repository pattern: the in-memory implementation.

Keeps everything in dictionaries, so the data is lost when the app stops.
Used by the tests, and to run the app without a database
(REPOSITORY_BACKEND=memory).
"""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from itertools import count

from app.repositories.base import (
    DocumentRepository, DuplicateError, FolderRepository, UserRepository)


def _now():
    return datetime.now(timezone.utc)


class MemoryUserRepository(UserRepository):
    def __init__(self):
        self._users, self._ids = {}, count(1)

    def add(self, user):
        if self.find_by_username(user.username):
            raise DuplicateError(user.username)
        saved = replace(user, id=next(self._ids))
        self._users[saved.id] = saved
        return deepcopy(saved)

    def get(self, user_id):
        return deepcopy(self._users.get(user_id))

    def find_by_username(self, username):
        return deepcopy(next(
            (u for u in self._users.values() if u.username == username), None))


class MemoryFolderRepository(FolderRepository):
    def __init__(self):
        self._folders, self._ids = {}, count(1)
        self.documents = {}  # shared with MemoryDocumentRepository for counting

    def add(self, folder):
        self._check_name(folder.name)
        saved = replace(folder, id=next(self._ids))
        self._folders[saved.id] = saved
        return self.get(saved.id)

    def get(self, folder_id):
        folder = self._folders.get(folder_id)
        if folder is None:
            return None
        live = [d for d in self.documents.values()
                if d.folder_id == folder_id and not d.deleted_at]
        return replace(folder, document_count=len(live))

    def list_all(self):
        ordered = sorted(self._folders.values(), key=lambda f: (f.name.lower(), f.id))
        return [self.get(f.id) for f in ordered]

    def rename(self, folder_id, name):
        self._check_name(name, ignore=folder_id)
        self._folders[folder_id].name = name

    def delete_if_empty(self, folder_id):
        if any(d.folder_id == folder_id for d in self.documents.values()):
            return False
        self._folders.pop(folder_id, None)
        return True

    def _check_name(self, name, ignore=None):
        if any(f.name.lower() == name.lower() and f.id != ignore
               for f in self._folders.values()):
            raise DuplicateError(name)


class MemoryDocumentRepository(DocumentRepository):
    def __init__(self, users, folders):
        self._users, self._folders = users, folders
        self._documents, self._ids = folders.documents, count(1)

    def add(self, document):
        now = _now()
        saved = replace(document, id=next(self._ids), tags=list(document.tags),
                        uploaded_at=now, updated_at=now)
        self._documents[saved.id] = saved
        return self.get(saved.id)

    def get(self, document_id):
        document = self._documents.get(document_id)
        return self._with_names(document) if document else None

    def search(self, query):
        found = [d for d in self._documents.values() if self._matches(d, query)]
        if query.sort == "title":
            found.sort(key=lambda d: (d.title.lower(), d.id))
        elif query.sort == "largest":
            found.sort(key=lambda d: (d.size_bytes, d.id), reverse=True)
        else:
            found.sort(key=lambda d: (d.uploaded_at, d.id), reverse=query.sort != "oldest")
        return [self._with_names(d) for d in found]

    def update_details(self, document):
        saved = self._documents[document.id]
        saved.title, saved.description = document.title, document.description
        saved.folder_id, saved.tags = document.folder_id, list(document.tags)
        saved.updated_at = _now()

    def set_trashed(self, document_id, trashed):
        self._documents[document_id].deleted_at = _now() if trashed else None

    def delete(self, document_id):
        self._documents.pop(document_id, None)

    def count_by_folder(self):
        return dict(Counter(
            d.folder_id for d in self._documents.values() if not d.deleted_at))

    def list_tags(self):
        return sorted({t for d in self._documents.values() if not d.deleted_at for t in d.tags})

    @staticmethod
    def _matches(d, query):
        if query.trashed_by is not None:
            if not d.deleted_at or d.uploader_id != query.trashed_by:
                return False
        elif d.deleted_at:
            return False
        text = " ".join([d.title, d.description, d.original_name, *d.tags]).lower()
        if not all(word in text for word in query.text.lower().split()):
            return False
        if query.unfiled:
            if d.folder_id is not None:
                return False
        elif query.folder_id is not None and d.folder_id != query.folder_id:
            return False
        if query.extensions and d.extension not in query.extensions:
            return False
        return not query.tag or query.tag in d.tags

    def _with_names(self, document):
        result = deepcopy(document)
        result.uploader_name = self._users.get(document.uploader_id).full_name
        folder = self._folders.get(document.folder_id) if document.folder_id else None
        result.folder_name = folder.name if folder else None
        result.folder_color = folder.color if folder else None
        return result
