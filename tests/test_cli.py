import io
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from rm_cmake_comments.cli import Exit, iter_cmake_files, main

FIXTURES = Path(__file__).parent / "fixtures"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_stdout_by_default_and_file_untouched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(tmp_path / "CMakeLists.txt", "# c\nproject(p)\n")
    assert main([str(f)]) == Exit.OK
    assert capsys.readouterr().out == "project(p)\n"
    assert f.read_text() == "# c\nproject(p)\n"


def test_stdin(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["-"], stdin=io.StringIO("a() # c\n")) == Exit.OK
    assert capsys.readouterr().out == "a()\n"


def test_in_place_with_backup(tmp_path: Path) -> None:
    f = write(tmp_path / "rules.cmake", "set(A 1) # c\n")  # v1 wiped any file not ending in .txt
    assert main(["-i", "--backup", ".bak", "-q", str(f)]) == Exit.OK
    assert f.read_text() == "set(A 1)\n"
    assert (tmp_path / "rules.cmake.bak").read_text() == "set(A 1) # c\n"


def test_check_reports_and_exits_1_without_writing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dirty = write(tmp_path / "CMakeLists.txt", "a() # c\n#[[x]]\n")
    clean = write(tmp_path / "sub" / "x.cmake", "b()\n")
    assert main(["--check", "--color", "never", str(tmp_path)]) == Exit.WOULD_CHANGE
    out, err = capsys.readouterr()
    assert f"would clean {dirty}  2 comments" in out
    assert str(clean) not in out
    assert "1 file would be cleaned, 1 file already clean" in err
    assert dirty.read_text() == "a() # c\n#[[x]]\n"


def test_check_passes_on_clean_tree(tmp_path: Path) -> None:
    write(tmp_path / "CMakeLists.txt", "a()\n")
    assert main(["--check", "-q", str(tmp_path)]) == Exit.OK


def test_diff_is_a_unified_diff(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = write(tmp_path / "CMakeLists.txt", "a() # c\nb()\n")
    assert main(["--diff", "--color", "never", str(f)]) == Exit.WOULD_CHANGE
    out = capsys.readouterr().out
    assert f"--- a/{f}" in out
    assert "-a() # c\n+a()\n b()\n" in out


def test_color_always_emits_ansi(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = write(tmp_path / "CMakeLists.txt", "a() # c\n")
    main(["--diff", "--color", "always", str(f)])
    assert "\x1b[" in capsys.readouterr().out


def test_directories_are_searched_and_build_dirs_skipped(tmp_path: Path) -> None:
    a = write(tmp_path / "CMakeLists.txt", "")
    b = write(tmp_path / "cmake" / "Find.cmake", "")
    write(tmp_path / "build" / "CMakeLists.txt", "")
    write(tmp_path / "notes.txt", "")
    assert list(iter_cmake_files([tmp_path, a])) == [a, b]


def test_syntax_error_leaves_file_alone(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = write(tmp_path / "CMakeLists.txt", 'message("unterminated\n')
    assert main(["-i", str(f)]) == Exit.ERROR
    assert f.read_text() == 'message("unterminated\n'
    assert "unterminated quoted argument" in capsys.readouterr().err


def test_missing_file_is_an_error(tmp_path: Path) -> None:
    assert main([str(tmp_path / "nope.cmake")]) == Exit.ERROR


def test_empty_directory_is_an_error(tmp_path: Path) -> None:
    assert main(["--check", str(tmp_path)]) == Exit.ERROR


@pytest.mark.parametrize(
    "argv",
    [["--backup", ".bak", "x"], ["--check", "--diff", "x"], ["-i", "-"]],
)
def test_bad_usage_exits_2(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2


def test_module_entry_point(tmp_path: Path) -> None:
    f = write(tmp_path / "CMakeLists.txt", "a() # c\n")
    out = subprocess.run(
        [sys.executable, "-m", "rm_cmake_comments", str(f)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert out == "a()\n"


@pytest.mark.skipif(shutil.which("cmake") is None, reason="cmake not installed")
def test_cmake_sees_the_same_program_after_stripping(tmp_path: Path) -> None:
    """The real oracle: cmake -P must print exactly the same thing before and after."""
    src = (FIXTURES / "tricky.cmake").read_text()
    before = write(tmp_path / "before.cmake", src)
    after = write(tmp_path / "after.cmake", src)
    assert main(["-i", "-q", str(after)]) == Exit.OK
    assert "#[[" not in after.read_text()

    def run(p: Path) -> str:
        r = subprocess.run(["cmake", "-P", str(p)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stderr  # message() without a mode prints to stderr

    assert run(before) == run(after)
    assert "hidden" not in run(after)
