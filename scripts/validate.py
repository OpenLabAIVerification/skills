#!/usr/bin/env python3
"""Check every skill in skills/ against the Agent Skills spec and this repository's bar.

Spec rules (https://agentskills.io/specification, as enforced by the reference
validator skills-ref): allowed frontmatter fields only; name 1 to 64 characters,
lowercase letters, digits and single hyphens, equal to the folder name;
description 1 to 1024 characters; compatibility at most 500 characters.

Repository rules (README, "The bar"): the description contains "Use when";
SKILL.md is under 500 lines; frontmatter has no duplicate keys; relative links
resolve in every Markdown file of a skill and in the root documents; README
links every skill and CHANGELOG names it; the Claude Code plugin manifests
parse and point at real paths.

Standard library only. Exit status 1 when anything fails.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500
MAX_LINES = 500
LINK = re.compile(r"\]\(([^)\s]+)\)")
UNSAFE_PLAIN = re.compile(r"(: | #)")
ROOT_DOCS = ("README.md", "CONTRIBUTING.md", "AGENTS.md", "CHANGELOG.md")


def parse_frontmatter(text: str) -> dict[str, object]:
    """Parse the simple YAML subset skills use: single-line scalars and one-level maps. Raises ValueError."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with '---' frontmatter")
    try:
        end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration:
        raise ValueError("frontmatter has no closing '---'") from None
    data: dict[str, object] = {}
    current: str | None = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indented = line[0] in " \t"
        key, sep, raw = line.strip().partition(":")
        if not sep:
            raise ValueError(f"cannot parse frontmatter line: {line!r}")
        value = _scalar(raw.strip(), line)
        key = key.strip()
        if indented:
            parent = data.get(current) if current else None
            if not isinstance(parent, dict):
                raise ValueError(f"indented line outside a mapping: {line!r}")
            target = parent
        else:
            current, target = key, data
            value = {} if value == "" else value
        if key in target:  # YAML loaders disagree on duplicates; some keep the first, some the last
            raise ValueError(f"duplicate key {key!r}")
        target[key] = value
    return data


def _scalar(raw: str, line: str) -> str:
    if not raw:  # a key with no value opens a mapping; '' would match every 'in' test below
        return ""
    if raw[:1] in "\"'":
        if len(raw) < 2 or raw[-1] != raw[0]:
            raise ValueError(f"unterminated quoted value: {line!r}")
        return raw[1:-1].replace('\\"', '"') if raw[0] == '"' else raw[1:-1].replace("''", "'")
    if raw[:1] in "|>":
        raise ValueError(f"block scalars are not supported, use one line: {line!r}")
    if raw[:1] in "[{&*!%@`" or UNSAFE_PLAIN.search(raw):
        raise ValueError(f"quote this value, it is not valid as plain YAML: {line!r}")
    return raw


def validate_skill(skill_dir: Path) -> list[str]:
    """Errors for one skill folder."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir}: missing SKILL.md"]
    text = skill_md.read_text(encoding="utf-8")
    try:
        meta = parse_frontmatter(text)
    except ValueError as exc:
        return [f"{skill_md}: {exc}"]
    errors: list[str] = []

    def err(msg: str) -> None:
        errors.append(f"{skill_md}: {msg}")

    extra = set(meta) - ALLOWED_FIELDS
    if extra:
        err(f"unexpected frontmatter fields {sorted(extra)}; allowed: {sorted(ALLOWED_FIELDS)}")

    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        err("'name' must be a non-empty string")
    else:
        name = unicodedata.normalize("NFKC", name.strip())
        if len(name) > MAX_NAME:
            err(f"name is {len(name)} characters, the limit is {MAX_NAME}")
        if name != name.lower():
            err("name must be lowercase")
        if name.startswith("-") or name.endswith("-") or "--" in name:
            err("name must not start or end with a hyphen or contain '--'")
        if not all(c.isalnum() or c == "-" for c in name):
            err("name may contain only letters, digits and hyphens")
        if name != unicodedata.normalize("NFKC", skill_dir.name):
            err(f"name '{name}' must equal the folder name '{skill_dir.name}'")

    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        err("'description' must be a non-empty string")
    else:
        if len(desc) > MAX_DESCRIPTION:
            err(f"description is {len(desc)} characters, the limit is {MAX_DESCRIPTION}")
        if "Use when" not in desc:
            err("description must say when to use the skill ('Use when ...')")

    compat = meta.get("compatibility")
    if compat is not None and (not isinstance(compat, str) or len(compat) > MAX_COMPATIBILITY):
        err(f"compatibility must be a string of at most {MAX_COMPATIBILITY} characters")

    n_lines = len(text.splitlines())
    if n_lines >= MAX_LINES:
        err(f"SKILL.md has {n_lines} lines; keep it under {MAX_LINES} and move detail to references/")

    for md in sorted(skill_dir.rglob("*.md")):
        errors += broken_links(md)
    return errors


def broken_links(md: Path) -> list[str]:
    """Errors for relative Markdown links in md that point at nothing."""
    errors = []
    for target in LINK.findall(md.read_text(encoding="utf-8")):
        if re.match(r"[a-z]+:", target) or target[:1] in "#<":  # URLs, anchors, template placeholders
            continue
        if not (md.parent / target.split("#")[0]).exists():
            errors.append(f"{md}: broken relative link: {target}")
    return errors


def validate_repo(root: Path) -> tuple[list[str], int]:
    """(errors, number of skills) for the repository at root."""
    skills_root = root / "skills"
    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir()) if skills_root.is_dir() else []
    errors = [e for d in skill_dirs for e in validate_skill(d)]
    if not skill_dirs:
        errors.append(f"{skills_root}: no skills found")

    readme = root / "README.md"
    readme_text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    changelog = root / "CHANGELOG.md"
    changelog_text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    for d in skill_dirs:
        if f"](skills/{d.name}/SKILL.md)" not in readme_text:
            errors.append(f"{readme}: no link to skills/{d.name}/SKILL.md in the catalog")
        if f"`{d.name}`" not in changelog_text:
            errors.append(f"{changelog}: no line names `{d.name}`")
    for doc in ROOT_DOCS:
        if (root / doc).is_file():
            errors += broken_links(root / doc)

    for manifest in ("marketplace.json", "plugin.json"):
        path = root / ".claude-plugin" / manifest
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        if not data.get("name"):
            errors.append(f"{path}: missing 'name'")
        if manifest == "marketplace.json":
            if not (data.get("owner") or {}).get("name"):
                errors.append(f"{path}: missing 'owner.name'")
            for plugin in data.get("plugins") or [{}]:
                source = plugin.get("source")
                if not plugin.get("name") or not source:
                    errors.append(f"{path}: every plugin needs 'name' and 'source'")
                elif isinstance(source, str) and not (root / source).exists():
                    errors.append(f"{path}: plugin source {source} does not exist")
    return errors, len(skill_dirs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=Path(__file__).resolve().parent.parent, type=Path,
                        help="repository root (default: this repository)")
    args = parser.parse_args(argv)
    errors, count = validate_repo(args.root)
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        print(f"{len(errors)} problem(s) in {count} skill(s)", file=sys.stderr)
        return 1
    print(f"{count} skills valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
