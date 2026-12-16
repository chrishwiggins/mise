#!/bin/bash
# mtg --cwd [name] and mtg -c / --resume, plus the forms that must not
# change. Hermetic: a temp HOME and MTG_HOME, a private TMUX_TMPDIR with
# TMUX unset, and stub tmux, claude, vim and prj first on PATH, so no real
# tmux server, claude, vim or prj is ever reached. The stub tmux logs its
# arguments, says no session exists, and hands out fake pane ids.
# Runs mtg under /bin/bash (3.2 on macOS) to keep it 3.2 compatible.
set -u
MTG=$(cd "$(dirname "$0")/.." && pwd)/bash/mtg
T=$(mktemp -d /tmp/mtg-cwd-resume-XXXXXX)
T=$(cd "$T" && pwd -P)
fails=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: want '$2' got '$3'"; fails=$((fails + 1)); fi; }

mkdir -p "$T/bin" "$T/home/mtg" "$T/tmux" "$T/proj" "$T/other" "$T/empty"
LOG=$T/tmux.log
cat > "$T/bin/tmux" <<EOF
#!/bin/bash
printf '%s\n' "\$*" >> '$LOG'
case \$1 in
    has-session|list-panes|display) exit 1 ;;
    new-session|split-window) echo %1 ;;
esac
exit 0
EOF
cat > "$T/bin/claude" <<EOF
#!/bin/bash
echo "\$PWD" > '$T/claude.cwd'
EOF
cat > "$T/bin/vim" <<EOF
#!/bin/bash
echo "\$PWD \$*" > '$T/vim.args'
EOF
cat > "$T/bin/prj" <<EOF
#!/bin/bash
echo "\$*" >> '$T/prj.log'
case "\$1 \${2:-}" in
    '--cd-path known') echo '$T/other' ;;
    '--slugs '*) echo known ;;
    *) exit 1 ;;
esac
EOF
chmod +x "$T/bin/"*

export HOME=$T/home MTG_HOME=$T/home/mtg TMUX_TMPDIR=$T/tmux
export PATH=$T/bin:$PATH PRJ=$T/bin/prj PRJ_NORESUME=$T/home/.config/prj/noresume
unset TMUX TMUX_PANE
today=$(date +%Y-%m-%d)

# run mtg in directory $1 with the rest as arguments; stdout+stderr in $T/out
run() { d=$1; shift; (cd "$d" && /bin/bash "$MTG" "$@") > "$T/out" 2>&1; }

# --cwd resolution, read off mtg -e on a dir that does not exist yet
run "$T/proj" -e --cwd
check "-e --cwd: exits 1 on a missing dir" 1 $?
check "--cwd resolves to \$PWD/mtg/<today>" "mtg: no meeting dir $T/proj/mtg/$today" "$(cat "$T/out")"
run "$T/proj" -e --cwd 'Big Sync'
check "--cwd name resolves to <today>-name" "mtg: no meeting dir $T/proj/mtg/$today-big-sync" "$(cat "$T/out")"

mkdir -p "$T/proj/mtg/$today-standup"
echo '09:00:00 earlier' > "$T/proj/mtg/$today-standup/stream.txt"
run "$T/proj" -e --cwd standup
check "--cwd after an ended meeting picks -v2" "mtg: no meeting dir $T/proj/mtg/$today-standup-v2" "$(cat "$T/out")"

# start a --cwd meeting: dir, session name and project context as for a slug
: > "$LOG"
run "$T/proj" --cwd standup
check "--cwd start exits 0" 0 $?
v2=$T/proj/mtg/$today-standup-v2
check "--cwd start creates the -v2 stream" yes "$([ -f "$v2/stream.txt" ] && echo yes)"
check "--cwd session named as for a slug" 1 "$(grep -c "^new-session .* -s mtg-proj-$today-standup-v2 -n mtg -c $v2 " "$LOG")"
check "--cwd ask prompt names the project" 1 "$(grep -c "belongs to the project in $T/proj " "$v2/.mtg/system.txt")"
check "--cwd did not ask prj" no "$([ -e "$T/prj.log" ] && echo yes || echo no)"
(cd "$v2" && /bin/bash "$MTG" --ask "$v2") > /dev/null 2>&1
check "ask column of a --cwd meeting runs in the project dir" "$T/proj" "$(cat "$T/claude.cwd")"

# -c in a dir with no stream.txt: error, non-zero, nothing created
before=$(find "$T" | sort)
: > "$LOG"
run "$T/empty" -c
check "-c without stream.txt exits 1" 1 $?
check "-c error says it needs stream.txt" 1 "$(grep -c 'must be run inside a meeting dir that holds stream.txt' "$T/out")"
after=$(find "$T" | sort)
check "-c without stream.txt creates nothing" "$before" "$after"
check "-c without stream.txt does not touch tmux" 0 "$(wc -l < "$LOG" | tr -d ' ')"

# -c in an ended meeting: the same dir is reopened, nothing lost, no -v2
old=$T/proj/mtg/2026-01-02-review
mkdir -p "$old"
printf '10:00:00 first line\n10:05:00 second line\n' > "$old/stream.txt"
printf '# Review\n\n- a decision\n' > "$old/notes.md"
printf 'call it Review\n' > "$old/directives.md"
cp "$old/stream.txt" "$old/notes.md" "$old/directives.md" "$T/empty/"
: > "$LOG"
run "$old" -c
check "-c in an ended meeting exits 0" 0 $?
check "-c reopens that same dir" 1 "$(grep -c "^new-session .* -s mtg-proj-2026-01-02-review -n mtg -c $old " "$LOG")"
check "-c makes no -v2" no "$([ -e "$old-v2" ] && echo yes || echo no)"
check "-c reports the same notes path" 1 "$(grep -cxF "mtg: meeting ended; notes: $old/notes.md" "$T/out")"
for f in stream.txt notes.md directives.md; do
    check "-c keeps $f byte for byte" same "$(cmp -s "$old/$f" "$T/empty/$f" && echo same)"
done
rm -f "$T/empty/"*
check "-c sets up .mtg again" yes "$([ -f "$old/.mtg/system.txt" ] && echo yes)"
(cd "$old" && /bin/bash "$MTG" --stream "$old") > /dev/null 2>&1
check "stream column edits the existing stream.txt" "$old -S .mtg/stream.vim stream.txt" "$(cat "$T/vim.args")"

# --resume (long form) in an unfinished meeting with no project
mkdir -p "$MTG_HOME/2026-01-03-sync/.mtg"
echo '11:00:00 x' > "$MTG_HOME/2026-01-03-sync/stream.txt"
: > "$LOG"
run "$MTG_HOME/2026-01-03-sync" --resume
check "--resume reopens an unfinished meeting" 1 "$(grep -c "^new-session .* -s mtg-2026-01-03-sync -n mtg -c $MTG_HOME/2026-01-03-sync " "$LOG")"

# rejected forms
run "$T/proj" --bogus
check "--bogus exits 1" 1 $?
check "--bogus is an unknown option" 1 "$(grep -c "unknown option '--bogus'" "$T/out")"
run "$old" -e -c
check "-e -c is rejected" 1 $?
run "$T/proj" nosuch
check "unknown slug still rejected" 1 "$(grep -c "'nosuch' is not a prj slug or alias" "$T/out")"

# existing forms resolve as before
run "$T/proj" -e known
check "-e SLUG resolves through prj" "mtg: no meeting dir $T/other/mtg/$today" "$(cat "$T/out")"
run "$T/proj" -e known 'Big Sync'
check "-e SLUG name" "mtg: no meeting dir $T/other/mtg/$today-big-sync" "$(cat "$T/out")"
run "$T/proj" -e -
check "-e - resolves to MTG_HOME" "mtg: no meeting dir $MTG_HOME/$today-meeting" "$(cat "$T/out")"
run "$T/proj" -e
check "bare -e is -e -" "mtg: no meeting dir $MTG_HOME/$today-meeting" "$(cat "$T/out")"
run "$T/proj" -e "$T/proj/mtg/nope"
check "-e DIR takes the dir as given" "mtg: no meeting dir $T/proj/mtg/nope" "$(cat "$T/out")"
run "$T/proj" --help
check "--help shows --cwd" 1 "$(grep -c '^ *mtg --cwd \[name\]' "$T/out")"
check "--help shows -c, --resume" 1 "$(grep -c '^ *mtg -c, --resume' "$T/out")"

check "no tmux socket in the private TMUX_TMPDIR" "" "$(find "$T/tmux" -mindepth 1)"

/bin/rm -rf "$T"
echo "$fails failure(s)"
[ "$fails" -eq 0 ]
