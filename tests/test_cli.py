import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from rm_cmake_comments.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def test_stdout_by_default_and_file_untouched(tmp_path, capsys):
    f = tmp_path / "CMakeLists.txt"
    f.write_text("# c\nproject(p)\n")
    assert main([str(f)]) == 0
    assert capsys.readouterr().out == "project(p)\n"
    assert f.read_text() == "# c\nproject(p)\n"


def test_in_place_with_backup(tmp_path):
    f = tmp_path / "rules.cmake"  # the 2020 version wiped any file not ending in .txt
    f.write_text("set(A 1) # c\n")
    assert main(["-i", "--backup", ".bak", str(f)]) == 0
    assert f.read_text() == "set(A 1)\n"
    assert (tmp_path / "rules.cmake.bak").read_text() == "set(A 1) # c\n"


def test_syntax_error_leaves_file_alone(tmp_path, capsys):
    f = tmp_path / "CMakeLists.txt"
    f.write_text('message("unterminated\n')
    assert main(["-i", str(f)]) == 1
    assert f.read_text() == 'message("unterminated\n'
    assert "unterminated quoted argument" in capsys.readouterr().err


def test_backup_requires_in_place(tmp_path):
    with pytest.raises(SystemExit):
        main(["--backup", ".bak", str(tmp_path / "x")])


def test_module_entry_point(tmp_path):
    f = tmp_path / "CMakeLists.txt"
    f.write_text("a() # c\n")
    out = subprocess.run(
        [sys.executable, "-m", "rm_cmake_comments", str(f)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert out == "a()\n"


@pytest.mark.skipif(shutil.which("cmake") is None, reason="cmake not installed")
def test_cmake_sees_the_same_program_after_stripping(tmp_path):
    """The real oracle: cmake -P must print exactly the same thing before and after."""
    src = (FIXTURES / "tricky.cmake").read_text()
    before = tmp_path / "before.cmake"
    after = tmp_path / "after.cmake"
    before.write_text(src)
    after.write_text(src)
    assert main(["-i", str(after)]) == 0
    assert "#[[" not in after.read_text()

    def run(p):
        r = subprocess.run(["cmake", "-P", str(p)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stderr  # message() without a mode prints to stderr

    assert run(before) == run(after)
    assert "hidden" not in run(after)
