# tips

A small CLI memo app backed by SQLite.

## Commands

```bash
uv sync
uv run tips create "shopping" notes.txt
printf 'milk\nbread\n' | uv run tips create "grocery"
uv run tips search shop
uv run tips search
uv run tips show 1
printf 'y\n' | uv run tips delete 1
uv run tips delete --yes 1
```

## Global install with uv

Install from the current project:

```bash
uv tool install .
```

Install in editable mode during development:

```bash
uv tool install --editable .
```

If `tips` is not on your `PATH`, run:

```bash
uv tool update-shell
```
