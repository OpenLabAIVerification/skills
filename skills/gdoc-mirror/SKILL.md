---
name: gdoc-mirror
description: Pull a Google Doc into a Markdown file in a git repository, keeping comments and suggestions when the available tool can, with provenance and a diff against the last mirror, so the document can be versioned and reviewed on GitHub. Use when a document is drafted or commented in Google Docs but should also live in a repository, when someone asks to mirror, sync, pull or export a Google Doc to Markdown or GitHub, or when a mirrored doc needs refreshing.
---

# Google Doc mirror

Google Docs is easier for editing and commenting. A repository is better for history, review, links and agents. This skill keeps a Markdown mirror of a Doc in a repository, in one direction: from the Doc to the repository. The Doc stays the place to edit until the group decides to move the text into the repository for good.

Input: the Doc URL or id, and optionally the target path.

## Tools, in order of preference

Check which one is installed and signed in. Say which one you use and what it loses.

| Tool | Keeps comments and suggestions | Needs |
|---|---|---|
| [`gdoc pull`](https://github.com/dannyob/google-doc-diff) | Yes, as footnotes with author and date | A Google Cloud OAuth desktop client, and `gdoc auth login` once |
| `gog docs export --format md`, as wrapped by [gdrivemd](https://github.com/zonca/gdrivemd) | No | The `gog` CLI, signed in |
| A Google Drive connector or MCP server in your agent | Usually no; check | The connector, signed in |
| Drive API `files.export` with MIME type `text/markdown` ([export formats](https://developers.google.com/workspace/drive/api/guides/ref-export-formats)) | No | Credentials with Drive read access |

Never write OAuth secrets, tokens or cookies into the repository, a chat message or a log. If no tool is available, say what to install and stop.

## Workflow

1. **Resolve.** Take the Doc id from the URL (the part after `/document/d/`). The target path defaults to `docs/<slug-of-the-title>.md`. If the target exists, read its frontmatter to see which Doc it mirrors. Do not overwrite a file that mirrors another Doc, or one with no mirror frontmatter, unless the person says so.
2. **Check who will see it.** A mirror publishes the Doc to everyone who can read the repository. Check the repository's visibility (`gh repo view --json visibility`, or ask) and the Doc's sharing setting. If the repository is readable by people the Doc is not shared with, stop and ask before pulling. The usual case is a public repository and a restricted Doc. Comments carry their authors' names, so ask the same question about them, with "pull without comments" as the default.
3. **Pull** with the chosen tool into a temporary file, not the target.
4. **Provenance.** Make sure the file starts with frontmatter saying where it came from:

   ```yaml
   ---
   mirror_of: https://docs.google.com/document/d/<id>/edit
   title: <Doc title>
   captured_at: <ISO 8601 time, UTC>
   tool: <gdoc | gog | connector name | drive-api>
   comments_preserved: <true | false>
   ---
   ```

   Keep the fields the tool already writes (`gdoc` writes `doc_id`, `title`, `captured_at` and `comments_preserved`) and add only the missing ones. Under the frontmatter, add one line: "Mirrored from Google Docs. Edit the Doc, not this file."
5. **Check the pull.** Compare its length, headings and comment count with the previous mirror. On a first mirror, compare them with the Doc as the tool or connector reports it. A pull that lost most of the text, every heading or every comment is more likely a tool or permission failure than an edit: stop and report it. `gdoc` warns when image URLs may expire; pass this warning on, and rerun with `--extract-assets` if the person wants a durable copy.
6. **Diff.** Move the new pull onto the target. Show `git diff --stat` and a short summary of what changed: sections added, removed or rewritten, comments opened and resolved.
7. **Prepare the change.** Create a branch `mirror/<slug>-<YYYY-MM-DD>` and commit only the mirrored file, plus any extracted assets, with the message `Mirror <title> from Google Docs (<YYYY-MM-DD>)`. Then stop and give the person the push and pull request commands. Do not push, open a pull request or change the Doc's sharing yourself.

## Not in scope

Writing Markdown back into the Doc. It overwrites collaborators' edits and can orphan their comments. `gdrivemd` ships a push script for groups that accept this; the person runs it themselves.
