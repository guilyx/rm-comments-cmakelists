"""Command line: ``rm-cmake-comments [--check | --diff | -i] PATH...``.

Exit codes (same contract as ruff/black, so CI can rely on them):

* 0: nothing to do, or the files were rewritten
* 1: ``--check`` / ``--diff`` found comments to remove
* 2: bad usage, unreadable file, or CMake that doesn't parse
"""

import argparse
import difflib
import shutil
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TextIO

from rich.console import Console
from rich.text import Text

from . import __version__
from .core import COMMENTS, CMakeSyntaxError, scan, strip_comments

ACCENT = "#8b95f0"  # Ink & Iris accent (guilyx/branding)
CMAKE_GLOBS = ("CMakeLists.txt", "*.cmake")
SKIP_DIRS = frozenset({".git", "build", "_deps", "node_modules", ".venv", "venv"})


class Exit(IntEnum):
    OK = 0
    WOULD_CHANGE = 1
    ERROR = 2


class Mode(StrEnum):
    PRINT = "print"  # cleaned file to stdout
    WRITE = "write"  # -i
    CHECK = "check"  # --check
    DIFF = "diff"  # --diff


@dataclass(frozen=True, slots=True)
class FileResult:
    path: Path
    source: str
    cleaned: str
    comments: int

    @property
    def changed(self) -> bool:
        return self.cleaned != self.source


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rm-cmake-comments",
        description="Remove comments from CMakeLists.txt and *.cmake files. "
        "Directories are searched recursively. Prints the cleaned file unless a mode is given.",
        epilog="exit codes: 0 ok, 1 --check/--diff found comments, 2 error",
    )
    p.add_argument("paths", nargs="+", type=Path, help="files or directories ('-' reads stdin)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("-i", "--in-place", action="store_true", help="rewrite the files")
    mode.add_argument(
        "--check", action="store_true", help="change nothing; exit 1 if any file has comments"
    )
    mode.add_argument("--diff", action="store_true", help="change nothing; show a unified diff")
    p.add_argument(
        "--backup",
        metavar="SUFFIX",
        help="with --in-place, keep each original as FILE+SUFFIX (e.g. .bak)",
    )
    p.add_argument("--drop-blank-lines", action="store_true", help="also remove blank lines")
    p.add_argument(
        "--color",
        choices=("auto", "always", "never"),
        default="auto",
        help="colour for --check/--diff reports (default: auto)",
    )
    p.add_argument("-q", "--quiet", action="store_true", help="only print errors")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def iter_cmake_files(paths: Iterable[Path]) -> Iterator[Path]:
    """Yield files as given, and CMake files found under directories (sorted, deduplicated)."""
    seen: set[Path] = set()
    for path in paths:
        if path.is_dir():
            found = (
                f
                for pattern in CMAKE_GLOBS
                for f in path.rglob(pattern)
                if f.is_file() and not SKIP_DIRS.intersection(f.relative_to(path).parts[:-1])
            )
            candidates: Iterable[Path] = sorted(found)
        else:
            candidates = (path,)
        for f in candidates:
            if f not in seen:
                seen.add(f)
                yield f


def process(path: Path, text: str, *, keep_blank_lines: bool) -> FileResult:
    comments = sum(1 for s in scan(text) if s.kind in COMMENTS)
    cleaned = strip_comments(text, keep_blank_lines=keep_blank_lines)
    return FileResult(path, text, cleaned, comments)


def render_diff(result: FileResult) -> Text:
    """A coloured unified diff of one file, as rich Text."""
    name = str(result.path)
    lines = difflib.unified_diff(
        result.source.splitlines(keepends=True),
        result.cleaned.splitlines(keepends=True),
        fromfile=f"a/{name}",
        tofile=f"b/{name}",
    )
    out = Text()
    for line in lines:
        body = line if line.endswith("\n") else line + "\n"
        if line.startswith(("---", "+++")):
            style = "bold"
        elif line.startswith("@@"):
            style = ACCENT
        elif line.startswith("-"):
            style = "red"
        elif line.startswith("+"):
            style = "green"
        else:
            style = "dim"
        out.append(body, style=style)
    return out


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def main(argv: Sequence[str] | None = None, *, stdin: TextIO | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    mode = (
        Mode.WRITE
        if args.in_place
        else Mode.CHECK
        if args.check
        else Mode.DIFF
        if args.diff
        else Mode.PRINT
    )
    if args.backup and mode is not Mode.WRITE:
        parser.error("--backup only makes sense with --in-place")
    reads_stdin = any(str(p) == "-" for p in args.paths)
    if reads_stdin and mode is Mode.WRITE:
        parser.error("cannot rewrite stdin in place")

    color = {"auto": None, "always": True, "never": False}[args.color]
    # soft_wrap: never break a path or a diff line, whatever the terminal width.
    out = Console(force_terminal=color, no_color=color is False, highlight=False, soft_wrap=True)
    err = Console(
        stderr=True, force_terminal=color, no_color=color is False, highlight=False, soft_wrap=True
    )

    results: list[FileResult] = []
    errors = 0
    for path in iter_cmake_files(args.paths):
        try:
            if str(path) == "-":
                text = (stdin or sys.stdin).read()
            else:
                # newline="" keeps CRLF files CRLF (Path.read_text only takes it from 3.13).
                with path.open(encoding="utf-8", newline="") as f:
                    text = f.read()
            result = process(path, text, keep_blank_lines=not args.drop_blank_lines)
        except (OSError, UnicodeDecodeError, CMakeSyntaxError) as exc:
            err.print(f"[red]error[/red] {path}: {exc}", markup=True)
            errors += 1
            continue  # never write anything for a file we could not parse
        results.append(result)

        if mode is Mode.PRINT:
            sys.stdout.write(result.cleaned)
        elif mode is Mode.WRITE and result.changed:
            if args.backup:
                shutil.copy2(path, path.with_name(path.name + args.backup))
            with path.open("w", encoding="utf-8", newline="") as f:
                f.write(result.cleaned)
            if not args.quiet:
                err.print(f"cleaned {path} ({_plural(result.comments, 'comment')})")
        elif mode is Mode.CHECK and result.changed and not args.quiet:
            out.print(
                Text.assemble(
                    ("would clean ", "bold"),
                    str(path),
                    (f"  {_plural(result.comments, 'comment')}", "dim"),
                )
            )
        elif mode is Mode.DIFF and result.changed and not args.quiet:
            out.print(render_diff(result), end="")

    if not results and not errors:
        err.print("[red]error[/red] no CMakeLists.txt or *.cmake files found", markup=True)
        return Exit.ERROR

    changed = sum(r.changed for r in results)
    if mode in (Mode.CHECK, Mode.DIFF) and not args.quiet:
        clean = len(results) - changed
        summary = Text.assemble(
            (_plural(changed, "file"), f"bold {ACCENT}" if changed else "bold"),
            (" would be cleaned, ", ""),
            (_plural(clean, "file"), "bold"),
            (" already clean", ""),
        )
        if errors:
            summary.append(f", {_plural(errors, 'error')}", style="red")
        err.print(summary)

    if errors:
        return Exit.ERROR
    if mode in (Mode.CHECK, Mode.DIFF) and changed:
        return Exit.WOULD_CHANGE
    return Exit.OK
