"""Tests for skills/gdoc-sidemark/scripts/gdoc_to_sidemark.py."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "gdoc-sidemark" / "scripts" / "gdoc_to_sidemark.py"
_spec = importlib.util.spec_from_file_location("gdoc_to_sidemark", SCRIPT)
assert _spec and _spec.loader
sidemark = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sidemark)

DOC = "test-doc-id"


def post(key: str, author: str, content: str) -> dict[str, str]:
    return {"postId": key, "authorName": author, "content": content, "modifiedTime": "2026-01-01T00:00:00Z"}


def doc() -> dict:
    return {
        "title": "Plan: a test",
        "viewUrl": f"https://docs.google.com/document/d/{DOC}/edit",
        "fileContent": "# Plan\nCosts \\& \U0001F600 <comment_start id=t1>are low<comment_end id=t1>.\n"
        "  - **<comment_start id=t2>Trust:**<comment_end id=t2> none needed.\n",
        "commentThreads": [
            {"commentId": "t1", "status": "OPEN", "headPost": post("t1", "Ben", "How low?\n\nSay: a number.")},
            {"commentId": "t2", "status": "OPEN", "headPost": post("t2", "Eva", "Rename?")},
        ],
    }


class SyncTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.out = self.dir / "plan.md"
        self.sidecar = self.dir / "plan.md.review.yaml"
        self.doc = doc()
        self.run_script()

    def run_script(self, *options: str) -> str:
        source = self.dir / "doc.json"
        source.write_text(json.dumps(self.doc), encoding="utf-8")
        output = io.StringIO()
        output.reconfigure = lambda **_: None  # type: ignore[attr-defined]
        argv = [str(SCRIPT), DOC, str(self.out), "--json", str(source), *options]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(output):
            sidemark.main()
        return output.getvalue()

    def outgoing(self) -> dict:
        text = self.run_script("--outgoing", "--me", "Ann")
        return json.loads(text[text.index("{") :])

    def add_local(self, text: str) -> None:
        with self.sidecar.open("a", encoding="utf-8") as handle:
            handle.write(text)

    def test_pull_places_comments_on_the_right_text(self) -> None:
        lines = self.out.read_text(encoding="utf-8").split("\n")
        comments = sidemark.read_comments(self.sidecar)
        self.assertEqual(comments[0]["text"], "How low?\n\nSay: a number.")
        for comment, expected in zip(comments, ("are low", "Trust:")):
            line = lines[comment["line"] - 1].encode("utf-16-le")
            found = line[2 * comment["start_column"] : 2 * comment["end_column"]].decode("utf-16-le")
            self.assertEqual((found, comment["selected_text"]), (expected, expected))

    def test_pull_keeps_local_edits(self) -> None:
        edited = self.out.read_text(encoding="utf-8").replace("none needed", "not needed")
        self.out.write_text(edited, encoding="utf-8")
        self.assertIn("edited locally", self.run_script())
        self.assertEqual(self.out.read_text(encoding="utf-8"), edited)
        self.assertTrue((self.dir / "plan.incoming.md").exists())

    def test_pull_refuses_a_file_that_is_not_a_mirror(self) -> None:
        self.out.write_text("# Something else\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.run_script()

    def test_local_comments_are_sent_once(self) -> None:
        self.add_local(
            "  - id: a1\n    author: Ann\n    text: About 5.\n    resolved: false\n    reply_to: t1\n"
            "  - id: b1\n    author: Cem (cem)\n    text: Agreed.\n    resolved: false\n    reply_to: a1\n"
            "  - id: c1\n    author: Ann\n    text: New\n    resolved: false\n    line: 12\n    selected_text: Plan\n"
        )
        changes = self.outgoing()
        replies = [request["addCommentReply"]["post"]["content"] for request in changes["requests"]]
        self.assertEqual(replies, ["About 5.", "Cem: Agreed."])
        self.assertEqual(changes["threads"]["t1"]["passage"], "are low")
        self.assertEqual([comment["text"] for comment in changes["new_comments"]], ["New"])

        self.doc["commentThreads"][0]["replies"] = [post("r1", "Ann", "About 5."), post("r2", "Ann", "Cem: Agreed.")]
        self.doc["commentThreads"].append({"commentId": "t3", "status": "OPEN", "headPost": post("t3", "Ann", "New")})
        self.assertFalse(any(self.outgoing().values()))

    def test_local_resolution_is_sent_and_survives_a_refresh(self) -> None:
        text = self.sidecar.read_text(encoding="utf-8")
        self.sidecar.write_text(text.replace("    resolved: false", "    resolved: true", 1), encoding="utf-8")
        expected = [{"addCommentReply": {"commentId": "t1", "post": {"commentAction": "RESOLVE"}}}]
        self.assertEqual(self.outgoing()["requests"], expected)
        self.run_script("--comments-only", "--me", "Ann")
        self.assertEqual(self.outgoing()["requests"], expected)

    def test_refresh_keeps_the_text_and_moves_comments(self) -> None:
        edited = self.out.read_text(encoding="utf-8").replace("# Plan", "# Plan\n\nAn added line.")
        self.out.write_text(edited, encoding="utf-8")
        before = sidemark.read_comments(self.sidecar)[0]["line"]
        self.run_script("--comments-only", "--me", "Ann")
        self.assertEqual(self.out.read_text(encoding="utf-8"), edited)
        self.assertEqual(sidemark.read_comments(self.sidecar)[0]["line"], before + 2)

    def test_text_changes_are_told_apart(self) -> None:
        text = self.out.read_text(encoding="utf-8")
        self.out.write_text(text.replace("none needed", "not needed"), encoding="utf-8")
        self.doc["fileContent"] = self.doc["fileContent"].replace("# Plan", "# New plan")
        changes = self.outgoing()
        self.assertEqual(changes["text_edits"], [{"old": "  - **Trust:** none needed.", "new": "  - **Trust:** not needed."}])
        self.assertEqual(changes["doc_changes"], [{"old": "# Plan", "new": "# New plan"}])

        self.doc["fileContent"] = self.doc["fileContent"].replace("none needed", "not needed")
        self.assertEqual(self.outgoing()["text_edits"], [])

    def test_old_read_gives_a_warning(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            sidemark.warn_if_old("2026-01-01T00:00:00Z")
        self.assertIn("WARNING", output.getvalue())

    def test_result_is_found_in_the_session_files(self) -> None:
        folder = self.dir / "project" / "session"
        folder.mkdir(parents=True)
        entry = {"type": "user", "timestamp": "2026-01-02", "message": {"content": [{"text": json.dumps(self.doc)}]}}
        (folder / "a.jsonl").write_text("not json\n" + json.dumps(entry) + "\n", encoding="utf-8")
        with mock.patch.object(sidemark, "TRANSCRIPTS", self.dir):
            self.assertEqual(sidemark.from_transcripts(DOC), (self.doc, "2026-01-02"))


class ReadCommentsTest(unittest.TestCase):
    def read(self, text: str) -> list[dict]:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.review.yaml"
            path.write_text(text, encoding="utf-8")
            return sidemark.read_comments(path)

    def test_quoting_styles(self) -> None:
        cases = {
            "plain words": "plain words",
            "'it''s: fine'": "it's: fine",
            '"a\\n\\u00e9 \\"b\\""': 'a\n\u00e9 "b"',
            "'one\n\n      two'": "one\ntwo",
            '"one\\\n      \\ two"': "one two",
            "|-\n      one\n        two\n\n      three": "one\n  two\n\nthree",
            ">\n      one\n      two\n\n      three": "one two\nthree\n",
            "2026-01-01T00:00:00Z": "2026-01-01T00:00:00Z",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                comments = self.read(f"comments:\n  - id: a\n    text: {source}\n    resolved: true\n")
                self.assertEqual(comments, [{"id": "a", "text": expected, "resolved": True}])

    def test_anything_else_stops_with_an_error(self) -> None:
        for source in ("*alias", "[a, b]", '"open', "a: b", "x # note", "{}"):
            with self.subTest(source=source), self.assertRaises(SystemExit):
                self.read(f"comments:\n  - id: a\n    text: {source}\n")

    def test_written_values_are_read_back(self) -> None:
        comment = {"id": "a", "text": "x: 'y' \"z\" #\n\n \u00a0\u2028\\ \U0001F600", "line": 3, "resolved": False}
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "x.md"
            sidemark.write_sidecar(out, [comment])
            self.assertEqual(sidemark.read_comments(Path(f"{out}.review.yaml")), [comment])


class CliTest(unittest.TestCase):
    def test_help_exits_zero(self) -> None:
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, check=False, env=env)
        self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
