# skills

Claude Code skills, one folder each, with a `SKILL.md` in each.

To install one, copy or symlink its folder into `~/.claude/skills/`. If
its `SKILL.md` calls a script that is not in the folder, that script is
elsewhere in this repo and must be on PATH.

`unai` needs nothing on PATH, but it has one more step after installing:
run its `fetch.sh`, which downloads the open-source rule files it reads.
Its `test.sh` tests its Python scripts.
