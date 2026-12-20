"""Command line: rm-cmake-comments FILE... [-i [--backup SUFFIX]]"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from . import __version__
from .core import CMakeSyntaxError, strip_comments


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rm-cmake-comments",
        description="Remove comments from CMakeLists.txt / *.cmake files. "
        "Prints to stdout unless --in-place is given.",
    )
    p.add_argument("files", nargs="+", type=Path, help="files to clean ('-' reads stdin)")
    p.add_argument("-i", "--in-place", action="store_true", help="rewrite the files")
    p.add_argument(
        "--backup",
        metavar="SUFFIX",
        help="with --in-place, keep a copy of each original as FILE+SUFFIX (e.g. .bak)",
    )
    p.add_argument("--drop-blank-lines", action="store_true", help="also remove blank lines")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.backup and not args.in_place:
        _parser().error("--backup only makes sense with --in-place")
    if args.in_place and any(str(f) == "-" for f in args.files):
        _parser().error("cannot rewrite stdin in place")

    status = 0
    for path in args.files:
        try:
            # newline="" keeps CRLF files CRLF.
            if str(path) == "-":
                src = sys.stdin.read()
            else:
                with open(path, encoding="utf-8", newline="") as f:
                    src = f.read()
            cleaned = strip_comments(src, keep_blank_lines=not args.drop_blank_lines)
        except (OSError, UnicodeDecodeError, CMakeSyntaxError) as exc:
            print(f"rm-cmake-comments: {path}: {exc}", file=sys.stderr)
            status = 1
            continue  # never write anything for a file we could not parse

        if not args.in_place:
            sys.stdout.write(cleaned)
            continue
        if args.backup:
            shutil.copy2(path, path.with_name(path.name + args.backup))
        if cleaned != src:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(cleaned)
    return status
