# Learning notes: rm-comments-cmakelists

A 2020 one-evening script to clean up CMake files. Its first version used the obvious idea (drop lines that contain `#`) and broke real files, which makes it a good small lesson in why source code needs a scanner, not a regex. After reading this you'll know CMake's comment grammar and how to write a tiny lexer as a state machine.

## Concept map

```mermaid
flowchart LR
  G[CMake grammar<br/>cmake-language 7] --> S[Scanner states]
  S --> Q[Quoted argument]
  S --> B[Bracket argument]
  S --> C[Line / bracket comment]
  S --> E[Escapes]
  S --> T[Segments that round-trip]
  T --> R[strip_comments<br/>line clean-up]
  R --> O[Oracle test: cmake -P<br/>before == after]
  R --> P[Properties: idempotent,<br/>round-trip, Hypothesis]
  R --> CLI[CLI: --check / --diff<br/>exit 0/1/2, pre-commit]
```

- **Scanner / state machine**: one pass, one decision per character. [`scan()`](../src/rm_cmake_comments/core.py#L50)
- **Quoted arguments**: `"..."`, where `\"` doesn't close. [core.py#L77](../src/rm_cmake_comments/core.py#L77)
- **Comments**: `#` to end of line, or `#[=*[ ... ]=*]`. [core.py#L87](../src/rm_cmake_comments/core.py#L87)
- **Bracket arguments**: `[=*[ ... ]=*]`, only at the start of an argument. [core.py#L41-L47](../src/rm_cmake_comments/core.py#L41-L47), [#L100](../src/rm_cmake_comments/core.py#L100)
- **Escapes**: `\#` is a literal hash. [core.py#L70](../src/rm_cmake_comments/core.py#L70)
- **Lossless segments**: joining every segment gives the input back, so stripping = dropping two kinds. [core.py#L124](../src/rm_cmake_comments/core.py#L124)
- **Differential testing**: run the real `cmake -P` on input and output and compare. [tests/test_cli.py](../tests/test_cli.py)
- **Property-based testing**: Hypothesis generates inputs; the tests state what must always hold. [tests/test_properties.py](../tests/test_properties.py)
- **A CLI that CI can trust**: `--check`, `--diff`, exit codes 0/1/2, a pre-commit hook. [cli.py#L31](../src/rm_cmake_comments/cli.py#L31), [.pre-commit-hooks.yaml](../.pre-commit-hooks.yaml)

## Flashcards

<details>
<summary><b>Q:</b> What did the 2020 version do, and name three ways it broke a file?</summary>

**A:** It wrote back every line with no `#` in it (see `git show master:lib/rm_comments.py`). So `project(p) # name` vanished entirely, `set(URL "http://x/#a")` vanished, and a two-line `#[[ ... ]]` left its second line behind. The screenshot in the README is a real run of both versions.
</details>

<details>
<summary><b>Q:</b> Spot the bug: <code>saved = filename.replace('.txt', 'Copy.txt'); os.rename(filename, saved); open(filename, 'w')</code></summary>

**A:** For `rules.cmake`, there's no `.txt`, so `saved == filename`. The rename is a no-op, `open(..., 'w')` truncates the file, then the loop reads the now-empty "backup". The file is wiped. v2 builds the backup name by appending (`path.name + suffix`) and never writes a file it failed to parse. Test: `test_in_place_with_backup`.
</details>

<details>
<summary><b>Q:</b> Why can't a single regex like <code>#.*$</code> strip CMake comments?</summary>

**A:** Whether `#` starts a comment depends on what came before it on the line (inside `"..."`? inside `[[...]]`? escaped?). That context is state. Bracket comments also need the closing `]=]` to match the opening's number of `=`, and they span lines. A regex engine with lookarounds can fake some of it, but it becomes unreadable fast; a scanner just remembers where it is.
</details>

<details>
<summary><b>Q:</b> What are the states of the scanner in <code>scan()</code>?</summary>

**A:** Code (default), quoted argument, bracket argument, line comment, bracket comment. The code is written as "default state + jump to the end of a construct" (`text.find(close)`), which is the same machine with the inner loops unrolled. Each finished construct becomes a `Segment(kind, text, line)`.
</details>

<details>
<summary><b>Q:</b> Is <code>message(foo#bar)</code> one argument <code>foo#bar</code>?</summary>

**A:** No. In CMake an unquoted argument can't contain an unescaped `#`, so the comment starts mid-word and also eats the `)`. `cmake -P` then fails with "Function missing ending )". `test_hash_in_the_middle_of_an_unquoted_argument_starts_a_comment` pins it. Write `foo\#bar` if you want the hash.
</details>

<details>
<summary><b>Q:</b> When is <code>[[</code> the start of a bracket argument, and when is it plain text?</summary>

**A:** Only at the start of an argument: after whitespace, `(`, `)` or the start of the file. `x [[y#z]]` is a bracket argument; `a;[[b#c]]` and `"a"[[b]]` are not, so their `#` is a real comment. Checked with cmake 3.28; see `_TOKEN_BREAK` in `core.py`.
</details>

<details>
<summary><b>Q:</b> Why does the closing bracket carry the same number of <code>=</code> as the opening?</summary>

**A:** So any text can be embedded. `[==[ ]] and ]=] ]==]` contains both shorter closers safely. Same idea as Lua long strings and C++ raw strings `R"x( ... )x"`. The regex `\[(=*)\[` captures the level, and `find_close` searches for `]` + level + `]`.
</details>

<details>
<summary><b>Q:</b> Does a backslash at the end of a <code># comment \</code> continue the comment onto the next line?</summary>

**A:** No. CMake line comments always end at the newline (unlike C/C++ `//` comments with a trailing `\`, which do continue). Inside a quoted argument, `\` + newline is a continuation and stays in the string. Both are tests.
</details>

<details>
<summary><b>Q:</b> What does "the segments round-trip" buy you?</summary>

**A:** `"".join(s.text for s in scan(src)) == src`. The scanner never loses or invents a byte, so stripping is just "replace comment segments by nothing" and you can trust everything else is untouched. It's also an easy property test (`test_scan_round_trips`).
</details>

<details>
<summary><b>Q:</b> How does <code>strip_comments</code> know which lines held only a comment?</summary>

**A:** Each removed comment is replaced by a NUL marker. A line containing the marker is right-trimmed; if nothing is left, the line is dropped. Lines that were blank to begin with have no marker and are kept. A multi-line bracket comment collapses to one marker, so all its lines go.
</details>

<details>
<summary><b>Q:</b> What breaks if you open the file in text mode with default newlines?</summary>

**A:** Python would turn `\r\n` into `\n` on read and write `\n` back, silently converting a Windows file. The CLI opens with `newline=""`, and the scanner stops a line comment before `\r` so CRLF survives (`test_crlf_line_endings_are_preserved`).
</details>

<details>
<summary><b>Q:</b> What's a differential (oracle) test, and which one does this repo have?</summary>

**A:** Compare your output with a trusted implementation. `test_cmake_sees_the_same_program_after_stripping` runs `cmake -P` on the tricky fixture before and after stripping and asserts the printed output is identical. CMake is the spec, so this catches grammar mistakes the hand-written tests miss.
</details>

<details>
<summary><b>Q:</b> Complexity of <code>scan()</code>?</summary>

**A:** O(n) amortized: each character is visited once by the main loop or skipped by a `find` that never goes back. One caveat: an unterminated bracket makes `find` scan to the end, still O(n), then raises.
</details>

<details>
<summary><b>Q:</b> What is a property-based test, and which properties does this repo check?</summary>

**A:** Instead of hand-picking inputs, you state a rule and let a library (Hypothesis) generate hundreds of inputs and shrink any failure to a minimal one. Here: the scanner round-trips *any* text or raises `CMakeSyntaxError`; stripping is idempotent (`f(f(x)) == f(x)`); no comment survives; quoted and bracket arguments come out unchanged and in order; and `cmake -P` prints the same thing before and after on generated programs. See `tests/test_properties.py`.
</details>

<details>
<summary><b>Q:</b> Why is idempotence the right property for a formatter-like tool?</summary>

**A:** Running it twice must change nothing the second time. If it doesn't hold, a pre-commit hook would keep "fixing" the same file forever, and `--check` right after `-i` would still fail. It's cheap to test and catches subtle bugs like leaving a stray space that the next pass trims.
</details>

<details>
<summary><b>Q:</b> Why exit codes 0 / 1 / 2, and not just 0 / 1?</summary>

**A:** CI has to tell "the files need cleaning" (1, a lint failure you fix) apart from "the tool couldn't run" (2: missing file, CMake that doesn't parse, bad flags). `ruff check` uses the same contract (0 clean, 1 violations, 2 abnormal exit), and `argparse` already exits 2 on bad usage. See `class Exit` in `cli.py`.
</details>

<details>
<summary><b>Q:</b> What did <code>mypy --strict</code> catch in this refactor?</summary>

**A:** `Path.read_text(newline="")`: the `newline` argument only exists from Python 3.13, and the project supports 3.12. Tests on 3.13 would have passed; users on 3.12 would have crashed. The fix opens the file with `path.open(newline="")`. Strict mode also forces every function, including tests, to be annotated.
</details>

<details>
<summary><b>Q:</b> How does a repo publish a pre-commit hook, and why two hooks here?</summary>

**A:** A `.pre-commit-hooks.yaml` at the repo root lists hooks: `id`, `entry` (the command), `language` (here `python`: pre-commit installs the package in its own venv) and a `files` regex. `rm-cmake-comments` fixes files (`-i`), `rm-cmake-comments-check` only fails. CI runs the published hook against a scratch repo to prove it works.
</details>

<details>
<summary><b>Q (LeetCode 722, "Remove Comments"):</b> how would you adapt this scanner to C++ <code>//</code> and <code>/* */</code>?</summary>

**A:** Same shape, other states: code, `//` comment (until newline), `/* */` block (until `*/`, not nested), plus string and char literals so `"//"` survives (722 ignores literals; real code can't). The trap in 722 is a block comment that joins two lines: `a/*x\n*/b` becomes `ab`, which is why you build the current line across iterations.
</details>

<details>
<summary><b>Q (LeetCode 20, "Valid Parentheses"):</b> CMake bracket levels only need a counter. When do you need a stack?</summary>

**A:** Bracket arguments don't nest; there is one open construct at a time, so remembering its level is enough. If several kinds of brackets can nest (`([{}])`), you need a stack of the open ones and must check each closer matches the top.
</details>

## Try it yourself

1. Split the comment count `--check` prints into line comments and bracket comments.
   <details><summary>Hint</summary><code>process()</code> in <code>cli.py</code> already counts <code>s.kind in COMMENTS</code>; count each <code>Kind</code> instead.</details>
2. Add a `--keep-license-header` flag that keeps the first comment block of the file.
   <details><summary>Hint</summary>Walk segments from the start; keep comments until you meet a CODE segment that isn't only whitespace.</details>
3. Make `--check` print GitHub Actions annotations (`::error file=...,line=...::...`) so comments show up inline on a pull request.
   <details><summary>Hint</summary>Each <code>Segment</code> has a <code>line</code>. Add <code>--format github</code> next to <code>--color</code>, and write a test that parses the output.</details>
4. Support `.cmake.in` templates where `@VAR@` appears, and a `#cmakedefine` line that must NOT be removed.
   <details><summary>Hint</summary>That's a <code>configure_file</code> input, not CMake code: add a mode that treats lines starting with <code>#cmakedefine</code> as CODE.</details>
5. Port the scanner to strip C++ comments (LeetCode 722), including string and char literals.
   <details><summary>Hint</summary>Watch out for <code>'"'</code> (a char literal holding a quote) and raw strings <code>R"x(...)x"</code>, which work like CMake's bracket levels.</details>

## Go deeper

- CMake documentation, `cmake-language(7)`: sections "Comments", "Bracket Argument", "Quoted Argument", "Escape Sequences". https://cmake.org/cmake/help/latest/manual/cmake-language.7.html
- Robert Nystrom, *Crafting Interpreters*, chapter 4 "Scanning". https://craftinginterpreters.com/scanning.html
- Aho, Lam, Sethi, Ullman, *Compilers: Principles, Techniques, and Tools* (the Dragon Book), chapter 3 "Lexical Analysis".
- Python's own scanner, the `tokenize` module: https://docs.python.org/3/library/tokenize.html
- Hypothesis documentation: https://hypothesis.readthedocs.io/
- pre-commit, "Creating new hooks": https://pre-commit.com/#creating-new-hooks
- LeetCode 722, Remove Comments: https://leetcode.com/problems/remove-comments/
