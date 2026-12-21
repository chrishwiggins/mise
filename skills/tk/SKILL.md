---
name: tk
description: Fill every TK placeholder in the files under discussion. Resolve each from the repo and other sources first, ask the user only about what cannot be recovered, and never invent a value. Use when the user types /tk, optionally with file paths.
---

# /tk

TK is the journalist's mark for "fact goes here, I will get it later".
This skill goes and gets it.

```
/tk fill TKs in the files under discussion
/tk <path> [<path>...] fill TKs in the named files
```

## The one rule

A TK is replaced by a fact you can point at, or it is not replaced.

This skill exists to prevent filling a TK with something plausible. A
TK that survives is a visible hole; a TK filled with a guess is an
invisible one, and it ships. A TK you cannot source stays in place
until the user answers.

Every replacement traces to one of these:

- a file you read this session

- a lookup you ran this session (mail, calendar, web, contacts)

- something the user said in this conversation

- the user's answer to a question you asked

Never to your own earlier statement in this session.

## Phase 1: find the TKs

If paths were given, use them. If not, take the file most recently
written, edited or discussed. When several files are plausibly in play,
take them all rather than guessing.

Then scan:

    grep -n "TK" <file>

Report what you found before changing anything, with line numbers and
enough surrounding text to show each hole in context. TK appears inside
ordinary words (Atkinson, network), so look at each hit rather than
trusting a pattern.

A TK can mark more than the literal token. `Main St at TK street` needs
a cross street, but `To: TK RECIPIENT` means the audience is undecided,
which is a larger question than a missing string.

## Phase 2: resolve what you can

Do the lookups before asking anything. Most TKs are recoverable, and
asking about a fact sitting in the repo wastes the user's turn. Common
sources:

- the repo itself: earlier drafts, notes, data files

- any mail, calendar or contacts tools available in this environment

- the web, for public facts (an address, a venue, an organization's
  formal name)

A verified fact goes straight in. Note its source in a few words for the
report ("from the March 3 email", "from the calendar").

## Phase 3: ask about the rest, once

Whatever survives Phase 2 is unknown. Put every remaining question to
the user in one round, never one per turn. For each question, show the
line the TK sits in so the user answers in context.

If a TK marks a decision the user has not made (which audience, which
number, whether to include something), that is a decision, not a
lookup. Lay out the choices; do not pick one.

## Phase 4: edit, then report

Replace only the TKs. Do not improve the prose around them or fix other
things you notice; that makes it hard to see what was filled. If you see
a real problem next to a TK, mention it in the report and leave the text
alone.

Then report one line per TK, each giving:

- what it was

- what it became

- where the fact came from

Say which TKs were left in place and why. Ending with
unfilled TKs is an acceptable outcome; pretending to have filled them is
not.

If the file is an email draft, do not send it.

## Do not

- Fill a TK with a plausible value and hedge in the report.

- Ask something the repo answers.

- Ask in several separate turns.

- Expand to files nobody mentioned.

- Rewrite the surrounding sentence.

- Fill a TK inside quoted email history. Quoted text belongs to the
  person who wrote it; leave it alone and say so.
