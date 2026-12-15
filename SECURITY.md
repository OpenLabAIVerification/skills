# Security policy

Agent skills guide tools that read files, run shell commands and call external services. Treat every skill as code.

## Reporting a problem

Do not open a public issue for a secret leak, credential exposure, unsafe script or prompt-injection bug. Report it privately through [GitHub Security Advisories](https://github.com/ai-verification-observatory/skills/security/advisories/new) for this repository.

## Trust boundaries

- **OLAV skills (`skills/`):** reviewed in pull requests, checked by `scripts/validate.py`, and limited to standard-library Python scripts with tests. Validation checks format, links, imports and repository rules; it does not audit arbitrary instructions for safety.
- **Outward actions:** OLAV skills prepare commits, pull requests, posts and shares, and stop before running them. A person decides what leaves.
- **Curated skills (`README.md`):** external repositories maintained by their own authors under their own licenses. Link checks confirm a folder and `SKILL.md` are reachable; they do not audit upstream changes. Read a curated skill at its pinned commit before installing it.
