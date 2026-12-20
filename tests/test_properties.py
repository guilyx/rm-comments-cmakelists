"""Property-based tests: Hypothesis generates the inputs, we state what must always hold."""

import shutil
import subprocess
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from rm_cmake_comments import COMMENTS, CMakeSyntaxError, scan, strip_comments

# Characters that matter to the grammar, plus a few ordinary ones.
TRICKY = st.text(alphabet='#[]=" \\\n\r\tab()$;{}', max_size=60)

# Pieces of valid CMake that print something, so cmake -P can tell if we broke them.
CALLS = [
    'message("q #{} \\"x\\"")',
    "message(u{})",
    "message(e\\#{})",
    "message(x [[b # {}]])",
    "message(x [=[ ]] # {} ]=])",
    'message("cont \\\n# {}")',
]
COMMENT_STYLES = ["", " # c{}", " #[[ c{} ]]", " #[==[ ]] c{} ]==]"]
STANDALONE = ["# line {}", "#[[ block\n{} ]]", "#[=[ x ]] {} ]=]", "", "#  [[ not bracket {}"]


@st.composite
def cmake_programs(draw: st.DrawFn) -> str:
    lines = []
    for k in range(draw(st.integers(1, 8))):
        if draw(st.booleans()):
            lines.append(
                draw(st.sampled_from(CALLS)).format(k)
                + draw(st.sampled_from(COMMENT_STYLES)).format(k)
            )
        else:
            lines.append(draw(st.sampled_from(STANDALONE)).format(k))
    return "\n".join(lines) + draw(st.sampled_from(["", "\n"]))


@given(TRICKY)
def test_scanner_either_round_trips_or_raises(text: str) -> None:
    """No input can make the scanner lose or invent a byte, or crash with anything else."""
    try:
        segments = scan(text)
    except CMakeSyntaxError:
        return
    assert "".join(s.text for s in segments) == text


@given(cmake_programs())
def test_stripping_is_idempotent(src: str) -> None:
    once = strip_comments(src)
    assert strip_comments(once) == once


@given(cmake_programs())
def test_no_comment_survives(src: str) -> None:
    assert not [s for s in scan(strip_comments(src)) if s.kind in COMMENTS]


@given(cmake_programs())
def test_non_comment_text_is_kept_in_order(src: str) -> None:
    """Every quoted and bracket argument comes out unchanged and in the same order."""
    kept = [s.text for s in scan(src) if s.kind.name in ("QUOTED", "BRACKET_ARG")]
    after = [s.text for s in scan(strip_comments(src)) if s.kind.name in ("QUOTED", "BRACKET_ARG")]
    assert after == kept


@pytest.mark.skipif(shutil.which("cmake") is None, reason="cmake not installed")
@settings(
    max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(cmake_programs())
def test_cmake_prints_the_same_before_and_after(tmp_path: Path, src: str) -> None:
    def run(text: str) -> subprocess.CompletedProcess[str]:
        f = tmp_path / "p.cmake"
        f.write_text(text, encoding="utf-8")
        return subprocess.run(["cmake", "-P", str(f)], capture_output=True, text=True)

    before, after = run(src), run(strip_comments(src))
    assert before.returncode == after.returncode == 0, before.stderr
    assert before.stderr == after.stderr
