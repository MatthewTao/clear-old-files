# clear-old-files

A small Python utility that deletes files older than a configured age threshold. Folders to watch and their per-folder settings are stored in a local SQLite database, so no separate config file is needed.

## Requirements

- Python 3.8+
- No third-party packages — stdlib only

## Quick start

```bash
# Add a folder to the watch list (delete files not modified in 30+ days)
python cleaner.py add /path/to/folder --days 30

# Preview what would be deleted (no files are removed)
python cleaner.py run --dry-run

# Run for real
python cleaner.py run
```

## Database

The SQLite database is stored in the project directory as `clear-old-files.db`. It is created automatically on first use.

## CLI reference

### `add`

Add or update a folder in the watch list.

```
python cleaner.py add <path> --days N [--recursive | --no-recursive]
```

| Flag | Description |
|------|-------------|
| `--days N` | Delete files whose modification time is older than N days |
| `--recursive` | Recurse into subdirectories (default) |
| `--no-recursive` | Only check files directly inside the folder |

If the folder is already in the database, its settings are updated.

### `remove`

Remove a folder from the watch list.

```
python cleaner.py remove <path>
```

### `list`

Show all configured folders and their settings.

```
python cleaner.py list
```

### `run`

Scan all configured folders and delete files past their age threshold.

```
python cleaner.py run [--dry-run]
```

| Flag | Description |
|------|-------------|
| `--dry-run` | Print files that would be deleted; do not delete anything |

Age is measured by the file's last modification time (mtime). Deletion events are recorded in the database for auditing, including dry-run events.

### `log`

Display the deletion log.

```
python cleaner.py log [--limit N]
```

| Flag | Description |
|------|-------------|
| `--limit N` | Show the N most recent entries (default: 50) |

## Examples

```bash
# Watch a downloads folder, delete files older than 14 days, top-level only
python cleaner.py add ~/Downloads --days 14 --no-recursive

# Watch a temp directory recursively, delete files older than 1 day
python cleaner.py add /tmp/scratch --days 1 --recursive

# Check what would be removed before committing
python cleaner.py run --dry-run

# Confirm the dry-run log looks right, then run for real
python cleaner.py log --dry-run-only
python cleaner.py run

# Remove a folder from monitoring
python cleaner.py remove ~/Downloads
```

## Notes

- Directories themselves are never deleted, only files.
- Files that cannot be read due to permission errors are skipped with a warning.
- Folders configured in the database that no longer exist on disk are skipped with a warning.
