# Changelog

One line per change a user would notice. Every commit on `main` is a release.

## 2026-12-15

- `autoresearch-candidate` is new: turn an idea into an autoresearch challenge proposal and check it against the five tests for a good candidate.
- `gdoc-sidemark` is new: work on a Google Doc in VS Code with its comments, and send replies, comments and suggested edits back.
- `open-problem` adds a formalization gate reference (`references/formalization-guide.md`), a structured review mode, handling for already-resolved questions, and vacuity checks for formal statements.
- `gdoc-mirror` supports refreshing directly from an existing mirror path, handles workspace `/u/0/d/` URLs, avoids empty timestamp-only commits, and checks multi-tab exports and dirty working trees.
- `write-a-skill` aligns frontmatter quoting, script rules, plugin manifest updates and review mode with the validator.
- The validator adds `--check-urls` for curated links, Markdown heading anchor checks, `references/` depth and orphan checks, stdlib-only and test checks for scripts, optional frontmatter field typing, symlink checks, and plugin manifest consistency checks.
- Added `SECURITY.md`, issue templates, a weekly curated-link workflow, a Python 3.10/3.13 CI matrix, and fixed Claude Code plugin update instructions in `README.md`.
- `gdoc-mirror` checks who can read the repository before mirroring, so a restricted Doc and its commenters' names do not land in a public repository.
- `write-a-skill` tests a skill against a run without it first.
- The validator also checks links in `references/`, `assets/` and the root documents, duplicate frontmatter keys, and that `CHANGELOG.md` names every skill. CI runs on Python 3.10.
- First release: `open-problem`, `gdoc-mirror` and `write-a-skill`, a curated list of 16 outside skills, the validator and CI.
