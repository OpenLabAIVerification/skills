"""Tests for scripts/validate.py. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate", ROOT / "scripts" / "validate.py")
assert _spec and _spec.loader
validate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate)

GOOD = "---\nname: {name}\ndescription: Does a thing. Use when a thing is needed.\n---\n\n# Body\n\nInstructions.\n"


class RepoTest(unittest.TestCase):
    def test_this_repository_is_valid(self) -> None:
        errors, count = validate.validate_repo(ROOT)
        self.assertEqual(errors, [])
        self.assertGreater(count, 0)

    def test_agent_skill_symlinks_resolve_to_skills(self) -> None:
        skills_dir = (ROOT / "skills").resolve()
        for rel in (".agents/skills", ".claude/skills"):
            with self.subTest(symlink=rel):
                p = ROOT / rel
                self.assertTrue(p.is_symlink(), f"{rel} should be a symlink")
                self.assertEqual(p.resolve(), skills_dir)

    def test_cli_help_exits_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate.py"), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("--check-urls", proc.stdout)


class SkillTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def skill(self, folder: str, text: str) -> list[str]:
        d = self.tmp / folder
        d.mkdir(exist_ok=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")
        return validate.validate_skill(d)

    def test_good_skill_passes(self) -> None:
        self.assertEqual(self.skill("good-skill", GOOD.format(name="good-skill")), [])

    def test_name_must_match_folder(self) -> None:
        self.assertTrue(any("folder name" in e for e in self.skill("folder", GOOD.format(name="other"))))

    def test_bad_names(self) -> None:
        for name in ("Upper", "-lead", "trail-", "dou--ble", "under_score", "x" * 65):
            with self.subTest(name=name):
                self.assertNotEqual(self.skill(name, GOOD.format(name=name)), [])

    def test_unknown_field_fails(self) -> None:
        text = GOOD.format(name="extra").replace("---\n\n", "argument-hint: x\n---\n\n")
        self.assertTrue(any("unexpected" in e for e in self.skill("extra", text)))

    def test_description_needs_use_when(self) -> None:
        text = "---\nname: when\ndescription: Does a thing.\n---\n\n# Body\n"
        self.assertTrue(any("Use when" in e for e in self.skill("when", text)))

    def test_description_length(self) -> None:
        text = f"---\nname: long\ndescription: Use when {'a' * 1100}\n---\n\n# Body\n"
        self.assertTrue(any("limit" in e for e in self.skill("long", text)))

    def test_unquoted_colon_is_rejected_and_quoted_is_fine(self) -> None:
        bad = "---\nname: colon\ndescription: The bar: a list. Use when needed.\n---\n\n# Body\n"
        self.assertTrue(any("quote" in e for e in self.skill("colon", bad)))
        good = '---\nname: quoted\ndescription: "The bar: \\"a\\" list. Use when needed."\n---\n\n# Body\n'
        self.assertEqual(self.skill("quoted", good), [])

    def test_trailing_characters_after_quoted_value_fail(self) -> None:
        bad = '---\nname: trail\ndescription: "Use when" trailing "text"\n---\n\n# Body\n'
        self.assertTrue(any("trailing" in e for e in self.skill("trail", bad)))

    def test_quoted_empty_string_is_not_treated_as_mapping(self) -> None:
        bad = '---\nname: empty\ndescription: ""\n---\n\n# Body\n'
        self.assertTrue(any("non-empty string" in e for e in self.skill("empty", bad)))

    def test_bom_and_tab_indentation_fail(self) -> None:
        bom = "\ufeff" + GOOD.format(name="bom")
        self.assertTrue(any("BOM" in e for e in self.skill("bom", bom)))
        tab = GOOD.format(name="tab").replace("---\n\n", 'metadata:\n\tversion: "1"\n---\n\n')
        self.assertTrue(any("tabs" in e for e in self.skill("tab", tab)))

    def test_metadata_map_and_optional_fields(self) -> None:
        text = GOOD.format(name="meta").replace(
            "---\n\n",
            'license: Apache-2.0\ncompatibility: Python 3.10+\nallowed-tools: read_file\nmetadata:\n  version: "1"\n---\n\n',
        )
        self.assertEqual(self.skill("meta", text), [])

    def test_nested_metadata_mapping_fails(self) -> None:
        text = GOOD.format(name="nested").replace(
            "---\n\n",
            "metadata:\n  nested:\n    a: b\n---\n\n",
        )
        self.assertTrue(any("nested" in e for e in self.skill("nested", text)))

    def test_non_mapping_metadata_and_empty_license_fail(self) -> None:
        bad_meta = GOOD.format(name="badmeta").replace("---\n\n", "metadata: not-a-map\n---\n\n")
        self.assertTrue(any("'metadata'" in e for e in self.skill("badmeta", bad_meta)))
        bad_lic = GOOD.format(name="badlic").replace("---\n\n", 'license: ""\n---\n\n')
        self.assertTrue(any("'license'" in e for e in self.skill("badlic", bad_lic)))

    def test_empty_body_fails(self) -> None:
        text = "---\nname: empty-body\ndescription: Does a thing. Use when needed.\n---\n\n   \n"
        self.assertTrue(any("instructions" in e for e in self.skill("empty-body", text)))

    def test_broken_link_and_anchor_fail_while_code_examples_are_ignored(self) -> None:
        text = (
            GOOD.format(name="links")
            + "[t](assets/missing.md) [ok](https://example.com) [good](#body) [bad](#nope)\n"
            + "Inline `[ignored](nowhere.md)`.\n"
            + "```markdown\n[also-ignored](missing.md)\n```\n"
        )
        errors = self.skill("links", text)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("assets/missing.md" in e for e in errors))
        self.assertTrue(any("#nope" in e for e in errors))

    def test_duplicate_key_fails(self) -> None:
        text = GOOD.format(name="dup").replace("---\n\n", "name: dup\n---\n\n")
        self.assertTrue(any("duplicate" in e for e in self.skill("dup", text)))

    def test_broken_link_in_reference_fails(self) -> None:
        text = GOOD.format(name="refs") + "See [a](references/a.md).\n"
        (self.tmp / "refs" / "references").mkdir(parents=True)
        (self.tmp / "refs" / "references" / "a.md").write_text("[ok](a.md) [up](../SKILL.md) [x](gone.md)\n")
        errors = self.skill("refs", text)
        self.assertEqual(len(errors), 1)
        self.assertIn("gone.md", errors[0])

    def test_references_depth_and_unreferenced_files_fail(self) -> None:
        (self.tmp / "depth" / "references" / "sub").mkdir(parents=True)
        (self.tmp / "depth" / "references" / "sub" / "deep.md").write_text("# Deep\n")
        errors = self.skill("depth", GOOD.format(name="depth"))
        self.assertTrue(any("one level deep" in e for e in errors))
        self.assertTrue(any("unreferenced file" in e for e in errors))

    def test_skill_script_checks_stdlib_and_tests(self) -> None:
        skill_dir = self.tmp / "with-script"
        (skill_dir / "scripts").mkdir(parents=True)
        (skill_dir / "scripts" / "tool.py").write_text("import json\nimport requests\n", encoding="utf-8")
        errors = self.skill("with-script", GOOD.format(name="with-script"))
        self.assertTrue(any("non-stdlib import 'requests'" in e for e in errors))
        self.assertTrue(any("missing test file test_tool.py" in e for e in errors))

        (skill_dir / "scripts" / "tool.py").write_text("import json\n", encoding="utf-8")
        (skill_dir / "tests").mkdir()
        (skill_dir / "tests" / "test_tool.py").write_text("import unittest\n", encoding="utf-8")
        self.assertEqual(validate.validate_skill(skill_dir), [])

    def test_too_many_lines(self) -> None:
        self.assertTrue(any("lines" in e for e in self.skill("big", GOOD.format(name="big") + "x\n" * 500)))

    def repo(self, readme: str, changelog: str, plugin_name: str = "p") -> list[str]:
        (self.tmp / "skills" / "lonely").mkdir(parents=True)
        (self.tmp / "skills" / "lonely" / "SKILL.md").write_text(GOOD.format(name="lonely"), encoding="utf-8")
        (self.tmp / "README.md").write_text(readme, encoding="utf-8")
        (self.tmp / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
        (self.tmp / ".claude-plugin").mkdir()
        market = {"name": "m", "owner": {"name": "o"}, "plugins": [{"name": "p", "source": "./"}]}
        (self.tmp / ".claude-plugin" / "marketplace.json").write_text(json.dumps(market), encoding="utf-8")
        plugin = {"name": plugin_name, "description": "Plugin description."}
        (self.tmp / ".claude-plugin" / "plugin.json").write_text(json.dumps(plugin), encoding="utf-8")
        return validate.validate_repo(self.tmp)[0]

    def test_readme_must_link_each_skill(self) -> None:
        errors = self.repo("# empty\n", "- `lonely`\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("skills/lonely/SKILL.md", errors[0])

    def test_changelog_must_name_each_skill(self) -> None:
        errors = self.repo("[l](skills/lonely/SKILL.md)\n", "# Changelog\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("`lonely`", errors[0])

    def test_root_docs_links_and_anchors_are_checked(self) -> None:
        errors = self.repo("[l](skills/lonely/SKILL.md) [x](CONTRIBUTING.md)\n", "- `lonely`\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("CONTRIBUTING.md", errors[0])

    def test_curated_urls_must_be_unique_and_specific(self) -> None:
        readme = (
            "[l](skills/lonely/SKILL.md)\n\n"
            "## Curated skills\n\n"
            "- [root](https://github.com/org/repo)\n"
            "- [dup](https://github.com/org/repo/tree/main/skills/a)\n"
            "- [dup2](https://github.com/org/repo/tree/main/skills/a)\n"
        )
        errors = self.repo(readme, "- `lonely`\n")
        self.assertTrue(any("skill's folder" in e for e in errors))
        self.assertTrue(any("duplicate curated skill URL" in e for e in errors))

    def test_plugin_name_mismatch_fails(self) -> None:
        errors = self.repo("[l](skills/lonely/SKILL.md)\n", "- `lonely`\n", plugin_name="other")
        self.assertTrue(any("does not match plugin.json" in e for e in errors))

    def test_broken_agent_symlink_fails(self) -> None:
        (self.tmp / ".claude").mkdir()
        (self.tmp / ".claude" / "skills").symlink_to("../wrong")
        errors = self.repo("[l](skills/lonely/SKILL.md)\n", "- `lonely`\n")
        self.assertTrue(any("must resolve to" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
