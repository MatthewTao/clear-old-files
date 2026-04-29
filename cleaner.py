#!/usr/bin/env python3
import argparse
import os
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "clear-old-files.db"

_CREATE_FOLDERS = """
CREATE TABLE IF NOT EXISTS folders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    path        TEXT    UNIQUE NOT NULL,
    max_age_days INTEGER NOT NULL,
    recursive   INTEGER NOT NULL DEFAULT 1
)"""

_CREATE_LOG = """
CREATE TABLE IF NOT EXISTS deletion_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    folder_id   INTEGER REFERENCES folders(id) ON DELETE SET NULL,
    file_path   TEXT NOT NULL,
    file_mtime  TEXT NOT NULL,
    deleted_at  TEXT NOT NULL
)"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(_CREATE_FOLDERS)
    conn.execute(_CREATE_LOG)
    conn.commit()
    return conn


def cmd_add(args):
    path = str(Path(args.path).resolve())
    recursive = 0 if not args.recursive else 1
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO folders (path, max_age_days, recursive)
               VALUES (?, ?, ?)
               ON CONFLICT(path) DO UPDATE SET
                   max_age_days = excluded.max_age_days,
                   recursive    = excluded.recursive""",
            (path, args.days, recursive),
        )
    rec_label = "recursive" if recursive else "top-level only"
    print(f"Added: {path}  (max_age={args.days}d, {rec_label})")


def cmd_remove(args):
    path = str(Path(args.path).resolve())
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM folders WHERE path = ?", (path,))
        if cur.rowcount == 0:
            print(f"Not found: {path}", file=sys.stderr)
            sys.exit(1)
    print(f"Removed: {path}")


def cmd_list(args):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT path, max_age_days, recursive FROM folders ORDER BY path"
        ).fetchall()
    if not rows:
        print("No folders configured.")
        return
    for path, days, recursive in rows:
        rec_label = "recursive" if recursive else "top-level only"
        print(f"{path}  (max_age={days}d, {rec_label})")


def cmd_run(args):
    dry_run = args.dry_run
    now = datetime.now()
    now_iso = now.isoformat(timespec="seconds")

    with get_conn() as conn:
        folders = conn.execute(
            "SELECT id, path, max_age_days, recursive FROM folders"
        ).fetchall()

        for folder_id, folder_path, max_age_days, recursive in folders:
            if not os.path.isdir(folder_path):
                print(
                    f"Warning: folder not found, skipping: {folder_path}",
                    file=sys.stderr,
                )
                continue

            cutoff = now - timedelta(days=max_age_days)

            if recursive:
                file_iter = (
                    os.path.join(root, f)
                    for root, _dirs, files in os.walk(folder_path)
                    for f in files
                )
            else:
                file_iter = (
                    os.path.join(folder_path, f)
                    for f in os.listdir(folder_path)
                    if os.path.isfile(os.path.join(folder_path, f))
                )

            for file_path in file_iter:
                try:
                    mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                except PermissionError:
                    print(
                        f"Warning: permission error reading, skipping: {file_path}",
                        file=sys.stderr,
                    )
                    continue

                if mtime >= cutoff:
                    continue

                mtime_iso = mtime.isoformat(timespec="seconds")

                if dry_run:
                    print(f"[DRY RUN] Would delete: {file_path}  (mtime={mtime_iso})")
                else:
                    try:
                        os.remove(file_path)
                        print(f"Deleted: {file_path}")
                    except PermissionError:
                        print(
                            f"Warning: permission error deleting, skipping: {file_path}",
                            file=sys.stderr,
                        )
                        continue
                    else:
                        conn.execute(
                            """INSERT INTO deletion_log (folder_id, file_path, file_mtime, deleted_at)
                               VALUES (?, ?, ?, ?)""",
                            (folder_id, file_path, mtime_iso, now_iso),
                        )
        conn.commit()


def cmd_log(args):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT file_path, file_mtime, deleted_at
               FROM deletion_log
               ORDER BY id DESC
               LIMIT ?""",
            (args.limit,),
        ).fetchall()
    if not rows:
        print("No deletion log entries.")
        return
    for file_path, file_mtime, deleted_at in rows:
        print(f"{deleted_at}  {file_path}  (mtime={file_mtime})")


def main():
    parser = argparse.ArgumentParser(
        description="Delete files older than a configured age threshold."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add or update a folder in the watch list")
    p_add.add_argument("path", help="Folder to watch")
    p_add.add_argument(
        "--days",
        type=int,
        required=True,
        metavar="N",
        help="Delete files not modified in the last N days",
    )
    rec = p_add.add_mutually_exclusive_group()
    rec.add_argument(
        "--recursive",
        dest="recursive",
        action="store_true",
        default=True,
        help="Recurse into subdirectories (default)",
    )
    rec.add_argument(
        "--no-recursive",
        dest="recursive",
        action="store_false",
        help="Only check files directly inside the folder",
    )
    p_add.set_defaults(func=cmd_add)

    p_remove = sub.add_parser("remove", help="Remove a folder from the watch list")
    p_remove.add_argument("path", help="Folder path to remove")
    p_remove.set_defaults(func=cmd_remove)

    p_list = sub.add_parser(
        "list", help="Show all configured folders and their settings"
    )
    p_list.set_defaults(func=cmd_list)

    p_run = sub.add_parser(
        "run", help="Scan all configured folders and delete old files"
    )
    p_run.add_argument(
        "--dry-run",
        action="store_true",
        help="Print files that would be deleted; do not delete anything",
    )
    p_run.set_defaults(func=cmd_run)

    p_log = sub.add_parser("log", help="Display the deletion log")
    p_log.add_argument(
        "--limit",
        type=int,
        default=50,
        metavar="N",
        help="Show the N most recent entries (default: 50)",
    )
    p_log.set_defaults(func=cmd_log)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
