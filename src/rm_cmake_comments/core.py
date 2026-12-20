"""Strip comments from CMake code without touching anything else.

CMake's grammar is small but a regex can't follow it: a ``#`` is only a
comment outside quoted arguments and bracket arguments, and a bracket
comment ``#[==[ ... ]==]`` can span lines. So we scan the text once with a
tiny state machine and label every piece of it.

Grammar reference: cmake-language(7), sections "Comments", "Bracket
Argument", "Quoted Argument" and "Escape Sequences".
"""

import re
from dataclasses import dataclass
from enum import Enum

__all__ = ["COMMENTS", "CMakeSyntaxError", "Kind", "Segment", "scan", "strip_comments"]


class Kind(Enum):
    CODE = "code"
    QUOTED = "quoted"  # "..." argument, quotes included
    BRACKET_ARG = "bracket_arg"  # [==[ ... ]==]
    LINE_COMMENT = "line_comment"  # # ... up to (not including) the newline
    BRACKET_COMMENT = "bracket_comment"  # #[==[ ... ]==]


COMMENTS: frozenset[Kind] = frozenset({Kind.LINE_COMMENT, Kind.BRACKET_COMMENT})


@dataclass(frozen=True)
class Segment:
    kind: Kind
    text: str
    line: int  # 1-based line where the segment starts


class CMakeSyntaxError(ValueError):
    """Raised for an unterminated quoted/bracket argument or bracket comment."""


# "[" then any number of "=" then "[" — the opening of a bracket argument.
_BRACKET_OPEN = re.compile(r"\[(=*)\[")

# A bracket argument may only start a new argument: after whitespace or a
# parenthesis, or at the start of the file. "a;[[x]]" and "\"a\"[[x]]" are not
# bracket arguments (checked against cmake 3.28).
_TOKEN_BREAK = " \t\r\n()"


def scan(text: str) -> list[Segment]:
    """Split CMake source into labelled segments. ``"".join`` gives ``text`` back."""
    segments: list[Segment] = []
    i, n, line = 0, len(text), 1
    code_start, code_line = 0, 1

    def flush_code(end: int) -> None:
        if end > code_start:
            segments.append(Segment(Kind.CODE, text[code_start:end], code_line))

    def find_close(level: str, start: int, what: str, opened_at: int) -> int:
        close = "]" + level + "]"
        j = text.find(close, start)
        if j < 0:
            raise CMakeSyntaxError(f"line {opened_at}: unterminated {what}")
        return j + len(close)

    while i < n:
        c = text[i]

        if c == "\\":
            # Escape sequence outside quotes: "\#" is a literal '#', not a comment.
            if text.startswith("\n", i + 1):
                line += 1
            i += 2
            continue

        if c == '"':
            flush_code(i)
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1  # \" and \<newline> stay inside
            if j >= n:
                raise CMakeSyntaxError(f"line {line}: unterminated quoted argument")
            end = j + 1
            segments.append(Segment(Kind.QUOTED, text[i:end], line))

        elif c == "#":
            flush_code(i)
            m = _BRACKET_OPEN.match(text, i + 1)
            if m:
                end = find_close(m.group(1), m.end(), "bracket comment", line)
                kind = Kind.BRACKET_COMMENT
            else:
                nl = text.find("\n", i)
                end = n if nl < 0 else nl  # never eats the newline; "\" does not continue it
                if end > i and text[end - 1] == "\r":
                    end -= 1  # keep CRLF line endings intact
                kind = Kind.LINE_COMMENT
            segments.append(Segment(kind, text[i:end], line))

        elif (
            c == "["
            and (i == 0 or text[i - 1] in _TOKEN_BREAK)
            and (opening := _BRACKET_OPEN.match(text, i))
        ):
            flush_code(i)
            end = find_close(opening.group(1), opening.end(), "bracket argument", line)
            segments.append(Segment(Kind.BRACKET_ARG, text[i:end], line))

        else:
            if c == "\n":
                line += 1
            i += 1
            continue

        line += text.count("\n", i, end)
        i = end
        code_start, code_line = i, line

    flush_code(n)
    return segments


def strip_comments(text: str, *, keep_blank_lines: bool = True) -> str:
    """Return ``text`` with every CMake comment removed.

    - Code, quoted and bracket arguments are kept byte for byte.
    - A line that held only a comment is dropped.
    - Trailing whitespace left in front of a removed comment is trimmed.
    - Blank lines that were already blank are kept unless
      ``keep_blank_lines`` is False.
    """
    marker = "\x00"
    if marker in text:  # pragma: no cover - CMake files never contain NUL
        raise CMakeSyntaxError("input contains a NUL byte")

    out = "".join(marker if s.kind in COMMENTS else s.text for s in scan(text))

    lines = []
    for raw in out.splitlines(keepends=True):
        body = raw.rstrip("\r\n")
        ending = raw[len(body) :]
        if marker in body:
            body = body.replace(marker, "").rstrip()
            if not body.strip():
                continue  # the line was only a comment
        elif not body.strip() and not keep_blank_lines:
            continue
        lines.append(body + ending)
    return "".join(lines)
