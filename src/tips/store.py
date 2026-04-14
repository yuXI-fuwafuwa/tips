from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import Note
from .paths import ensure_db_directory

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_notes_created_at ON notes(created_at);
CREATE INDEX IF NOT EXISTS idx_notes_title ON notes(title);
"""


class NoteStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> None:
        ensure_db_directory(self.db_path)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def create_note(self, title: str, content: str, created_at: str) -> Note:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO notes (title, content, created_at)
                VALUES (?, ?, ?)
                """,
                (title, content, created_at),
            )
            note_id = cursor.lastrowid

            row = connection.execute(
                """
                SELECT id, title, content, created_at
                FROM notes
                WHERE id = ?
                """,
                (note_id,),
            ).fetchone()

        if row is None:
            raise RuntimeError("failed to reload note after insert")

        return self._row_to_note(row)

    def search_notes(self, query: str) -> list[Note]:
        pattern = f"%{query.lower()}%"

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, title, content, created_at
                FROM notes
                WHERE LOWER(title) LIKE ? OR LOWER(created_at) LIKE ?
                ORDER BY created_at DESC, id DESC
                """,
                (pattern, pattern),
            ).fetchall()

        return [self._row_to_note(row) for row in rows]

    def get_note(self, note_id: int) -> Note | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, title, content, created_at
                FROM notes
                WHERE id = ?
                """,
                (note_id,),
            ).fetchone()

        if row is None:
            return None

        return self._row_to_note(row)

    def delete_note(self, note_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                DELETE FROM notes
                WHERE id = ?
                """,
                (note_id,),
            )

        return cursor.rowcount > 0

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _row_to_note(row: sqlite3.Row) -> Note:
        return Note(
            id=row["id"],
            title=row["title"],
            content=row["content"],
            created_at=row["created_at"],
        )
