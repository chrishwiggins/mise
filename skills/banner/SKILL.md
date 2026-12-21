---
name: banner
description: Put big text on the iTerm2 pane running this Claude Code session, as a badge (translucent text, upper right) or a background image (large text in any color), or clear it. Use when the user types /banner or asks for big text or a label on this terminal window, or for its removal.
---

# banner

The work is done by the `cbanner` script from this repo (`bash/cbanner`),
which must be on PATH. Run it from a plain Bash call. It finds the pane on
its own, by walking up the process tree to the `claude` process and writing
to that process's terminal, so do not pass `$(tty)`.

Map the request to one call:

- Badge (default): `cbanner '<text>'`. Use `\n` for a new line. The badge
  color comes from the iTerm2 profile and cannot be set by escape code.

- Background image: `cbanner --bg '<text>' [color]`. The color is any
  ImageMagick color name or `#rrggbb`. This mode needs ImageMagick
  (`magick`). iTerm2 may ask the user to allow the image first; if
  nothing appears, tell the user to look for that prompt.

- Clear both: `cbanner clear`.

- Another pane: `cbanner -t <tty> ...` (for example `012`, `ttys012` or
  `/dev/ttys012`).

Optional: `cbanner --auto` badges the pane with the session name and the
`claude` process id and tty. To label every new session, add it as a
SessionStart hook in `~/.claude/settings.json` and discard its output:

```
cbanner --auto >/dev/null 2>&1; exit 0
```

A `/banner` call replaces that label; `cbanner --auto` puts it back.

An exit status of 0 does not show that the text is visible, because the
Bash tool cannot see the screen. If it matters, ask the user to check.

Limits: iTerm2 on macOS only. Other terminals, the Claude desktop app and
IDE terminals ignore these escape codes.
