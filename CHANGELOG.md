# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [2.1.0] - 2026-12-20

### Added

- `--check` (exit 1 if any file has comments) and `--diff` (coloured unified diff) for CI.
- Directories are searched for `CMakeLists.txt` and `*.cmake` (skips `build/`, `.git/`, `_deps/`).
- `.pre-commit-hooks.yaml` with `rm-cmake-comments` and `rm-cmake-comments-check` hooks.
- Hypothesis property tests: the scanner round-trips any text, stripping is idempotent, and
  `cmake -P` prints the same output before and after on generated programs.
- `mypy --strict`, `py.typed`, uv lockfile, Dependabot, contributing and security docs.

### Changed

- Requires Python 3.12+. Managed with uv (`uv_build` backend).
- Errors (unreadable file, CMake that doesn't parse) now exit 2, like other linters.

## [2.0.0] - 2026-12-20

### Changed

- Rewritten as a scanner that follows `cmake-language(7)`. Prints to stdout by default;
  `-i` rewrites, `--backup` keeps a copy.

### Fixed

- Files not named `*.txt` were emptied.
- Lines with a trailing comment or a `#` inside a string were deleted whole.
- Multi-line bracket comments left their last line behind.

## [1.0.0] - 2020-05-14

- First version: drops every line that contains `#`.
