---
name: clear-old-files developer guide
description: Context for AI assistants and contributors working on this project
type: project
---

# CLAUDE.md — clear-old-files

## What this project does

`cleaner.py` is a single-file, stdlib-only Python CLI that deletes files whose modification time exceeds a per-folder age threshold. Configuration and audit history are stored in a local SQLite database (`clear-old-files.db`).

## File map

| File | Purpose |
|------|---------|
| `cleaner.py` | All logic: CLI parsing, DB init, folder management, file scanning, deletion |
| `clear-old-files.db` | Auto-created SQLite database; not committed to git |
| `README.md` | User-facing documentation |

## Database schema

Two tables, both defined near the top of `cleaner.py`:

**`folders`** — watch list

| Column | Type | Notes |
|--------|------|-------|
| `id` | INTEGER PK | autoincrement |
| `path` | TEXT UNIQUE | absolute path to folder |
| `max_age_days` | INTEGER | threshold in days (mtime-based) |
| `recursive` | INTEGER | 0 = top-level only, 1 = recurse |

**`deletion_log`** — audit trail

| Column | Type | Notes |
|--------|------|-------|
| `id` | INTEGER PK | autoincrement |
| `folder_id` | INTEGER FK | references `folders.id`, SET NULL on delete |
| `file_path` | TEXT | absolute path of the file |
| `file_mtime` | TEXT | ISO-8601 mtime at time of deletion |
| `deleted_at` | TEXT | ISO-8601 timestamp of the run |

## Design decisions

- **No dependencies** — keeps deployment and installation trivial.
- **mtime for age** — modification time is the most meaningful signal for "stale" files.
- **Days as the threshold unit** — simple integer, avoids duration string parsing.
- **Recursion is per-folder** — some watch targets need deep scans, others should not touch subdirectories.
- **Dry-run entries are logged** — lets users audit what *would* have been deleted before committing.
- **DB in project directory** — makes the database easy to find and back up alongside the script.
