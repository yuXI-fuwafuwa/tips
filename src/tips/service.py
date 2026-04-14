from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import TextIO

from .models import Note
from .store import NoteStore

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


class TipsError(Exception):
    """Base exception for tips."""


class NoteNotFoundError(TipsError):
    """Raised when a requested note does not exist."""


class NoteInputError(TipsError):
    """Raised when note input could not be read."""


class TipsService:
    def __init__(self, store: NoteStore) -> None:
        self.store = store
        self.store.initialize()

    def create_note(self, title: str, filename: str | None, stdin: TextIO) -> Note:
        content = self._read_content(filename, stdin)
        created_at = datetime.now().strftime(TIMESTAMP_FORMAT)
        return self.store.create_note(title=title, content=content, created_at=created_at)

    def search_notes(self, query: str) -> list[Note]:
        return self.store.search_notes(query)

    def show_note(self, note_id: int) -> Note:
        note = self.store.get_note(note_id)
        if note is None:
            raise NoteNotFoundError(f"note with id {note_id} not found")
        return note

    def delete_note(self, note_id: int) -> None:
        deleted = self.store.delete_note(note_id)
        if not deleted:
            raise NoteNotFoundError(f"note with id {note_id} not found")

    @staticmethod
    def _read_content(filename: str | None, stdin: TextIO) -> str:
        if filename is None:
            return stdin.read()

        path = Path(filename)
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise NoteInputError(f"file not found: {filename}") from exc
        except IsADirectoryError as exc:
            raise NoteInputError(f"not a file: {filename}") from exc
        except UnicodeDecodeError as exc:
            raise NoteInputError(f"file is not valid UTF-8 text: {filename}") from exc
        except OSError as exc:
            raise NoteInputError(f"failed to read file: {filename}") from exc
