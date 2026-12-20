# rm-cmake-comments

Remove comments from `CMakeLists.txt` and `*.cmake` files without breaking strings, bracket arguments or anything else CMake reads. Fix them, check them in CI, or run it as a pre-commit hook.

[![CI](https://github.com/guilyx/rm-comments-cmakelists/actions/workflows/ci.yml/badge.svg)](https://github.com/guilyx/rm-comments-cmakelists/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-8b95f0?style=flat)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-8b95f0?style=flat)](pyproject.toml)
[![mypy: strict](https://img.shields.io/badge/mypy-strict-8b95f0?style=flat)](pyproject.toml)

![rm-cmake-comments --check listing two files with their comment counts and exiting 1, then --diff showing a coloured unified diff of data/CMakeLists.txt](docs/cli.png)

## Learn from this project

Why you can't strip comments from source code with a regex, how a 100-line state machine does it right, and how to test it with properties and a real oracle. Flashcards and exercises in [docs/LEARNING.md](docs/LEARNING.md).

## Quick start

```bash
uv tool install git+https://github.com/guilyx/rm-comments-cmakelists   # or: pipx install ...
rm-cmake-comments CMakeLists.txt          # print the cleaned file
rm-cmake-comments --diff .                # review every CMake file under .
rm-cmake-comments --check .               # CI: exit 1 if any comment is left
rm-cmake-comments -i --backup .bak .      # rewrite, keep copies
```

Exit codes: `0` ok, `1` `--check`/`--diff` found comments, `2` error. Directories are searched for `CMakeLists.txt` and `*.cmake`, skipping `build/`, `.git/` and `_deps/`. `-` reads stdin.

### pre-commit

```yaml
repos:
  - repo: https://github.com/guilyx/rm-comments-cmakelists
    rev: v2.1.0   # a tag or commit
    hooks:
      - id: rm-cmake-comments-check   # fail on comments
        language_version: python3.12  # needs 3.12+; drop if pre-commit already runs on it
      # - id: rm-cmake-comments       # or strip them
```

## What it handles

| Input | Result |
| :--- | :--- |
| `# line comment` | removed, and the line goes with it |
| `project(p) # trailing` | `project(p)` |
| `#[[ ... ]]`, `#[=[ ... ]=]` over many lines | removed whole |
| `"has # inside"` | kept |
| `[[ # ]]`, `[==[ ]] # ]==]` bracket arguments | kept |
| `a\#b` escaped hash | kept |
| unterminated string or bracket | error (exit 2), file left untouched |

Tested three ways: hand-written cases, Hypothesis properties (idempotent, lossless, nothing but comments removed), and real `cmake -P`, which must print the same output before and after.

## Develop

```bash
uv sync
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

## v2 vs the 2020 version

The first version dropped every line that contained a `#`. It deleted code with a trailing comment or a `#` in a string, left half of every bracket comment behind, and emptied any file whose name didn't end in `.txt`.

![Same CMakeLists.txt through v1 and v2](docs/before-after.png)

## License

[MIT](LICENSE)
