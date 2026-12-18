"""Keeps the uploaded files on disk (a Docker volume when run with Compose)."""
from pathlib import Path
from uuid import uuid4


class FileStorage:
    def __init__(self, folder):
        self._folder = Path(folder).resolve()
        self._folder.mkdir(parents=True, exist_ok=True)

    def save(self, stream, extension):
        """Store under a random name, so uploads can never overwrite each other."""
        stored_name = f"{uuid4().hex}.{extension}"
        path = self.path(stored_name)
        try:
            with open(path, "wb") as target:
                while chunk := stream.read(1024 * 1024):
                    target.write(chunk)
        except OSError:
            path.unlink(missing_ok=True)
            raise
        return stored_name, path.stat().st_size

    def path(self, stored_name):
        return self._folder / stored_name

    def delete(self, stored_name):
        self.path(stored_name).unlink(missing_ok=True)
