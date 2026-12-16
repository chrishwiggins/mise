#!/bin/bash
# The notes pass of mtg must leave the /tmp prep files out until the
# meeting has words of its own (stream.txt or directives.md), so that
# an empty meeting is never written up from another meeting's prep.
# Hermetic: a temp HOME, stub tmux and claude first on PATH, and the
# prep file named through MTG_PREP. The stub claude saves what it was
# given on stdin. Set MTG_UNDER_TEST to test another copy of mtg.
set -u
MTG=${MTG_UNDER_TEST:-$(cd "$(dirname "$0")/.." && pwd)/bash/mtg}
T=$(mktemp -d /tmp/mtg-prep-guard-XXXXXX)
T=$(cd "$T" && pwd -P)
fails=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: want '$2' got '$3'"; fails=$((fails + 1)); fi; }

mkdir -p "$T/bin" "$T/home" "$T/tmux"
cat > "$T/bin/tmux" <<EOF
#!/bin/bash
exit 1
EOF
cat > "$T/bin/claude" <<EOF
#!/bin/bash
cat > '$T/given'
echo '# stub notes'
EOF
chmod +x "$T/bin/"*
echo '# Briefing: some other call' > "$T/prep.md"

export HOME=$T/home MTG_HOME=$T/home/mtg TMUX_TMPDIR=$T/tmux
export PATH=$T/bin:$PATH MTG_PREP=$T/prep.md
unset TMUX TMUX_PANE

# one final notes pass over a meeting dir holding the given stream and
# directives; prints how many PREP sections the model was given
prep_given() {
    d=$T/m$1
    mkdir -p "$d/.mtg"
    printf '%s' "$2" > "$d/stream.txt"
    printf '%s' "$3" > "$d/directives.md"
    rm -f "$T/given"
    (cd "$d" && /bin/bash "$MTG" --pass "$d" '' final) > "$T/out" 2>&1
    check "case $1: pass exits 0" 0 $?
    check "case $1: the model was called" yes "$([ -f "$T/given" ] && echo yes)"
    grep -c '^=== PREP ' "$T/given" 2>/dev/null
}

n=$(prep_given 1 '' ''); echo "$n" | sed '$d'
check "no stream at all: prep left out" 0 "$(echo "$n" | tail -1)"
n=$(prep_given 2 '09:00:00
09:00:05
' ''); echo "$n" | sed '$d'
check "timestamps only: prep left out" 0 "$(echo "$n" | tail -1)"
n=$(prep_given 3 '09:00:00 budget is 12
' ''); echo "$n" | sed '$d'
check "a word in the stream: prep given" 1 "$(echo "$n" | tail -1)"
n=$(prep_given 4 '09:00:00
' 'rename the title
'); echo "$n" | sed '$d'
check "a word in the directives: prep given" 1 "$(echo "$n" | tail -1)"

/bin/rm -rf "$T"
echo "$fails failure(s)"
[ "$fails" -eq 0 ]
