# Contributing

Thanks for helping. This is a small project, so the process is light.

## Setup

You need [uv](https://docs.astral.sh/uv/). It installs the right Python for you.

```bash
git clone https://github.com/guilyx/rm-comments-cmakelists
cd rm-comments-cmakelists
uv sync
uv run rm-cmake-comments --diff data/
```

## Making a change

1. Open an issue first for anything bigger than a small fix.
2. Branch from `master`: `fix/short-name`, `feat/short-name` or `docs/short-name`.
3. Grammar changes go in `src/rm_cmake_comments/core.py`. Check the behaviour with real
   `cmake -P` first and add the case to `tests/fixtures/tricky.cmake` and `tests/test_core.py`.
4. Run the full check before you push:

   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
   ```

5. Open a pull request and fill in the template.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/): `fix: keep CRLF in bracket comments`,
`feat: add --stats`, `docs: ...`, `chore: ...`, `test: ...`.

## Pull request checklist

- CI is green (ruff, mypy, pytest on 3.12 to 3.14, pre-commit hook)
- New behaviour has tests, and grammar changes were checked against `cmake -P`
- README and CHANGELOG are updated when behaviour changes

Security issues go through [SECURITY.md](SECURITY.md), not public issues.
