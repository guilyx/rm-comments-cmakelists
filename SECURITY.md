# Security policy

## Supported versions

Only the latest version on the `master` branch is supported.

## Reporting a vulnerability

Please report privately, not in a public issue:

- GitHub: [report a vulnerability](https://github.com/guilyx/rm-comments-cmakelists/security/advisories/new) from the Security tab, or
- email erwin.lejeune15@gmail.com with "security" in the subject.

You should get a reply within 7 days. Once a fix is out, you'll be credited unless you'd rather not be.

## Scope

A local command-line tool with no network access. It reads the files you name and, with
`--in-place`, rewrites them. Relevant reports: input that makes it write something other than the
original minus its comments, or write outside the files it was given.
