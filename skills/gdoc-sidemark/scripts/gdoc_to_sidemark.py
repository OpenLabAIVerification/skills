#!/usr/bin/env python3
"""Turn a Google Doc read through the Drive connector into Markdown plus Sidemark comments.

Claude reads the Doc with the Drive connector (read_file_content, includeComments: true),
then runs this script. It takes the connector's result from the Claude Code transcript,
so the text is never retyped, and writes:

    <out>.md                the document, with provenance in the frontmatter
    <out>.md.review.yaml    the comment threads, shown by the Sidemark VS Code extension
    .<out>.md.base          the text as pulled, to tell later who changed what

If <out>.md was edited locally since the last pull, or has comments added or resolved locally,
nothing is overwritten: the new pull goes to <out>.incoming.md for comparison.

With --comments-only the local text stays as it is and only the comments are brought up to
date; local ones that are not in the Doc yet are kept. Use this after syncing back, while
your text edits are still suggestions in the Doc.

With --outgoing nothing is written. It prints what was done locally in Sidemark and is not
in the Doc yet: replies and resolutions as requests for the Docs connector (update_doc), and
new comments with the passage they belong to, whose position must be looked up in the Doc.
It also compares the text: `text_edits` were made locally and are not in the Doc yet,
`doc_changes` were made in the Doc since the last pull.

Usage:
    python gdoc_to_sidemark.py <doc id or URL> <out.md> [--json FILE] [--force | --comments-only | --outgoing] [--me NAME]
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

TRANSCRIPTS = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "projects"
MARKER = re.compile(r"<comment_(start|end) id=([^>\s]+)>")
LIST_ITEM = re.compile(r"\s*([-*+]|\d+\.)\s")
NOTE = "*Mirrored from Google Docs, comments in the Sidemark panel.*"


# Sidemark's comment files are YAML. This reads the part of YAML they use (a list of comments with
# simple values, in any quoting style) and stops with an error on anything else.

ESCAPES = {
    "0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r",
    "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0", "L": "\u2028", "P": "\u2029",
}
BLANK = " \t\r\n"  # not the non-breaking space, which is common in Google Docs text
KEY = re.compile(r"( *)([A-Za-z_][\w.-]*):(?: +(.*))?$")
BLOCK = re.compile(r"([|>])(?:([1-9])([+-]?)|([+-]?)([1-9]?))\s*$")


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def block_scalar(header: re.Match[str], lines: list[str], indent: int) -> str:
    """A value written over several lines after | or >."""
    explicit, chomp = header[2] or header[5], header[3] or header[4] or ""
    filled = [line for line in lines if line.strip(" ")]
    width = indent + int(explicit) if explicit else (indent_of(filled[0]) if filled else 0)
    rows = [line[width:] for line in lines]
    trailing = 0
    while rows and not rows[-1]:
        rows.pop()
        trailing += 1
    if header[1] == "|":
        text = "\n".join(rows)
    else:
        text, previous, blanks = "", None, 0
        for row in rows:
            if not row:
                blanks += 1
                continue
            if previous is None:
                text = "\n" * blanks + row
            elif previous[0] in " \t" or row[0] in " \t":
                text += "\n" * (blanks + 1) + row
            else:
                text += ("\n" * blanks or " ") + row
            previous, blanks = row, 0
    if chomp == "-" or (not rows and chomp != "+"):
        return text
    return text + "\n" * ((trailing + bool(rows)) if chomp == "+" else 1)


def quoted_scalar(source: str) -> str:
    """A value in single or double quotes, which may continue over several lines."""
    quote, out, i, keep = source[0], "", 1, 0
    while i < len(source):
        char = source[i]
        if char == quote:
            if quote == "'" and source[i + 1 : i + 2] == "'":
                out, i = out + "'", i + 2
                continue
            rest = source[i + 1 :].strip(BLANK)
            if rest and not rest.startswith("#"):
                raise ValueError("text after the closing quote")
            return out
        if char == "\n" or (quote == '"' and source[i : i + 2] == "\\\n"):
            escaped = char == "\\"
            gap = re.compile(r"\n[ \t]*(?:\n[ \t]*)*").match(source, i + escaped)
            blanks = gap[0].count("\n") - 1
            if not escaped:
                out = out[:keep] + out[keep:].rstrip(" \t")
            out += "\n" * blanks if blanks or escaped else " "
            i, keep = gap.end(), len(out)
            continue
        if quote == '"' and char == "\\":
            code = source[i + 1 : i + 2]
            size = {"x": 2, "u": 4, "U": 8}.get(code)
            if size:
                out, i = out + chr(int(source[i + 2 : i + 2 + size], 16)), i + 2 + size
            elif code in ESCAPES:
                out, i = out + ESCAPES[code], i + 2
            else:
                raise ValueError(f"unknown escape \\{code}")
            keep = len(out)
            continue
        out, i = out + char, i + 1
    raise ValueError("a quote is not closed")


def scalar(first: str, more: list[str], indent: int) -> Any:
    """One value: `first` follows the colon, `more` are the deeper lines below it."""
    first = first.strip(BLANK)
    header = BLOCK.match(first)
    if header:
        return block_scalar(header, more, indent)
    if not first and any(line.strip(BLANK) for line in more):
        while not more[0].strip(BLANK):
            more = more[1:]
        first, more = more[0].strip(BLANK), more[1:]
    if first[:1] in ("'", '"'):
        return quoted_scalar("\n".join([first, *more]))
    text, blanks = first, 0
    for line in more:
        if not line.strip(BLANK):
            blanks += 1
        else:
            text, blanks = text + ("\n" * blanks or " ") + line.strip(BLANK), 0
    if text[:1] in tuple("[]{}&*!|>%@`#,") or text[:2] in ("- ", "? ") or re.search(r":([ \t]|$)|[ \t]#", text):
        raise ValueError(f"unexpected value {text[:40]!r}")
    if text in ("", "~", "null", "Null", "NULL"):
        return None
    if text.lower() in ("true", "false") and text in (text.lower(), text.upper(), text.title()):
        return text.lower() == "true"
    if re.fullmatch(r"[-+]?\d+", text):
        return int(text)
    if re.fullmatch(r"[-+]?(\.\d+|\d+(\.\d*)?)([eE][-+]?\d+)?", text):
        return float(text)
    return text


def read_map(lines: list[str], indent: int, first_line: int) -> dict[str, Any]:
    """`key: value` lines that all start at the same indentation."""
    out: dict[str, Any] = {}
    i = 0
    while i < len(lines):
        if not lines[i].strip(BLANK) or lines[i].lstrip(BLANK).startswith("#"):
            i += 1
            continue
        match, start = KEY.match(lines[i]), i
        i += 1
        while i < len(lines) and (not lines[i].strip(BLANK) or indent_of(lines[i]) > indent):
            i += 1
        try:
            if not match or len(match[1]) != indent or match[2] in out:
                raise ValueError("expected a new `key: value`")
            out[match[2]] = scalar(match[3] or "", lines[start + 1 : i], indent)
        except ValueError as error:
            raise ValueError(f"line {first_line + start}: {error}") from None
    return out


def read_comments(path: Path) -> list[dict[str, Any]]:
    """The comments in a Sidemark file."""
    lines = path.read_text(encoding="utf-8").split("\n")
    try:
        start = next(i for i, line in enumerate(lines) if re.match(r"comments:\s*(\[\])?\s*$", line))
    except StopIteration:
        sys.exit(f"{path}: no list of comments found")
    if "[]" in lines[start]:
        return []
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"[A-Za-z_]", lines[i])), len(lines))
    rest = lines[start + 1 : end]
    item = next((re.match(r"( *)- +", line) for line in rest if line.strip(BLANK)), None)
    if item is None:
        if any(line.strip(BLANK) for line in rest):
            sys.exit(f"{path}: the list of comments has an unexpected form")
        return []
    dash, indent = item[1] + "-", item.end()
    starts = [i for i, line in enumerate(rest) if line.startswith(dash + " ")]
    comments = []
    try:
        for begin, stop in zip(starts, [*starts[1:], len(rest)]):
            block = [rest[begin].replace("-", " ", 1), *rest[begin + 1 : stop]]
            comments.append(read_map(block, indent, start + 2 + begin))
    except ValueError as error:
        sys.exit(f"{path}: cannot read this file, {error}")
    return comments


def write_value(value: Any) -> str:
    """A value in the JSON form, which is also valid YAML."""
    text = json.dumps(value, ensure_ascii=False)
    return re.sub("[\x7f-\x9f\u2028\u2029\ufeff]", lambda match: f"\\u{ord(match[0]):04x}", text)


def write_map(values: dict[str, Any], first: str = "", other: str = "") -> str:
    prefixes = [first] + [other] * len(values)
    return "".join(f"{prefix}{key}: {write_value(value)}\n" for prefix, (key, value) in zip(prefixes, values.items()))


def strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def from_transcripts(doc_id: str) -> tuple[dict[str, Any], str]:
    """Return the most recent connector result for this Doc and the time it was read."""
    best: tuple[str, dict[str, Any]] | None = None
    newest_first = sorted(TRANSCRIPTS.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in newest_first[:20]:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if doc_id not in line or "fileContent" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if entry.get("type") != "user":
                    continue
                for text in strings(entry):
                    if not text.lstrip().startswith("{") or "fileContent" not in text:
                        continue
                    try:
                        data = json.loads(text)
                    except json.JSONDecodeError:
                        continue
                    stamp = entry.get("timestamp", "")
                    if doc_id in data.get("viewUrl", "") and "commentThreads" in data:
                        if best is None or stamp >= best[0]:
                            best = (stamp, data)
    if best is None:
        sys.exit("No connector result with comments found for this Doc. Read it with the connector first.")
    return best[1], best[0]


def tidy(content: str) -> str:
    """Unescape ampersands and separate paragraphs, so the Markdown preview matches the Doc."""
    lines = [line for line in content.replace("\\&", "&").split("\n") if line.strip()]
    out: list[str] = []
    for line in lines:
        if out and not (LIST_ITEM.match(line) and LIST_ITEM.match(out[-1])):
            out.append("")
        out.append(line.rstrip())
    return "\n".join(out) + "\n"


def extract(marked: str) -> tuple[str, dict[str, tuple[int, int]]]:
    """Remove the comment markers and return the plain text with each comment's range."""
    plain, starts, ranges, position, length = [], {}, {}, 0, 0
    for match in MARKER.finditer(marked):
        piece = marked[position : match.start()]
        plain.append(piece)
        length += len(piece)
        position = match.end()
        if match[1] == "start":
            starts[match[2]] = length
        elif match[2] in starts:
            ranges[match[2]] = (starts[match[2]], length)
    plain.append(marked[position:])
    text = "".join(plain)
    for key, (start, end) in ranges.items():
        while start < end and text[start] in "* \n":
            start += 1
        while end > start and text[end - 1] in "* \n":
            end -= 1
        ranges[key] = (start, end)
    return text, ranges


def place(text: str, offset: int) -> tuple[int, int]:
    """Line (1-based) and column (0-based, UTF-16 code units) of an offset."""
    line_start = text.rfind("\n", 0, offset) + 1
    return text.count("\n", 0, offset) + 1, len(text[line_start:offset].encode("utf-16-le")) // 2


def to_comments(threads: list[dict[str, Any]], text: str, ranges: dict[str, tuple[int, int]]) -> list[dict[str, Any]]:
    comments: list[dict[str, Any]] = []
    for thread in threads:
        head = thread["headPost"]
        resolved = thread.get("status") == "RESOLVED"
        for post in [head, *thread.get("replies", [])]:
            content = post.get("content", "").strip()
            if content == "EMOJI_PLACEHOLDER":
                content = "[emoji reaction]"
            elif not content and resolved and post is not head:
                content = "[marked as resolved]"
            comment: dict[str, Any] = {
                "id": post["postId"],
                "author": post.get("authorName", "Unknown (not exported by Google)"),
                "timestamp": post["modifiedTime"],
                "text": content or "[no text in Google's export]",
                "resolved": resolved,
                "x_gdoc_thread": thread["commentId"],
                "x_gdoc_resolved": resolved,
            }
            if post is not head:
                comment["reply_to"] = head["postId"]
            elif thread["commentId"] in ranges:
                start, end = ranges[thread["commentId"]]
                line, column = place(text, start)
                end_line, end_column = place(text, end)
                comment.update(line=line, end_line=end_line, start_column=column, end_column=end_column)
                if 0 < end - start <= 4096:
                    comment["selected_text"] = text[start:end]
            comments.append(comment)
    return comments


def digest(body: str) -> str:
    return hashlib.sha256(body.replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()


def base_path(path: Path) -> Path:
    return path.with_name(f".{path.name}.base")


def body_of(text: str) -> str:
    """The document without the frontmatter."""
    return text.split("---\n", 2)[2].strip() if text.startswith("---\n") else text.strip()


def changed_lines(old: str, new: str) -> list[dict[str, str]]:
    a, b = old.split("\n"), new.split("\n")
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    changes = [("\n".join(a[i:j]), "\n".join(b[k:m])) for tag, i, j, k, m in blocks if tag != "equal"]
    return [{"old": before, "new": after} for before, after in changes]


def compare_text(path: Path, doc_body: str) -> dict[str, Any]:
    """What changed locally and in the Doc since the last pull."""
    base_file = base_path(path)
    if not base_file.exists():
        return {"note": "no copy of the pulled text was kept, compare the two texts by hand"}
    base, local, remote = base_file.read_text(encoding="utf-8").strip(), body_of(path.read_text(encoding="utf-8")), doc_body.strip()
    edits = [] if local == remote else changed_lines(base, local)
    arrived = set(map(str, changed_lines(base, remote)))
    return {
        "text_edits": [edit for edit in edits if str(edit) not in arrived],
        "doc_changes": [edit for edit in changed_lines(base, remote) if str(edit) not in set(map(str, changed_lines(base, local)))],
    }


def warn_if_old(stamp: str) -> None:
    try:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return
    if age.total_seconds() > 600:
        print(f"WARNING: this read of the Doc is {int(age.total_seconds() // 60)} minutes old. Read it again, with comments.")


def local_changes(path: Path, sidecar: Path, doc_id: str) -> str | None:
    """Say why the existing mirror must not be overwritten, or return None."""
    if not path.exists():
        return None
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    try:
        meta = read_map(parts[1].split("\n"), 0, 2) if len(parts) == 3 and not parts[0] else {}
    except ValueError:
        meta = {}
    if doc_id not in str(meta.get("mirror_of", "")):
        sys.exit(f"{path} is not a mirror of this Doc. Choose another name.")
    if digest(parts[2]) != meta.get("body_sha256"):
        return "the text was edited locally"
    if sidecar.exists():
        comments = read_comments(sidecar)
        if any("x_gdoc_thread" not in comment for comment in comments):
            return "comments were added locally"
        if any(comment.get("resolved") != comment.get("x_gdoc_resolved") for comment in comments):
            return "comments were resolved or reopened locally"
    return None


class Local:
    """The local comments, compared with the threads now in the Doc.

    Everything is posted under the account that syncs, so with `me` set, comments by anyone
    else start with their name. A comment whose text is already in the Doc counts as sent,
    which makes it safe to sync again after an interruption.
    """

    def __init__(self, sidecar: Path, threads: list[dict[str, Any]], me: str | None) -> None:
        self.comments: list[dict[str, Any]] = read_comments(sidecar)
        self.by_id = {comment["id"]: comment for comment in self.comments}
        self.threads = {thread["commentId"]: thread for thread in threads}
        self.me = me

    def signed(self, comment: dict[str, Any]) -> str:
        author = re.sub(r"\s*\([^)]*\)$", "", comment.get("author", ""))
        return comment["text"] if not self.me or author == self.me else f"{author}: {comment['text']}"

    def root(self, comment: dict[str, Any]) -> dict[str, Any]:
        seen: set[str] = set()
        while comment.get("reply_to") in self.by_id and comment["id"] not in seen:
            seen.add(comment["id"])
            comment = self.by_id[comment["reply_to"]]
        return comment

    def thread(self, comment: dict[str, Any]) -> str | None:
        """The Doc thread a local comment belongs to, or None if its thread is not in the Doc yet."""
        root = self.root(comment)
        if "x_gdoc_thread" in root:
            return root["x_gdoc_thread"]
        known = {other.get("x_gdoc_thread") for other in self.comments}
        for key, thread in self.threads.items():
            if key not in known and thread["headPost"].get("content", "").strip() == self.signed(root).strip():
                return key
        return None

    def unsent(self) -> list[dict[str, Any]]:
        out = []
        for comment in self.comments:
            if "x_gdoc_thread" in comment:
                continue
            thread = self.thread(comment)
            if thread in self.threads:
                if comment is self.root(comment):
                    continue
                replies = self.threads[thread].get("replies", [])
                if any(reply.get("content", "").strip() == self.signed(comment).strip() for reply in replies):
                    continue
            out.append(comment)
        return out

    def unsent_states(self) -> dict[str, bool]:
        """Threads resolved (True) or reopened (False) locally and not yet in the Doc."""
        out = {}
        for comment in self.comments:
            key = comment.get("x_gdoc_thread")
            if key in self.threads and "reply_to" not in comment and comment["resolved"] != comment["x_gdoc_resolved"]:
                if comment["resolved"] != (self.threads[key].get("status") == "RESOLVED"):
                    out[key] = comment["resolved"]
        return out


def outgoing(local: Local) -> dict[str, Any]:
    """Collect local replies, resolutions and new comments that the Doc does not have yet."""
    requests: list[dict[str, Any]] = []
    new: list[dict[str, Any]] = []
    gone: list[str] = []
    for comment in local.unsent():
        thread, text = local.thread(comment), local.signed(comment)
        if thread is None:
            entry = {key: comment.get(key) for key in ("id", "reply_to", "selected_text", "line", "resolved")}
            new.append({**entry, "text": text})
        elif thread not in local.threads:
            gone.append(text)
        else:
            requests.append({"addCommentReply": {"commentId": thread, "post": {"content": text}}})
    for thread, resolved in local.unsent_states().items():
        action = "RESOLVE" if resolved else "REOPEN"
        requests.append({"addCommentReply": {"commentId": thread, "post": {"commentAction": action}}})
    about = {}
    for key in {request["addCommentReply"]["commentId"] for request in requests}:
        head = local.threads[key]["headPost"]
        passage = next((c.get("selected_text") for c in local.comments if c["id"] == head["postId"]), None)
        about[key] = {"author": head.get("authorName"), "comment": head.get("content"), "passage": passage}
    return {"requests": requests, "threads": about, "new_comments": new, "replies_to_deleted_threads": gone}


def refresh_comments(local: Local, remote: list[dict[str, Any]], text: str) -> list[dict[str, Any]]:
    """The Doc's comments placed in the local text, plus local ones that were not sent yet."""
    states = local.unsent_states()
    for comment in remote:
        if "reply_to" not in comment and comment["x_gdoc_thread"] in states:
            comment["resolved"] = states[comment["x_gdoc_thread"]]
        quote = comment.get("selected_text")
        if not quote:
            continue
        previous = local.by_id.get(comment["id"], comment).get("line", comment["line"])
        starts = [match.start() for match in re.finditer(re.escape(quote), text)]
        if starts:
            start = min(starts, key=lambda offset: abs(place(text, offset)[0] - previous))
            line, column = place(text, start)
            end_line, end_column = place(text, start + len(quote))
            comment.update(line=line, end_line=end_line, start_column=column, end_column=end_column)
        else:  # The passage was edited: point at the line and let Sidemark flag it.
            line = min(previous, text.count("\n") + 1)
            comment.update(line=line, end_line=line)
            comment.pop("start_column"), comment.pop("end_column")
    for comment in local.unsent():
        thread = local.thread(comment)
        if thread in local.threads:
            comment["reply_to"] = local.threads[thread]["headPost"]["postId"]
        remote.append(comment)
    return remote


def write_sidecar(out: Path, comments: list[dict[str, Any]]) -> None:
    document = out.name
    if out.resolve().is_relative_to(Path.cwd()):
        document = out.resolve().relative_to(Path.cwd()).as_posix()
    content = write_map({"mrsf_version": "1.0", "document": document})
    content += "comments:\n" if comments else "comments: []\n"
    content += "".join(write_map(comment, "  - ", "    ") for comment in comments)
    Path(f"{out}.review.yaml").write_text(content, encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("doc", help="Google Doc id or URL")
    parser.add_argument("out", type=Path, help="Markdown file to write")
    parser.add_argument("--json", type=Path, help="connector result saved to a file, instead of the transcript")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--force", action="store_true", help="overwrite local edits and local comments")
    mode.add_argument("--comments-only", action="store_true", help="refresh the comments, keep the local text")
    mode.add_argument("--outgoing", action="store_true", help="print local comment changes to send, write nothing")
    parser.add_argument("--me", help="your name in Sidemark; other people's comments are sent with their name in front")
    args = parser.parse_args()

    found = re.search(r"/d/([\w-]+)", args.doc)
    doc_id = found[1] if found else args.doc
    if args.json:
        data, stamp = json.loads(args.json.read_text(encoding="utf-8")), datetime.now(timezone.utc).isoformat()
    else:
        data, stamp = from_transcripts(doc_id)
        warn_if_old(stamp)

    out: Path = args.out
    if args.outgoing:
        changes = outgoing(Local(Path(f"{out}.review.yaml"), data["commentThreads"], args.me))
        sys.stdout.reconfigure(encoding="utf-8")
        print(f"Compared with the Doc as read at {stamp}.")
        changes.update(compare_text(out, extract(NOTE + "\n\n" + tidy(data["fileContent"]))[0]))
        print(json.dumps(changes, ensure_ascii=False, indent=2))
        return
    reason = None if args.force or args.comments_only else local_changes(out, Path(f"{out}.review.yaml"), doc_id)
    if reason:
        out = out.with_suffix(".incoming.md")
        print(f"Kept {args.out}: {reason}. The new pull goes to {out}.")

    body, ranges = extract(NOTE + "\n\n" + tidy(data["fileContent"]))
    meta = {
        "mirror_of": f"https://docs.google.com/document/d/{doc_id}/edit",
        "title": data["title"],
        "captured_at": stamp,
        "tool": "Google Drive connector",
        "comments_preserved": all(thread["commentId"] in ranges for thread in data["commentThreads"]),
        "body_sha256": digest(body),
    }
    front = "---\n" + write_map(meta) + "---\n\n"
    text = front + body
    shifted = {key: (start + len(front), end + len(front)) for key, (start, end) in ranges.items()}
    comments = to_comments(data["commentThreads"], text, shifted)

    if args.comments_only:
        local = Local(Path(f"{out}.review.yaml"), data["commentThreads"], args.me)
        kept = len(local.unsent())
        write_sidecar(out, refresh_comments(local, comments, out.read_text(encoding="utf-8")))
        print(f"{out}: text kept, {len(data['commentThreads'])} threads refreshed, {kept} local comments not sent yet")
        return
    out.write_text(text, encoding="utf-8", newline="\n")
    write_sidecar(out, comments)
    if not reason:
        base_path(out).write_text(body, encoding="utf-8", newline="\n")

    threads = data["commentThreads"]
    unplaced = [thread["commentId"] for thread in threads if thread["commentId"] not in ranges]
    still_open = sum(thread.get("status") != "RESOLVED" for thread in threads)
    print(f"{out}: {len(threads)} threads ({still_open} open), {len(comments)} posts, read {stamp}")
    if unplaced:
        print(f"Without a position in the text: {', '.join(unplaced)}")


if __name__ == "__main__":
    main()
