# rm-cmake-comments

Remove comments from `CMakeLists.txt` and `*.cmake` files without breaking strings, bracket arguments or anything else CMake reads.

[![CI](https://github.com/guilyx/rm-comments-cmakelists/actions/workflows/ci.yml/badge.svg)](https://github.com/guilyx/rm-comments-cmakelists/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-8b95f0?style=flat)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-8b95f0?style=flat)](pyproject.toml)

![Same CMakeLists.txt through the 2020 version and v2: v1 drops project(), a URL with '#', a source file and a file(WRITE) call; v2 removes only the comments](docs/before-after.png)

## Learn from this project

Why you can't strip comments from source code with a regex, and how a 100-line state machine does it right. Flashcards and exercises in [docs/LEARNING.md](docs/LEARNING.md).

## Quick start

```bash
pip install git+https://github.com/guilyx/rm-comments-cmakelists
rm-cmake-comments CMakeLists.txt                  # print the cleaned file
rm-cmake-comments -i --backup .bak CMakeLists.txt  # rewrite it, keep a copy
```

Also: `python -m rm_cmake_comments`, `-` reads stdin, `--drop-blank-lines`.

## What it handles

| Input | Result |
| :--- | :--- |
| `# line comment` | removed, and the line goes with it |
| `project(p) # trailing` | `project(p)` |
| `#[[ ... ]]`, `#[=[ ... ]=]` over many lines | removed whole |
| `"has # inside"` | kept |
| `[[ # ]]`, `[==[ ]] # ]==]` bracket arguments | kept |
| `a\#b` escaped hash | kept |
| unterminated string or bracket | error, file left untouched |

Every case is checked against `cmake -P` in [`tests/test_cli.py`](tests/test_cli.py): the stripped file has to print exactly what the original prints.

## Develop

```bash
pip install -e '.[dev]'
ruff check . && ruff format --check . && pytest
```

## v2 vs the 2020 version

The first version dropped every line that contained a `#`, so it deleted code with a trailing comment or a `#` in a string, left half of every bracket comment behind, and emptied any file whose name didn't end in `.txt`. v2 is a rewrite.

## License

[MIT](LICENSE)
