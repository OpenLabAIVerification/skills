# Changelog

One line per change a user would notice. Every commit on `main` is a release.

## 2026-12-15

- `gdoc-mirror` checks who can read the repository before mirroring, so a restricted Doc and its commenters' names do not land in a public repository.
- `write-a-skill` tests a skill against a run without it first.
- The validator also checks links in `references/`, `assets/` and the root documents, duplicate frontmatter keys, and that `CHANGELOG.md` names every skill. CI runs on Python 3.10.
- First release: `open-problem`, `gdoc-mirror` and `write-a-skill`, a curated list of 16 outside skills, the validator and CI.
