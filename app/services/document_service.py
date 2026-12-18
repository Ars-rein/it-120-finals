"""Rules for documents. Depends on the abstract repositories, never on SQL."""
from dataclasses import dataclass
from pathlib import PurePosixPath

from app.models import Document, DocumentQuery
from app.repositories.base import DocumentRepository, FolderRepository
from app.services import file_types
from app.services.errors import NotAllowed, NotFound, ServiceError
from app.services.storage import FileStorage

MAX_TITLE, MAX_DESCRIPTION, MAX_TAGS, MAX_TAG = 150, 1000, 8, 30


@dataclass
class IncomingFile:
    name: str
    stream: object


class DocumentService:
    def __init__(self, documents: DocumentRepository, folders: FolderRepository,
                 storage: FileStorage):
        self._documents = documents
        self._folders = folders
        self._storage = storage

    # Finding -----------------------------------------------------------------
    def search(self, query: DocumentQuery) -> list[Document]:
        return self._documents.search(query)

    def trash_of(self, user_id) -> list[Document]:
        return self._documents.search(DocumentQuery(trashed_by=user_id))

    def count_by_folder(self) -> dict[int | None, int]:
        return self._documents.count_by_folder()

    def tags(self) -> list[str]:
        return self._documents.list_tags()

    def open(self, document_id, user_id) -> Document:
        document = self._documents.get(document_id)
        if document is None or (document.deleted_at and document.uploader_id != user_id):
            raise NotFound("That document does not exist or was deleted.")
        return document

    def file_path(self, document: Document):
        path = self._storage.path(document.stored_name)
        if not path.is_file():
            raise NotFound("The stored file for this document is missing.")
        return path

    # Filing ------------------------------------------------------------------
    def upload(self, files: list[IncomingFile], user_id, title="", description="",
               folder_id=None, tags="") -> list[Document]:
        files = [f for f in files if f.name]
        if not files:
            raise ServiceError("Choose at least one file to upload.")
        # Check everything before saving anything, so one bad file never
        # leaves half of the upload behind.
        try:
            checked = [(f, *self._check_file(f)) for f in files]
        except ServiceError as error:
            raise ServiceError(
                f"{error} Nothing was uploaded. Remove or replace that file, then try again."
            ) from None
        description = self._clean_description(description)
        folder_id = self._check_folder(folder_id)
        tags = self.parse_tags(tags)
        # A typed title only makes sense for a single file.
        title = self._clean_title(title) if len(files) == 1 and title.strip() else ""

        saved = []
        for incoming, name, extension in checked:
            stored_name, size = self._storage.save(incoming.stream, extension)
            try:
                saved.append(self._documents.add(Document(
                    title=title or PurePosixPath(name).stem[:MAX_TITLE],
                    description=description, original_name=name, stored_name=stored_name,
                    extension=extension, size_bytes=size, folder_id=folder_id,
                    uploader_id=user_id, tags=tags)))
            except Exception:
                self._storage.delete(stored_name)
                raise
        return saved

    def edit(self, document_id, user_id, title, description, folder_id, tags):
        document = self._owned(document_id, user_id)
        document.title = self._clean_title(title)
        document.description = self._clean_description(description)
        document.folder_id = self._check_folder(folder_id)
        document.tags = self.parse_tags(tags)
        self._documents.update_details(document)
        return document

    # Removing ----------------------------------------------------------------
    def move_to_trash(self, document_id, user_id):
        document = self._owned(document_id, user_id)
        self._documents.set_trashed(document_id, True)
        return document

    def restore(self, document_id, user_id):
        document = self._owned(document_id, user_id)
        self._documents.set_trashed(document_id, False)
        return document

    def delete_forever(self, document_id, user_id):
        document = self._owned(document_id, user_id)
        if not document.deleted_at:
            raise ServiceError("Move the document to the trash before deleting it.")
        self._documents.delete(document_id)
        self._storage.delete(document.stored_name)
        return document

    # Checks ------------------------------------------------------------------
    def _owned(self, document_id, user_id):
        document = self.open(document_id, user_id)
        if document.uploader_id != user_id:
            raise NotAllowed("Only the member who uploaded this document can change it.")
        return document

    def _check_file(self, incoming):
        name = incoming.name.replace("\\", "/").rsplit("/", 1)[-1]
        name = "".join(c for c in name if c.isprintable()).strip()
        extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if extension not in file_types.ALLOWED:
            raise ServiceError(f"{name or 'That file'} is not a supported file type.")
        if len(name) > 255:
            raise ServiceError("One filename is too long.")
        head = incoming.stream.read(2048)
        incoming.stream.seek(0)
        if not head:
            raise ServiceError(f"{name} is empty.")
        if not file_types.content_matches(extension, head):
            raise ServiceError(f"{name} does not look like a real .{extension} file.")
        return name, extension

    def _check_folder(self, folder_id):
        if folder_id is not None and self._folders.get(folder_id) is None:
            raise ServiceError("That folder no longer exists. Choose another one.")
        return folder_id

    @staticmethod
    def _clean_title(title):
        title = " ".join(title.split())
        if not title:
            raise ServiceError("Enter a title.")
        if len(title) > MAX_TITLE:
            raise ServiceError(f"Keep the title within {MAX_TITLE} characters.")
        return title

    @staticmethod
    def _clean_description(description):
        description = description.strip()
        if len(description) > MAX_DESCRIPTION:
            raise ServiceError(f"Keep the description within {MAX_DESCRIPTION} characters.")
        return description

    @staticmethod
    def parse_tags(text):
        tags = []
        for part in text.split(","):
            tag = " ".join(part.strip().lstrip("#").lower().split())
            if tag and tag not in tags:
                tags.append(tag)
        if len(tags) > MAX_TAGS:
            raise ServiceError(f"Use at most {MAX_TAGS} tags.")
        if any(len(tag) > MAX_TAG for tag in tags):
            raise ServiceError(f"Keep each tag within {MAX_TAG} characters.")
        return tags
