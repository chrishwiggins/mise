#!/opt/homebrew/bin/bash
#
# test-pbcal-prompt.sh -- pbcal must hand its child claude a complete prompt.
#
# Background, 2026-12-03: a parsing rule added to the prompt contained a
# bare double-quoted phrase. The prompt was a double-quoted shell string,
# so the phrase closed it early, bash tried to run the rest of the prompt
# as a command ("File name too long"), and claude received empty stdin.
# `bash -n` passes such a file, so only running it shows the break.
#
# Hermetic: a fake HOME supplies a stub ~/.local/bin/claude that records
# its stdin and prints a canned script. No API call, no calendar call.
# pbcal always writes /tmp/calparse.sh, so the one already there is saved
# and put back.
#
# Usage: test-pbcal-prompt.sh            tests mise/bash/pbcal
#        PBCAL=/path/to/copy test-pbcal-prompt.sh

set -uo pipefail

PBCAL=${PBCAL:-/Users/wiggins/mise/bash/pbcal}

pass=0
fail=0

check() {
    local label=$1 expected=$2 actual=$3
    if [ "$expected" = "$actual" ]; then
        printf 'ok   %s\n' "$label"
        pass=$((pass + 1))
    else
        printf 'FAIL %s\n       expected: %s\n       actual:   %s\n' \
            "$label" "$expected" "$actual"
        fail=$((fail + 1))
    fi
}

work=$(mktemp -d /tmp/pbcal-test-XXXXXX)
saved=""
if [ -f /tmp/calparse.sh ]; then
    saved="$work/calparse.sh.saved"
    /bin/cp -p /tmp/calparse.sh "$saved"
fi
cleanup() {
    if [ -n "$saved" ]; then
        /bin/cp -p "$saved" /tmp/calparse.sh
    else
        /bin/rm -f /tmp/calparse.sh
    fi
    /bin/rm -rf "$work"
}
trap cleanup EXIT

mkdir -p "$work/home/.local/bin"
cat > "$work/home/.local/bin/claude" <<STUB
#!/bin/bash
cat > "$work/prompt.seen"
printf '%s\n' '<<<CALPARSE_START>>>' '#!/bin/bash' \\
    'cal_event add "Stub event" "2026-12-06 5:30pm" 60 ""' \\
    '<<<CALPARSE_END>>>'
STUB
chmod +x "$work/home/.local/bin/claude"

# The input carries every character that a shell string could mangle.
input='Party "at eight" on Sunday, $HOME and `date` stay literal. UWS.'

# /bin/bash (3.2) is pbcal's shebang, and it parses a heredoc inside
# $(...) less forgivingly than bash 5, so run under that one.
printf '%s' "$input" | HOME="$work/home" /bin/bash "$PBCAL" \
    > "$work/stdout" 2> "$work/stderr"
rc=$?

check "pbcal exits 0" 0 "$rc"
check "pbcal prints nothing on stderr" 0 "$(wc -c < "$work/stderr" | tr -d ' ')"
check "claude received a prompt" yes \
    "$([ -s "$work/prompt.seen" ] && echo yes || echo no)"

seen=$(cat "$work/prompt.seen" 2>/dev/null)
has() { case "$seen" in *"$1"*) echo yes ;; *) echo no ;; esac; }

check "prompt opens with the task" yes \
    "$([ "${seen:0:25}" = 'Parse the following text ' ] && echo yes || echo no)"
check "prompt ends with the input, verbatim" yes \
    "$([ "${seen: -${#input}}" = "$input" ] && echo yes || echo no)"
check "prompt carries the mode line" yes "$(has 'SOLO MODE: No invitations.')"
check "prompt carries the solo empty-string example" yes \
    "$(has 'Use empty string "" for attendees')"
check "prompt carries the subcommand" yes "$(has "cal_event add <title>")"
check "prompt carries the quoted date example" yes "$(has '"Jan 5" means next January')"
check "prompt carries the quoted when example" yes "$(has '"2025-12-06 11:00am"')"
check "prompt carries the literal code fence" yes "$(has 'NO ```bash - just')"
check "prompt carries both markers" yes \
    "$(has '<<<CALPARSE_START>>>
<<<CALPARSE_END>>>')"
check "prompt carries the cal_skip signature" yes \
    "$(has 'cal_skip "<date and what>: <reason>" once')"
check "no backslash leaked into the prompt" no "$(has '\')"

check "generated script holds the stub event" yes \
    "$(grep -q '^cal_event add "Stub event"' /tmp/calparse.sh && echo yes || echo no)"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[ "$fail" -eq 0 ]
