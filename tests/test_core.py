import pytest

from rm_cmake_comments import CMakeSyntaxError, Kind, scan, strip_comments


def kinds(text: str) -> list[tuple[Kind, str]]:
    return [(s.kind, s.text) for s in scan(text)]


def test_scan_round_trips() -> None:
    src = 'set(A "x#y") # c\n#[[ b\n]]\nset(B [=[ # ]=])\n'
    assert "".join(s.text for s in scan(src)) == src


def test_plain_line_comment_and_trailing_comment() -> None:
    assert strip_comments("# header\nproject(p) # name\n") == "project(p)\n"


def test_hash_inside_quoted_argument_is_kept() -> None:
    assert strip_comments('set(URL "http://x/#frag") # c\n') == 'set(URL "http://x/#frag")\n'


def test_escaped_quote_does_not_end_the_string() -> None:
    src = 'message("a \\" #b") # c\n'
    assert strip_comments(src) == 'message("a \\" #b")\n'


def test_escaped_hash_outside_quotes_is_not_a_comment() -> None:
    assert strip_comments("message(a\\#b)\n") == "message(a\\#b)\n"


def test_hash_in_the_middle_of_an_unquoted_argument_starts_a_comment() -> None:
    assert strip_comments("message(foo#bar\n)\n") == "message(foo\n)\n"


@pytest.mark.parametrize(
    "src",
    [
        "set(B [[ # not a comment ]])\n",
        "set(B [=[ ]] # still inside ]=])\n",
        "set(B [==[ ]=] # ]] # ]==])\n",
    ],
)
def test_bracket_arguments_keep_their_hashes(src: str) -> None:
    assert strip_comments(src) == src


def test_bracket_argument_only_at_the_start_of_an_argument() -> None:
    # "a;[[" is one unquoted argument, so the "#" is a real comment.
    assert kinds("x(a;[[b#c]]\n)") == [
        (Kind.CODE, "x(a;[[b"),
        (Kind.LINE_COMMENT, "#c]]"),
        (Kind.CODE, "\n)"),
    ]


def test_bracket_comment_spanning_lines_is_removed_whole() -> None:
    src = "#[[ first\nmessage(hidden) ]]\nmessage(shown)\n"
    assert strip_comments(src) == "message(shown)\n"


def test_bracket_comment_level_must_match() -> None:
    src = "#[=[ x ]] message(hidden) ]=]\nmessage(shown)\n"
    assert strip_comments(src) == "message(shown)\n"


def test_bracket_comment_inline() -> None:
    assert strip_comments("add(a #[[c]] b)\n") == "add(a  b)\n"


@pytest.mark.parametrize("src", ["#[ x\n", "#  [[ x\n", "#[=x\n"])
def test_almost_bracket_comments_are_line_comments(src: str) -> None:
    assert scan(src)[0].kind is Kind.LINE_COMMENT
    assert strip_comments(src) == ""


def test_line_comment_does_not_continue_with_backslash() -> None:
    assert strip_comments("# c \\\nmessage(x)\n") == "message(x)\n"


def test_quoted_line_continuation_stays_inside_the_string() -> None:
    src = 'message("a \\\n#b")\n'
    assert strip_comments(src) == src


def test_comment_lines_inside_a_multi_line_call() -> None:
    src = "set(S\n  a.c # one\n  # whole line\n  b.c)\n"
    assert strip_comments(src) == "set(S\n  a.c\n  b.c)\n"


def test_blank_lines_kept_by_default_and_droppable() -> None:
    src = "a()\n\n# c\nb()\n"
    assert strip_comments(src) == "a()\n\nb()\n"
    assert strip_comments(src, keep_blank_lines=False) == "a()\nb()\n"


def test_crlf_line_endings_are_preserved() -> None:
    assert strip_comments("a() # c\r\n# d\r\nb()\r\n") == "a()\r\nb()\r\n"


def test_no_trailing_newline() -> None:
    assert strip_comments("a() # c") == "a()"


def test_line_numbers() -> None:
    segs = scan('a("x\ny")\n# c\n#[[\n]] \nb()')
    assert [(s.kind, s.line) for s in segs if s.kind is not Kind.CODE] == [
        (Kind.QUOTED, 1),
        (Kind.LINE_COMMENT, 3),
        (Kind.BRACKET_COMMENT, 4),
    ]


@pytest.mark.parametrize(
    ("src", "what"),
    [
        ('message("open\n', "quoted argument"),
        ("set(X [[ open\n", "bracket argument"),
        ("#[=[ open ]]\n", "bracket comment"),
    ],
)
def test_unterminated_constructs_raise(src: str, what: str) -> None:
    with pytest.raises(CMakeSyntaxError, match=what):
        strip_comments(src)
