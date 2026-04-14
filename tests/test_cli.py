from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def run_tips(*args: str, input_text: str | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, "-m", "tips", *args]
    return subprocess.run(
        command,
        input=input_text,
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )


def make_env(tmp_path: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["XDG_DATA_HOME"] = str(tmp_path / "xdg-data")
    return env


def parse_summary(output: str) -> tuple[int, str, str]:
    match = re.fullmatch(r"(\d+) (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (.+)\n", output)
    assert match is not None, output
    return int(match.group(1)), match.group(2), match.group(3)


def test_create_from_file_and_show_round_trip(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    content_file = tmp_path / "memo.txt"
    content_file.write_text("first line\nsecond line\n", encoding="utf-8")

    created = run_tips("create", "shopping", str(content_file), env=env)

    assert created.returncode == 0
    note_id, _, title = parse_summary(created.stdout)
    assert title == "shopping"

    shown = run_tips("show", str(note_id), env=env)

    assert shown.returncode == 0
    assert shown.stdout == "shopping\nfirst line\nsecond line\n"
    assert shown.stderr == ""


def test_create_from_stdin_and_search_by_title(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    created = run_tips("create", "ideas", input_text="alpha\nbeta", env=env)

    assert created.returncode == 0

    searched = run_tips("search", "DEA", env=env)

    assert searched.returncode == 0
    note_id, _, title = parse_summary(searched.stdout)
    assert note_id == 1
    assert title == "ideas"

    shown = run_tips("show", str(note_id), env=env)
    assert shown.stdout == "ideas\nalpha\nbeta\n"


def test_search_by_created_at_prefix(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    created = run_tips("create", "timestamped", input_text="body", env=env)
    assert created.returncode == 0

    _, created_at, _ = parse_summary(created.stdout)
    date_prefix = created_at[:10]

    searched = run_tips("search", date_prefix, env=env)

    assert searched.returncode == 0
    assert created.stdout == searched.stdout


def test_search_without_query_lists_all_notes(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    first = run_tips("create", "first-note", input_text="body 1", env=env)
    second = run_tips("create", "second-note", input_text="body 2", env=env)

    assert first.returncode == 0
    assert second.returncode == 0

    searched = run_tips("search", env=env)

    assert searched.returncode == 0
    assert searched.stdout == f"{second.stdout}{first.stdout}"
    assert searched.stderr == ""


def test_create_reports_missing_file(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    result = run_tips("create", "missing", str(tmp_path / "missing.txt"), env=env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "error: file not found" in result.stderr


def test_create_reports_non_utf8_file(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    binary_file = tmp_path / "binary.txt"
    binary_file.write_bytes(b"\xff\xfe")

    result = run_tips("create", "binary", str(binary_file), env=env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "error: file is not valid UTF-8 text" in result.stderr


def test_show_reports_missing_note(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    result = run_tips("show", "99", env=env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "error: note with id 99 not found" in result.stderr


def test_delete_prompts_and_deletes_note(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    created = run_tips("create", "to-delete", input_text="body", env=env)
    note_id, created_at, title = parse_summary(created.stdout)

    deleted = run_tips("delete", str(note_id), input_text="y\n", env=env)

    assert deleted.returncode == 0
    assert deleted.stdout == f"Deleted note {note_id}\n"
    assert deleted.stderr == f"Delete note {note_id} [{created_at}] {title}? [y/N]: "

    shown = run_tips("show", str(note_id), env=env)
    assert shown.returncode == 1
    assert f"error: note with id {note_id} not found" in shown.stderr


def test_delete_cancels_without_confirmation(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    created = run_tips("create", "keep-me", input_text="body", env=env)
    note_id, created_at, title = parse_summary(created.stdout)

    deleted = run_tips("delete", str(note_id), input_text="n\n", env=env)

    assert deleted.returncode == 1
    assert deleted.stdout == ""
    assert deleted.stderr == f"Delete note {note_id} [{created_at}] {title}? [y/N]: Cancelled.\n"

    shown = run_tips("show", str(note_id), env=env)
    assert shown.returncode == 0
    assert shown.stdout == "keep-me\nbody\n"


def test_delete_reports_missing_note(tmp_path: Path) -> None:
    env = make_env(tmp_path)

    result = run_tips("delete", "99", input_text="y\n", env=env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "error: note with id 99 not found" in result.stderr


def test_delete_with_yes_flag_skips_confirmation(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    created = run_tips("create", "fast-delete", input_text="body", env=env)
    note_id, _, _ = parse_summary(created.stdout)

    deleted = run_tips("delete", "--yes", str(note_id), env=env)

    assert deleted.returncode == 0
    assert deleted.stdout == f"Deleted note {note_id}\n"
    assert deleted.stderr == ""

    shown = run_tips("show", str(note_id), env=env)
    assert shown.returncode == 1
    assert f"error: note with id {note_id} not found" in shown.stderr


def test_database_directory_is_created_automatically(tmp_path: Path) -> None:
    env = make_env(tmp_path)
    data_dir = tmp_path / "xdg-data"

    assert not data_dir.exists()

    created = run_tips("create", "auto-dir", input_text="", env=env)

    assert created.returncode == 0
    assert (data_dir / "tips" / "tips.db").exists()
