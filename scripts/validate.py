#!/usr/bin/env python3
"""Check every skill in skills/ against the Agent Skills spec and this repository's bar.

Spec rules (https://agentskills.io/specification, as enforced by the reference
validator skills-ref): allowed frontmatter fields only; name 1 to 64 characters,
lowercase letters, digits and single hyphens, equal to the folder name;
description 1 to 1024 characters; compatibility at most 500 characters;
metadata is a flat string-to-string map; license and allowed-tools are strings.

Repository rules (README, "The bar"): the description contains "Use when";
SKILL.md is under 500 lines and has a non-empty body; frontmatter has no
duplicate keys; references/ is one level deep and every file in references/ or
assets/ is referenced from SKILL.md; relative links and Markdown anchors resolve
in every Markdown file of a skill and in the root documents; scripts use the
Python standard library only and have matching tests; README links every skill
and CHANGELOG names it; curated GitHub links point to skill folders with no
duplicates; the Claude Code plugin manifests agree and point at real paths;
agent skill symlinks resolve to skills/.

Standard library only. Offline unless --check-urls is passed. Exit status 1
when anything fails.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500
MAX_LINES = 500
FENCED_BLOCK = re.compile(r"(?m)^([ \t]*)(`{3,}|~{3,})[^\n]*\n.*?\n\1\2[ \t]*(?=\n|$)", re.DOTALL)
INLINE_CODE = re.compile(r"(`+)([^`]|(?<!`)\1(?!`))*\1")
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)")
HEADING = re.compile(r"(?m)^#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$")
UNSAFE_PLAIN = re.compile(r"(: | #)")
URL_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
GITHUB_URL = re.compile(r"^https://github\.com/([^/]+)/([^/]+)(?:/(.*))?$")
GITHUB_TREE = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/tree/([^/]+)/(.+)$")
ROOT_DOCS = ("README.md", "CONTRIBUTING.md", "AGENTS.md", "CHANGELOG.md", "SECURITY.md")
SKILL_SYMLINKS = (Path(".agents/skills"), Path(".claude/skills"))


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse the simple YAML subset skills use and return (frontmatter, body). Raises ValueError."""
    if text.startswith("\ufeff"):
        raise ValueError("remove UTF-8 BOM before '---' frontmatter")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with '---' frontmatter")
    try:
        end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration:
        raise ValueError("frontmatter has no closing '---'") from None
    data: dict[str, object] = {}
    current: str | None = None
    current_indent: int | None = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        if "\t" in line[:indent]:
            raise ValueError(f"tabs are not allowed for YAML indentation: {line!r}")
        indented = indent > 0
        key, sep, raw = line.strip().partition(":")
        if not sep:
            raise ValueError(f"cannot parse frontmatter line: {line!r}")
        key = key.strip()
        if not key:
            raise ValueError(f"empty frontmatter key: {line!r}")
        scalar, quoted = _scalar(raw.strip(), line)
        if indented:
            parent = data.get(current) if current else None
            if not isinstance(parent, dict):
                raise ValueError(f"indented line outside a mapping: {line!r}")
            if current_indent is None:
                current_indent = indent
            elif indent != current_indent:
                raise ValueError(f"nested mappings are not supported: {line!r}")
            if scalar == "" and not quoted:
                raise ValueError(f"nested mappings are not supported: {line!r}")
            target = parent
            value: object = scalar
        else:
            current, current_indent, target = key, None, data
            value = {} if (scalar == "" and not quoted) else scalar
        if key in target:  # YAML loaders disagree on duplicates; some keep the first, some the last
            raise ValueError(f"duplicate key {key!r}")
        target[key] = value
    body = "\n".join(lines[end + 1 :])
    return data, body


def parse_frontmatter(text: str) -> dict[str, object]:
    """Parse the simple YAML subset skills use: single-line scalars and one-level maps. Raises ValueError."""
    meta, _ = split_frontmatter(text)
    return meta


def _scalar(raw: str, line: str) -> tuple[str, bool]:
    if not raw:  # an unquoted empty value opens a mapping
        return "", False
    if raw[0] == '"':
        out: list[str] = []
        i = 1
        while i < len(raw):
            ch = raw[i]
            if ch == "\\":
                if i + 1 >= len(raw):
                    raise ValueError(f"unterminated quoted value: {line!r}")
                nxt = raw[i + 1]
                escapes = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r"}
                out.append(escapes.get(nxt, "\\" + nxt))
                i += 2
                continue
            if ch == '"':
                if i != len(raw) - 1:
                    raise ValueError(f"trailing characters after quoted value: {line!r}")
                return "".join(out), True
            out.append(ch)
            i += 1
        raise ValueError(f"unterminated quoted value: {line!r}")
    if raw[0] == "'":
        out = []
        i = 1
        while i < len(raw):
            if raw[i] == "'":
                if i + 1 < len(raw) and raw[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                if i != len(raw) - 1:
                    raise ValueError(f"trailing characters after quoted value: {line!r}")
                return "".join(out), True
            out.append(raw[i])
            i += 1
        raise ValueError(f"unterminated quoted value: {line!r}")
    if raw[:1] in "|>":
        raise ValueError(f"block scalars are not supported, use one line: {line!r}")
    if raw[:1] in "[{&*!%@`" or UNSAFE_PLAIN.search(raw):
        raise ValueError(f"quote this value, it is not valid as plain YAML: {line!r}")
    return raw, False


def _strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans so examples are not parsed as links."""
    return INLINE_CODE.sub("", FENCED_BLOCK.sub("", text))


def heading_anchors(text: str) -> set[str]:
    """GitHub-style heading anchors present in Markdown text (ignoring fenced code blocks)."""
    cleaned = FENCED_BLOCK.sub("", text)
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for match in HEADING.finditer(cleaned):
        raw = match.group(1)
        raw = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", raw)  # [label](url) -> label
        raw = re.sub(r"`([^`]*)`", r"\1", raw)  # `code` -> code
        raw = re.sub(r"<[^>]+>", "", raw)  # strip inline HTML tags
        slug = "".join(
            ch for ch in raw.lower() if ch.isalnum() or ch in (" ", "-", "_")
        ).replace(" ", "-")
        if not slug:
            continue
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        anchors.add(slug if seen == 0 else f"{slug}-{seen}")
    return anchors


def broken_links(md: Path, root: Path | None = None) -> list[str]:
    """Errors for relative Markdown links or heading anchors in md that do not resolve."""
    errors: list[str] = []
    text = _strip_code(md.read_text(encoding="utf-8"))
    anchor_cache: dict[Path, set[str]] = {}
    resolved_root = root.resolve() if root is not None else None
    for match in LINK.finditer(text):
        target = match.group(1)
        if URL_SCHEME.match(target) or target.startswith("<"):
            continue
        path_part, _, anchor = target.partition("#")
        dest = md if not path_part else (md.parent / path_part)
        if not dest.exists():
            errors.append(f"{md}: broken relative link: {target}")
            continue
        if resolved_root is not None:
            try:
                dest.resolve().relative_to(resolved_root)
            except ValueError:
                errors.append(f"{md}: relative link escapes repository root: {target}")
                continue
        if anchor and dest.is_file() and dest.suffix.lower() == ".md":
            key = dest.resolve()
            if key not in anchor_cache:
                anchor_cache[key] = heading_anchors(dest.read_text(encoding="utf-8"))
            if anchor.lower() not in anchor_cache[key]:
                errors.append(f"{md}: broken anchor link: {target}")
    return errors


def validate_python_script(script: Path, root: Path) -> list[str]:
    """Check Python syntax, standard-library-only imports, and test presence for a script."""
    errors: list[str] = []
    source = script.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=str(script))
    except SyntaxError as exc:
        return [f"{script}: syntax error on line {exc.lineno}: {exc.msg}"]

    stdlib = sys.stdlib_module_names
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])

    for mod in sorted(imported):
        local_file = script.parent / f"{mod}.py"
        local_pkg = script.parent / mod / "__init__.py"
        if mod not in stdlib and not local_file.is_file() and not local_pkg.is_file():
            errors.append(
                f"{script}: non-stdlib import {mod!r}; scripts must use the Python standard library only"
            )

    if not script.name.startswith("_"):
        test_name = f"test_{script.stem}.py"
        candidates = [
            root / "tests" / test_name,
            script.parent.parent / "tests" / test_name,
        ]
        if not any(c.is_file() for c in candidates):
            errors.append(f"{script}: missing test file {test_name} in tests/")
    return errors


def validate_skill(skill_dir: Path, root: Path | None = None) -> list[str]:
    """Errors for one skill folder."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir}: missing SKILL.md"]
    text = skill_md.read_text(encoding="utf-8")
    try:
        meta, body = split_frontmatter(text)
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
    if compat is not None and (not isinstance(compat, str) or not compat.strip() or len(compat) > MAX_COMPATIBILITY):
        err(f"compatibility must be a non-empty string of at most {MAX_COMPATIBILITY} characters")

    for field in ("license", "allowed-tools"):
        val = meta.get(field)
        if val is not None and (not isinstance(val, str) or not val.strip()):
            err(f"'{field}' must be a non-empty string")

    metadata = meta.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict) or not all(
            isinstance(k, str) and k.strip() and isinstance(v, str) for k, v in metadata.items()
        ):
            err("'metadata' must be a flat mapping of strings to strings")

    if not body.strip():
        err("SKILL.md must have instructions after the frontmatter")

    n_lines = len(text.splitlines())
    if n_lines >= MAX_LINES:
        err(f"SKILL.md has {n_lines} lines; keep it under {MAX_LINES} and move detail to references/")

    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for entry in sorted(refs_dir.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                errors.append(f"{entry}: references/ must be one level deep (no subdirectories)")

    for subdir_name in ("references", "assets"):
        subdir = skill_dir / subdir_name
        if subdir.is_dir():
            for item in sorted(subdir.rglob("*")):
                if not item.is_file() or item.name.startswith("."):
                    continue
                rel = item.relative_to(skill_dir).as_posix()
                if rel not in body:
                    errors.append(f"{skill_md}: unreferenced file {rel} (link it from SKILL.md or remove it)")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for py in sorted(scripts_dir.glob("*.py")):
            errors += validate_python_script(py, root or skill_dir)

    for md in sorted(skill_dir.rglob("*.md")):
        errors += broken_links(md, root=root or skill_dir)
    return errors


def extract_curated_urls(readme_text: str) -> list[str]:
    """Return URLs listed under '## Curated skills' in README.md."""
    marker = "## Curated skills"
    if marker not in readme_text:
        return []
    section = readme_text.split(marker, 1)[1]
    next_h2 = re.search(r"(?m)^## ", section)
    if next_h2:
        section = section[: next_h2.start()]
    return [m.group(1) for m in LINK.finditer(_strip_code(section)) if m.group(1).startswith(("http://", "https://"))]


def validate_curated_urls_offline(readme: Path, readme_text: str) -> list[str]:
    """Offline checks for the curated skills list: no duplicates, GitHub links point to skill folders."""
    errors: list[str] = []
    seen: set[str] = set()
    for url in extract_curated_urls(readme_text):
        normalized = url.rstrip("/")
        if normalized in seen:
            errors.append(f"{readme}: duplicate curated skill URL: {url}")
        seen.add(normalized)
        gh = GITHUB_URL.match(normalized)
        if gh:
            rest = gh.group(3) or ""
            if not rest.startswith(("tree/", "blob/")):
                errors.append(
                    f"{readme}: curated link must point to the skill's folder, not the repository root: {url}"
                )
    return errors


def _probe_url(url: str, timeout: float = 10.0) -> int | str:
    headers = {"User-Agent": "olav-skills-validator/1.0"}
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return int(resp.status)
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405):
                continue
            return int(exc.code)
        except OSError as exc:
            return str(exc)
    return "unreachable"


def check_curated_urls_online(readme: Path, readme_text: str) -> tuple[list[str], int]:
    """Check that every curated URL is reachable and GitHub skill folders contain SKILL.md."""
    urls = extract_curated_urls(readme_text)
    targets: list[tuple[str, str]] = []
    for url in urls:
        targets.append((url, url))
        m = GITHUB_TREE.match(url.rstrip("/"))
        if m:
            owner, repo, ref, path = m.groups()
            raw_skill = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}/SKILL.md"
            targets.append((f"{url} (SKILL.md)", raw_skill))

    errors: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        future_map = {pool.submit(_probe_url, target): (label, target) for label, target in targets}
        for future in concurrent.futures.as_completed(future_map):
            label, target = future_map[future]
            status = future.result()
            if status != 200:
                errors.append(f"{readme}: curated URL check failed ({status}) for {label} [{target}]")
    errors.sort()
    return errors, len(urls)


def validate_repo(root: Path) -> tuple[list[str], int]:
    """(errors, number of skills) for the repository at root."""
    skills_root = root / "skills"
    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith(".")) if skills_root.is_dir() else []
    errors = [e for d in skill_dirs for e in validate_skill(d, root=root)]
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
    if readme.is_file():
        errors += validate_curated_urls_offline(readme, readme_text)
    for doc in ROOT_DOCS:
        if (root / doc).is_file():
            errors += broken_links(root / doc, root=root)

    root_scripts = root / "scripts"
    if root_scripts.is_dir():
        for py in sorted(root_scripts.glob("*.py")):
            errors += validate_python_script(py, root)

    for rel_link in SKILL_SYMLINKS:
        link_path = root / rel_link
        if link_path.is_symlink() or link_path.exists():
            if not link_path.exists() or link_path.resolve() != skills_root.resolve():
                errors.append(f"{link_path}: must resolve to {skills_root}")

    plugin_data: dict[str, object] | None = None
    market_data: dict[str, object] | None = None
    for manifest in ("marketplace.json", "plugin.json"):
        path = root / ".claude-plugin" / manifest
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path}: manifest must be a JSON object")
            continue
        if not data.get("name"):
            errors.append(f"{path}: missing 'name'")
        if manifest == "plugin.json":
            plugin_data = data
            if not data.get("description"):
                errors.append(f"{path}: missing 'description'")
        elif manifest == "marketplace.json":
            market_data = data
            owner = data.get("owner")
            if not isinstance(owner, dict) or not owner.get("name"):
                errors.append(f"{path}: missing 'owner.name'")
            plugins = data.get("plugins")
            if not isinstance(plugins, list) or not plugins:
                errors.append(f"{path}: 'plugins' must be a non-empty list")
                continue
            for plugin in plugins:
                if not isinstance(plugin, dict):
                    errors.append(f"{path}: every plugin entry must be an object")
                    continue
                source = plugin.get("source")
                if not plugin.get("name") or not source:
                    errors.append(f"{path}: every plugin needs 'name' and 'source'")
                elif isinstance(source, str) and not (root / source).exists():
                    errors.append(f"{path}: plugin source {source} does not exist")

    if plugin_data and market_data and isinstance(market_data.get("plugins"), list):
        plugin_name = plugin_data.get("name")
        for plugin in market_data["plugins"]:
            if not isinstance(plugin, dict):
                continue
            source = plugin.get("source")
            if isinstance(source, str) and (root / source).exists() and (root / source).resolve() == root.resolve():
                if plugin_name and plugin.get("name") != plugin_name:
                    errors.append(
                        f"{root / '.claude-plugin/marketplace.json'}: plugin name {plugin.get('name')!r} "
                        f"does not match plugin.json name {plugin_name!r}"
                    )

    return errors, len(skill_dirs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "root",
        nargs="?",
        default=Path(__file__).resolve().parent.parent,
        type=Path,
        help="repository root (default: this repository)",
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="also verify over the network that curated skill URLs in README.md resolve and have SKILL.md",
    )
    args = parser.parse_args(argv)
    errors, count = validate_repo(args.root)
    url_count = 0
    if args.check_urls:
        readme = args.root / "README.md"
        if readme.is_file():
            url_errors, url_count = check_curated_urls_online(readme, readme.read_text(encoding="utf-8"))
            errors.extend(url_errors)
    for e in errors:
        print(e, file=sys.stderr)
    if errors:
        print(f"{len(errors)} problem(s) in {count} skill(s)", file=sys.stderr)
        return 1
    suffix = f", {url_count} curated URLs reachable" if args.check_urls else ""
    print(f"{count} skills valid{suffix}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
