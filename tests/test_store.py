from __future__ import annotations

from pathlib import Path

from tips.store import NoteStore


def test_store_searches_and_orders_by_created_at_desc(tmp_path: Path) -> None:
    store = NoteStore(tmp_path / "tips.db")
    store.initialize()
    store.create_note("first", "body", "2026-04-15 08:00:00")
    store.create_note("second", "body", "2026-04-15 09:00:00")

    notes = store.search_notes("2026-04-15")

    assert [note.title for note in notes] == ["second", "first"]


def test_store_returns_none_for_missing_note(tmp_path: Path) -> None:
    store = NoteStore(tmp_path / "tips.db")
    store.initialize()

    assert store.get_note(1) is None
