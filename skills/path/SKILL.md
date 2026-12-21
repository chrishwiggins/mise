---
name: path
description: Reply with only the full path, written relative to ~, of the file currently under discussion. Use when the user types /path, optionally with a filename or hint as argument.
---

# /path

Print the complete path of the file being discussed, written relative
to `~` with the leading `~/`. Nothing else.

## Behavior

1. Find the target file.

   - With an argument: the argument names the file. A project-relative
     path such as `doc/report.md` resolves against the current project
     directory. A bare filename such as `data.tsv` matches files
     mentioned, read, edited or created in this conversation, then
     falls back to a search of the project.

   - Without an argument: use the file most recently under discussion
     (mentioned, read, written or edited in the last few turns).

2. Write it relative to the home directory: `$HOME/projects/x/doc/report.md`
   becomes `~/projects/x/doc/report.md`. Paths outside the home directory
   stay absolute.

3. Reply with only the path: one line, no backticks, no prose, no
   trailing punctuation. The output is for pasting into a shell.

4. If several files are equally under discussion, print one path per
   line, most relevant first.

5. If nothing is under discussion, or the argument matches nothing, ask
   one short question instead of guessing.

## Example

The conversation has been about `doc/report.md` in `~/projects/x`, and
the user types `/path`:

```
~/projects/x/doc/report.md
```

## Notes

- Never print a path that has not been seen in this session (discussed,
  listed or created). If unsure the file exists, check with `ls` first.
