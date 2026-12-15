---
name: gdoc-sidemark
description: "Work on a Google Doc as a Markdown file in VS Code with its comments shown next to the text, then send replies, resolutions, new comments and edits back to the Doc, edits as suggestions. Use when someone wants to edit a shared Google Doc locally, see or answer Google Docs comments in VS Code, pull a Doc with its comments into Sidemark, sync local replies or edits back to a Google Doc, or let some co-authors stay in Google Docs while others work in VS Code or GitHub."
compatibility: Needs Python 3.10 or later, the Sidemark extension for VS Code, and a Google Docs tool that can read and write comments.
---

# Google Doc in VS Code, with comments

`gdoc-mirror` copies a Doc into a repository, one way. This skill also goes back: the person edits the text and answers comments in VS Code, and the agent sends that to the Doc without overwriting anyone's text or comments.

The text goes to `<file>.md` and the comments to `<file>.md.review.yaml`, which the [Sidemark](https://marketplace.visualstudio.com/items?itemName=wictor.mrsf-vscode) extension shows next to the text.

Input: the Doc URL and the local file, and what to do: `pull` or `sync`.

## Before you start

1. **Google tool.** Find the connector, MCP server or API access that can read a Doc with its comments, and send `insertComment`, `addCommentReply` and suggested edits ([Docs API](https://developers.google.com/workspace/docs/api/how-tos/suggestions)). With Claude's connectors, read with Google Drive `read_file_content` and `includeComments: true` (the script needs this form), and write with Google Docs `update_doc`. If the tool cannot write comments, say so, and give the person the list from Sync to enter by hand.
2. **Sidemark.** If it is missing, give the person the command: `code --install-extension wictor.mrsf-vscode`. Ask for the name they use in Sidemark (setting `sidemark.author`). It is `<NAME>` below, and is only needed for Sync. `<skill>` is the folder of this file. On Windows, use `python` if `python3` is missing.
3. **Who will see it.** The comments file holds the names and words of everyone who commented. If the repository is readable by people the Doc is not shared with, ask before writing the files there.

## Pull

1. Read the Doc with its comments, with the reading tool above.
2. **Pending suggestions.** The Drive text does not mark them: it runs the old and new wording together. If a passage looks doubled, or to be sure, read the Doc with Google Docs `read_doc`, which marks them. If there are any, tell the person, who can settle them first.
3. From the repository root, run `python3 <skill>/scripts/gdoc_to_sidemark.py <Doc URL> <file.md>`. In Claude Code the script finds the result of step 1 in the session files, so do not retype it. The `read` time it prints must be that of the read you just made. With another agent, save the result to a file and add `--json <file>`. It must be a JSON object with `title`, `commentThreads` (each with `commentId`, `status`, `headPost` and optional `replies`; each post with `postId`, `authorName`, `content`, `modifiedTime`) and `fileContent`, where `<comment_start id=...>` and `<comment_end id=...>` mark the commented text.
4. If the script writes `<file>.incoming.md`, there are local changes. Compare the two and report what differs. Use `--force` only when the person agrees to lose the local changes.

Report the number of open threads, anything the script could not place in the text, and any pending suggestions. Leave the files uncommitted unless the person asks.

Besides the two files, the script keeps the text as pulled in `.<file>.md.base`. Leave it alone, and commit it with the others if the files are shared.

## Sync

1. **Read the Doc again**, in two ways: with its comments, as for a pull, and with Google Docs `read_doc`, which marks pending suggestions and gives the positions (`startIndex`, `endIndex`) that new comments need. Then run, from the repository root:

   ```bash
   python3 <skill>/scripts/gdoc_to_sidemark.py <Doc URL> <file.md> --outgoing --me "<NAME>"
   ```

   It sends nothing. It prints `requests` (replies and resolutions), `threads` (what those threads are about), `new_comments`, `text_edits` (made locally) and `doc_changes` (made in the Doc since the last pull).
2. **Check the list before showing it.**
   - **Pending suggestions are unreliable in both text lists**: a replacement looks doubled, an insertion looks accepted, a deletion looks unsent. Compare every entry of `text_edits` and `doc_changes` with the suggestions `read_doc` marks. Leave out edits that are already suggested, and do not present someone's suggestion as a change to the Doc.
   - An edit that was suggested before and is no longer pending or in the Doc was probably rejected. Ask before sending it again.
   - If the same passage changed on both sides, show both versions and ask which one to keep.
   - For each new comment, find `selected_text` in the Doc without its Markdown marks. If it occurs more than once, use `line` to pick the right one. If it is a fragment such as "r before", or exists only in the local text, ask what to attach the comment to.
3. **Show the list** as numbered items and wait for an explicit go-ahead: first what others changed in the Doc, then each reply with the comment it answers, then resolutions, new comments, and text edits as old and new wording. Everything appears under the person's name; the script puts other people's names in front of their comments. Point out:
   - a reply that says something is changed, while the change is still only a suggestion;
   - an edit that removes the words a comment is attached to: once accepted, an open thread can lose its place.

   If the person drops an item, it stays in the local files and is offered again next time.
4. **Send.** If time has passed since step 1, read the Doc again: if it changed, redo the list. Pass the `revisionId` from `read_doc` as `requiredRevisionId` in `writeControl`, so that a change made meanwhile stops the call instead of shifting positions; each call returns the next one. Send comments first, then text edits, because edits shift positions. Send every reply or resolution to the same thread in its own call, replies before the resolution, otherwise their order can change.

   ```json
   {"addCommentReply": {"commentId": "<id>", "post": {"content": "<text>"}}}
   {"addCommentReply": {"commentId": "<id>", "post": {"commentAction": "RESOLVE"}}}
   {"insertComment": {"content": "<text>", "range": {"startIndex": 50, "endIndex": 59}}}
   ```

   Send text edits with `"writeControl": {"writeMode": "SUGGEST"}`, only the words that changed:

   ```json
   {"replaceAllText": {"containsText": {"text": "<old words, unique in the Doc>", "matchCase": true}, "replaceText": "<new words>"}}
   {"insertText": {"text": "<new words>", "location": {"index": 120}}}
   ```

   With positions, work from the end of the Doc backwards. Leave out Markdown marks, the frontmatter and the "Mirrored from Google Docs" line. Never replace the whole text: that deletes comments.
5. **Check.** Read the Doc again in both ways: the comments read shows that replies and comments arrived, `read_doc` that the edits are suggestions and not direct changes. Then run the script with `--comments-only --me "<NAME>"`, which refreshes the comments and keeps the local text.
6. **Others' changes** are not in the local text yet. Offer to add the `doc_changes` to the local file now, without anything that is only a suggestion. Otherwise they arrive with the next full pull. The `.base` file keeps the old text until then, which is fine.
7. **Later**, once the suggestions are accepted or rejected, pull again. The script will report local changes. If the two texts agree, or the person accepts the Doc's version, run it with `--force`.

Syncing again after an interruption is safe for comments: those already in the Doc are skipped. Two limits: a change to the wording of an existing comment is not noticed, and a reply is skipped if the thread already has one with the same text.

## In a group

- **Everyone in VS Code:** commit the `.md` and `.review.yaml` files together. No Google Doc is needed.
- **Some in Google Docs:** one person syncs. If several do, comments can be posted twice.

## Output

The local files, and after a sync a short report: what was sent, which suggestions wait for a decision, and how many threads are still open.

Never send anything to the Doc, push or change sharing without the person's go-ahead for that list.
