"""Command line entry point for the disk usage reporter."""

import argparse
import sys
from pathlib import Path

from report import render_rows, scan, to_json, top_entries, write_snapshot

MB = 1024 * 1024


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="diskrep",
        description="Summarize disk usage per top-level directory.",
    )
    parser.add_argument("root", type=Path, help="directory to inspect")
    parser.add_argument(
        "--top",
        type=int,
        default=15,
        help="number of directories to print (default: 15)",
    )
    parser.add_argument(
        "--min-mb",
        type=float,
        default=0.0,
        help="skip directories smaller than this many MiB",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument("--db", type=Path, default=None, help="optional sqlite snapshot file")
    return parser


def run(args: argparse.Namespace) -> int:
    if args.top <= 0:
        print("diskrep: --top must be a positive integer", file=sys.stderr)
        return 2
    if args.min_mb < 0:
        print("diskrep: --min-mb cannot be negative", file=sys.stderr)
        return 2
    if not args.root.is_dir():
        print(f"diskrep: {args.root} is not a directory", file=sys.stderr)
        return 1
    entries = scan(args.root, int(args.min_mb * MB))
    selected = top_entries(entries, args.top)
    if args.db is not None:
        write_snapshot(args.db, args.root, selected)
    if args.json:
        print(to_json(selected, args.root))
    elif selected:
        print(render_rows(selected))
    else:
        print("no directories matched the threshold")
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
