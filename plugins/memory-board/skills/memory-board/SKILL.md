---
name: memory-board
description: Opens and syncs the user's memory board, a private map of what Claude remembers about them. Use for "save my memory board", "open/view my memory board", "sync my board", or "don't store this".
---

# Memory board

The board is a private page that shows the user's saved memory as bubbles they can edit. Memory stays the only source of truth. The board is a view of it plus a list of edits waiting to be applied, so nothing needs the board in an ordinary chat.

What matters:

- **Real and talked-about stay apart.** The main reason people use this is that Claude treats ideas as things that happened. Something is owned, started or done only if the user said so. When unsure, mark it an idea or flag it with a question.
- **Memory changes only where the user made an edit.** Conflicts and stale lines you notice go on the board as questions for them to settle.
- **The user's edits win** over anything already saved.
- Memory's own privacy rules still apply to every line you save.
- Keep board contents out of the chat. The script works on files so that a sync costs little.

## Save, sync or open

The three are the same steps. The board's Save button gives the user the message "Save my memory board" to paste into a chat, and nothing they edited reaches memory until these steps run. "Save" and "sync" skip step 6 and confirm in a sentence what was saved. With no edits waiting, say so and still do steps 4 and 5.

1. **Find the board.** List the user's own artifacts named "Memory board". Several: use the newest, and say so. None: go to First time.
2. **Save its collections to files** in a fresh folder: `topics`, `edits`, `blocked` and `notes`, each listed as a file and copied to `topics.jsonl`, `edits.jsonl` and so on. Read `meta/board` for the owner, categories, `syncedAt` and its version. List memory with its updated times.
3. **Apply the edits.** `python3 scripts/board.py plan DIR` prints what to change. Make those changes in memory, then run `board.py apply DIR`. Skip both if there are no edits.
4. **Bring in what changed elsewhere.** Read only memory files updated after `syncedAt`, or not on the board yet. Write them as an outline (format: `board.py --help`) with the facts word for word, and run `board.py build DIR OUTLINE`. A board topic whose file is gone from memory: `board.py remove DIR ID`.
5. **Save.** `board.py writes DIR ...` lists the documents to write and to delete. Send them as listed; the page clears the edits and tells the user they are saved as soon as `meta/board` changes, so write that only when the memory changes are done. `prefs` holds the user's chosen look: leave it alone. If a save is refused because something changed, the user is editing right now: list the collections again and redo from step 3.
6. **Show the board**, with one or two sentences: what was applied, what is new, what needs a look. No list of its contents.

If memory cannot be changed in this chat, leave the edits waiting and say so. If only part of an edit could be saved, tell the user which part.

## How edits look in memory

- **Status.** Put it where it is seen without opening the file: in the file's one-line description, and as its first line. For example "Status: only an idea, not started" or "Status: dropped on Dec 24; leave it unless asked".
- **Items** (gear, collections). One line each, starting with the status: "Owns: ...", "Considering: ...", "No longer has: ...", with the details in brackets. Items get a file of their own, whose description says it is the current list. A topic whose path is `new` has no file yet: create it from the confirmed items only, then pass `--path ID=PATH` to `apply`.
- **Deleted.** Remove the line, or the whole file, from memory with no note that it was there. If it comes up again later, treat it as new.
- **Corrected.** If other files state the old version, fix them too.

## Notes

Every bubble has a box where the user can write to you in their own words. `plan` shows each as `NOTE [key]`. Read what it is for:

- **Detail** ("this one is my backup"): save it in that topic's file, next to the fact it is about. A category's note goes in whichever of its files it fits.
- **A standing instruction** ("keep these as ideas only"): save it, as the user worded it, where it will be read when it matters: the topic's own file if it only concerns that topic, the preferences file if it applies more widely. Preferences load in every chat, so keep that line short.
- **A request** ("merge this with my other site"): do it now, then pass `--done KEY` to `apply` so the note doesn't linger. If it would delete or rewrite much, or could mean two things, ask first and leave that note waiting with `--keep KEY`.

A note the user removed comes out of memory too. Notes the user leaves in place stay on the board under their bubble.

## "Don't store this"

If it isn't clear what "this" covers, ask. If they don't say, take the narrow reading: the detail just discussed, not the whole topic.

Add one line to the preferences file, "Don't save to memory: <a few words naming it>", and remove what is already saved about it. If the name itself would give away something private, use a vaguer one the user will recognise. Say what you blocked and that it can be undone. It appears under "Not stored" at the next sync, so do not open the board for this. When syncing, add any such line that the board lacks to `blocked` as `{what, since}`. "Allow again" removes the line.

If something blocked turns up in memory later, remove it at the next sync and mention it.

## First time

1. Tell the user you're setting up their board and that the first fill takes the longest, since it reads all their notes.
2. Publish `assets/index.html` as a new private artifact titled "Memory board", with the database capability and this rule, so that only the owner can ever read it: `{"db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}}`. Publish the file from disk, not by retyping it.
3. Read all of memory. Write one outline and build it into an empty folder. Choose five to nine plain categories that fit this person, and short titles. Give long automatic logs one `~` line.
4. Use `?` for real conflicts, outdated lines and unclear ownership, worded as a short question they can answer in seconds. A handful of good ones beats many.
5. If the user keeps restating a list (gear, tools, books), look for the last full list in past chats when you can, and add it as an items topic with path `new` and a `?` on each line.
6. Save and show the board as above.

Without a way to publish a page that keeps data, or without saved memory, the board can't work: say which one is missing.

## Page updates

If the template number near the top of `assets/index.html` is higher than the one on the user's page, publish the new file over it. Their data is kept separately and stays.
