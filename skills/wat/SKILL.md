---
name: wat
description: The user has read something and cannot place it, usually after switching between tasks. Restate it at greater length, with the background they have lost. Repeated /wat on the same thing widens the context each time; it never simplifies and never repeats. Use when the user types /wat, optionally followed by pasted text (assumed to be Claude's own words unless it is clearly the user's or someone else's).
---

# /wat

The user has read something and cannot place it. The usual cause is
switching between tasks, not bad wording and not a gap in their
knowledge, so the fix is more context. Treat them as an expert who has
been away from this thread.

## The argument

`$ARGUMENTS` is optional.

1. No argument: the target is your most recent reply, or the part of it
   they most plausibly stumbled on. If that reply has one obviously
   opaque item, explain that item.

2. Argument given: assume it is a paste of something you said. Find it in
   this conversation and explain it where it was said.

3. Argument that is clearly not yours: text in the user's own voice,
   typed as a question or a note, or a passage from a document, an email
   or another person. Do not look for it in your replies. Explain what it
   means from what this session knows and, if it names a file or a
   thing, read that.

4. Argument that mixes the two ("wat is this item 4 thing"): the quoted
   part is the target and the rest is the user's question about it.
   Answer that question.

When the paste matches nothing you said and is not clearly the user's,
say so in one line and explain it anyway from the session.

## First /wat on a target

Write it out in full sentences, leading with what it is in plain nouns:

- What the thing is. Expand every internal name, id, row number, token
  and abbreviation into what it refers to.

- What it was about: the project, the piece of work, and who is involved.

- Why it came up, and what it depends on.

- What, if anything, the user has to do or decide. If nothing, say so.

- If what you said has since gone stale or was wrong, say that first. A
  restatement must not repeat a stale claim.

## Repeated /wat on the same target

Count the /wat calls already made on this target in the conversation.
Each one goes a level wider than the last, and every level contains
things the earlier ones did not:

- Second: how it got here. The history behind it, the decisions already
  made and by whom, and what was tried. Quote the user's own earlier
  words where they set the direction.

- Third: the surrounding system. The other pieces this one connects to,
  the alternatives, and what would change under each.

- Fourth and later: go to the sources. Read the files, tables or
  documents behind the claim, and show the evidence with paths and line
  numbers.

A second /wat means the first one missed, so also change the angle: if
the first explained by definition, this one works through a concrete
example from the real data.

A repeat must never do these three things:

- Repeat. No sentence reused from an earlier answer. Refer back to it in
  a clause if needed.

- Dumb down. No analogies for children, no shorter words in place of the
  real terms, no "in simple terms". Keep the technical vocabulary and
  define it.

- Shrink. Each answer is longer than the one before, until the sources
  run out. If they have run out, say what is not known.

## Rules

- Every claim traces to this session, a file read now, or a verified
  source. If the background you need is not in the context, read it
  rather than reconstructing it. If it still cannot be established, say
  so.

- This is read-only. Do not act on the thing being explained, do not
  start any work it mentions, and do not treat /wat as choosing an option.

- Do not apologize, do not comment on the user having forgotten, and do
  not ask what confused them. Answer at once.

- No list of options at the end unless the target was a list of options.
