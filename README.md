# Memory board

A private, clickable map of everything Claude remembers about you. See it, fix it, and keep ideas you only talked about apart from things you actually did.

![The board in its Moonlight look](images/moonlight.png)

*The people and facts in these screenshots are made up.*

## Install

**In the Claude app:** open **Customize > Plugins**, choose **Add marketplace**, paste this repository's address, then install **memory-board**.

**In Claude Code:**

```
claude plugin marketplace add david-fly-ai/memory-board
claude plugin install memory-board@memory-board-marketplace
```

Then say **"open my memory board"** in a chat. The first time takes the longest, because Claude reads all of its notes about you.

## How it works

- Filled bubbles are real. Dashed ones are only ideas. A "?" means Claude isn't sure and wants you to check.
- Click any bubble to edit, confirm, add, drop or delete what's inside, or to leave Claude a note about it.
- Press **Save**, copy the message it gives you, and paste it into any chat with Claude. That is what updates Claude's memory.
- Say **"don't store this"** in a chat to keep something out of memory. It shows on the board under "Not stored", where you can undo it.

![A topic open in the Sunset look](images/sunset.png)

## Privacy

- Your board is created in your own Claude account, and only you can read it.
- This repository contains no one's data.
- Deleting something from the board removes it from Claude's memory, not from old chats.

## What you need

- Claude's memory turned on, in the version that saves memory as separate topics.
- Artifacts that can store data. Not every plan or app may have this yet.

This is an independent project. It isn't made or endorsed by Anthropic.
