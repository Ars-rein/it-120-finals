"""Rules for folders."""
from app.models import Folder
from app.repositories.base import DuplicateError, FolderRepository
from app.services.errors import NotAllowed, NotFound, ServiceError

COLORS = ("red", "green", "sky", "orange", "violet", "pink")


class FolderService:
    def __init__(self, folders: FolderRepository):
        self._folders = folders

    def list_all(self):
        return self._folders.list_all()

    def open(self, folder_id):
        folder = self._folders.get(folder_id)
        if folder is None:
            raise NotFound("That folder does not exist or was deleted.")
        return folder

    def create(self, name, user_id):
        name = self._clean(name)
        # The least used colour, so folders stay easy to tell apart.
        used = [folder.color for folder in self._folders.list_all()]
        color = min(COLORS, key=used.count)
        try:
            return self._folders.add(Folder(name=name, color=color, created_by=user_id))
        except DuplicateError:
            raise ServiceError(f"A folder named {name} already exists.") from None

    def rename(self, folder_id, user_id, name):
        self._owned(folder_id, user_id)
        name = self._clean(name)
        try:
            self._folders.rename(folder_id, name)
        except DuplicateError:
            raise ServiceError(f"A folder named {name} already exists.") from None

    def delete(self, folder_id, user_id):
        folder = self._owned(folder_id, user_id)
        if not self._folders.delete_if_empty(folder_id):
            raise ServiceError(
                f"{folder.name} still has documents, possibly in someone's trash."
                " Move or delete them first.")
        return folder

    def _owned(self, folder_id, user_id):
        folder = self.open(folder_id)
        if folder.created_by != user_id:
            raise NotAllowed("Only the member who created this folder can change it.")
        return folder

    @staticmethod
    def _clean(name):
        name = " ".join(name.split())
        if not name:
            raise ServiceError("Enter a folder name.")
        if len(name) > 40:
            raise ServiceError("Keep the folder name within 40 characters.")
        return name
