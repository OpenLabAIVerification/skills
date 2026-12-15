"""Tests for scripts/validate.py. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate", ROOT / "scripts" / "validate.py")
assert _spec and _spec.loader
validate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate)

GOOD = "---\nname: {name}\ndescription: Does a thing. Use when a thing is needed.\n---\n\n# Body\n"


class RepoTest(unittest.TestCase):
    def test_this_repository_is_valid(self) -> None:
        errors, count = validate.validate_repo(ROOT)
        self.assertEqual(errors, [])
        self.assertGreater(count, 0)


class SkillTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def skill(self, folder: str, text: str) -> list[str]:
        d = self.tmp / folder
        d.mkdir()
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
        text = "---\nname: when\ndescription: Does a thing.\n---\n"
        self.assertTrue(any("Use when" in e for e in self.skill("when", text)))

    def test_description_length(self) -> None:
        text = f"---\nname: long\ndescription: Use when {'a' * 1100}\n---\n"
        self.assertTrue(any("limit" in e for e in self.skill("long", text)))

    def test_unquoted_colon_is_rejected_and_quoted_is_fine(self) -> None:
        bad = "---\nname: colon\ndescription: The bar: a list. Use when needed.\n---\n"
        self.assertTrue(any("quote" in e for e in self.skill("colon", bad)))
        good = '---\nname: quoted\ndescription: "The bar: a list. Use when needed."\n---\n'
        self.assertEqual(self.skill("quoted", good), [])

    def test_metadata_map_is_parsed(self) -> None:
        text = GOOD.format(name="meta").replace("---\n\n", "metadata:\n  version: \"1\"\n---\n\n")
        self.assertEqual(self.skill("meta", text), [])

    def test_broken_link_fails(self) -> None:
        text = GOOD.format(name="links") + "[t](assets/missing.md) [ok](https://example.com) [a](#x)\n"
        errors = self.skill("links", text)
        self.assertEqual(len(errors), 1)
        self.assertIn("assets/missing.md", errors[0])

    def test_duplicate_key_fails(self) -> None:
        text = GOOD.format(name="dup").replace("---\n\n", "name: dup\n---\n\n")
        self.assertTrue(any("duplicate" in e for e in self.skill("dup", text)))

    def test_broken_link_in_reference_fails(self) -> None:
        errors = self.skill("refs", GOOD.format(name="refs"))
        self.assertEqual(errors, [])
        (self.tmp / "refs" / "references").mkdir()
        (self.tmp / "refs" / "references" / "a.md").write_text("[ok](a.md) [up](../SKILL.md) [x](gone.md)\n")
        errors = validate.validate_skill(self.tmp / "refs")
        self.assertEqual(len(errors), 1)
        self.assertIn("gone.md", errors[0])

    def test_too_many_lines(self) -> None:
        self.assertTrue(any("lines" in e for e in self.skill("big", GOOD.format(name="big") + "x\n" * 500)))

    def repo(self, readme: str, changelog: str) -> list[str]:
        (self.tmp / "skills" / "lonely").mkdir(parents=True)
        (self.tmp / "skills" / "lonely" / "SKILL.md").write_text(GOOD.format(name="lonely"), encoding="utf-8")
        (self.tmp / "README.md").write_text(readme, encoding="utf-8")
        (self.tmp / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
        (self.tmp / ".claude-plugin").mkdir()
        market = {"name": "m", "owner": {"name": "o"}, "plugins": [{"name": "p", "source": "./"}]}
        (self.tmp / ".claude-plugin" / "marketplace.json").write_text(json.dumps(market), encoding="utf-8")
        (self.tmp / ".claude-plugin" / "plugin.json").write_text('{"name": "p"}', encoding="utf-8")
        return validate.validate_repo(self.tmp)[0]

    def test_readme_must_link_each_skill(self) -> None:
        errors = self.repo("# empty\n", "- `lonely`\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("skills/lonely/SKILL.md", errors[0])

    def test_changelog_must_name_each_skill(self) -> None:
        errors = self.repo("[l](skills/lonely/SKILL.md)\n", "# Changelog\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("`lonely`", errors[0])

    def test_root_docs_links_are_checked(self) -> None:
        errors = self.repo("[l](skills/lonely/SKILL.md) [x](CONTRIBUTING.md)\n", "- `lonely`\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("CONTRIBUTING.md", errors[0])


if __name__ == "__main__":
    unittest.main()
