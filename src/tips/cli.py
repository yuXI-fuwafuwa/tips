from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import TextIO

from .models import Note
from .paths import get_db_path
from .service import TipsError, TipsService
from .store import NoteStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tips", description="A simple CLI memo app.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create", help="create a note")
    create_parser.add_argument("title", help="note title")
    create_parser.add_argument("filename", nargs="?", help="optional UTF-8 text file")
    create_parser.set_defaults(handler=_handle_create)

    search_parser = subparsers.add_parser("search", help="search notes")
    search_parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="optional search in title or created_at; omit to list all notes",
    )
    search_parser.set_defaults(handler=_handle_search)

    show_parser = subparsers.add_parser("show", help="show a note")
    show_parser.add_argument("id", type=int, help="note id")
    show_parser.set_defaults(handler=_handle_show)

    delete_parser = subparsers.add_parser("delete", help="delete a note")
    delete_parser.add_argument("id", type=int, help="note id")
    delete_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="delete without asking for confirmation",
    )
    delete_parser.set_defaults(handler=_handle_delete)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = TipsService(NoteStore(get_db_path()))

    try:
        return args.handler(args, service)
    except TipsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _handle_create(args: argparse.Namespace, service: TipsService) -> int:
    note = service.create_note(args.title, args.filename, sys.stdin)
    print(_format_summary(note))
    return 0


def _handle_search(args: argparse.Namespace, service: TipsService) -> int:
    notes = service.search_notes(args.query)
    for note in notes:
        print(_format_summary(note))
    return 0


def _handle_show(args: argparse.Namespace, service: TipsService) -> int:
    note = service.show_note(args.id)
    sys.stdout.write(f"{note.title}\n")
    if note.content:
        sys.stdout.write(note.content)
        if not note.content.endswith("\n"):
            sys.stdout.write("\n")
    return 0


def _handle_delete(args: argparse.Namespace, service: TipsService) -> int:
    note = service.show_note(args.id)
    if not args.yes and not _confirm_delete(note, sys.stdin, sys.stderr):
        print("Cancelled.", file=sys.stderr)
        return 1

    service.delete_note(args.id)
    print(f"Deleted note {args.id}")
    return 0


def _format_summary(note: Note) -> str:
    return f"{note.id} {note.created_at} {note.title}"


def _confirm_delete(note: Note, stdin: TextIO, stderr: TextIO) -> bool:
    prompt = f"Delete note {note.id} [{note.created_at}] {note.title}? [y/N]: "
    stderr.write(prompt)
    stderr.flush()
    response = stdin.readline()
    return response.strip().lower() in {"y", "yes"}
