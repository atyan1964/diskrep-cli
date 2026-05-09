"""Size accounting helpers for the disk usage reporter.

The module is intentionally limited to the standard library: the tool is meant
to run on freshly provisioned hosts where nothing has been installed yet. All
sizes are kept in bytes internally and only formatted at the edge.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

UNITS = ("B", "KiB", "MiB", "GiB", "TiB")


def format_bytes(value: int) -> str:
    """Format a byte count with binary units and one decimal place."""
    size = float(value)
    for unit in UNITS[:-1]:
        if size < 1024.0:
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} {UNITS[-1]}"


def directory_size(path: Path) -> tuple[int, int]:
    """Walk path and return (total bytes, regular file count)."""
    total = 0
    files = 0
    for child in path.rglob("*"):
        try:
            if child.is_file() and not child.is_symlink():
                total += child.stat().st_size
                files += 1
        except OSError:
            continue
    return total, files


def scan(root: Path, min_bytes: int = 0) -> list[dict]:
    """Summarize each immediate subdirectory of root, largest first.

    Symlinked directories are skipped so a scan cannot escape the root, and
    unreadable entries are dropped instead of aborting the whole run.
    """
    if not root.is_dir():
        raise ValueError(f"{root} is not a directory")
    entries = []
    for child in root.iterdir():
        if child.is_symlink() or not child.is_dir():
            continue
        try:
            total, files = directory_size(child)
        except OSError:
            continue
        if total < min_bytes:
            continue
        entries.append({"name": child.name, "bytes": total, "files": files})
    entries.sort(key=lambda item: (-item["bytes"], item["name"]))
    return entries


def top_entries(entries: list[dict], limit: int) -> list[dict]:
    """Return at most limit entries, preserving the size ordering."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    return entries[:limit]


def render_rows(entries: list[dict]) -> str:
    """Render entries as a fixed-width table with one row per directory."""
    width = max((len(item["name"]) for item in entries), default=4)
    lines = []
    for item in entries:
        lines.append(
            f"{item['name']:<{width}}  {format_bytes(item['bytes']):>10}  {item['files']:>6} files"
        )
    return "\n".join(lines)


def to_json(entries: list[dict], root: Path) -> str:
    """Serialize a scan result as stable, indented JSON."""
    payload = {"root": str(root), "entries": entries}
    return json.dumps(payload, indent=2, sort_keys=True)


def write_snapshot(db_path: Path, root: Path, entries: list[dict]) -> None:
    """Store the rows for one root in a sqlite snapshot file."""
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS usage ("
            "root TEXT NOT NULL, name TEXT NOT NULL, "
            "bytes INTEGER NOT NULL, files INTEGER NOT NULL)"
        )
        connection.execute("DELETE FROM usage WHERE root = ?", (str(root),))
        connection.executemany(
            "INSERT INTO usage (root, name, bytes, files) VALUES (?, ?, ?, ?)",
            [(str(root), item["name"], item["bytes"], item["files"]) for item in entries],
        )
        connection.commit()
    finally:
        connection.close()


def load_snapshot(db_path: Path, root: Path) -> list[dict]:
    """Read back the rows previously stored for one root."""
    connection = sqlite3.connect(db_path)
    try:
        rows = connection.execute(
            "SELECT name, bytes, files FROM usage WHERE root = ? "
            "ORDER BY bytes DESC, name ASC",
            (str(root),),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        connection.close()
    return [{"name": name, "bytes": size, "files": files} for name, size, files in rows]
