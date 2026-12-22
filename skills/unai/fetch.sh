#!/bin/bash
# Fetch what the /unai skill reads: seven open-source writing skills
# from GitHub, and Strunk's The Elements of Style (1920) from Project
# Gutenberg. They are read as text; no code from them is run.
#
# usage: fetch.sh            install each repo at the commit listed below
#        fetch.sh --diff     show how the newest rule files differ from
#                            the installed ones; install nothing
#        fetch.sh --update   install the newest commit of each repo
#
# Files go in $UNAI_HOME, default ~/.local/share/unai.
set -euo pipefail

usage() { sed -n '2,11s/^# \{0,1\}//p' "$0"; }
[ $# -le 1 ] || { usage >&2; exit 2; }
case "${1:-}" in
    "")        mode=pinned ;;
    --diff)    mode=diff ;;
    --update)  mode=update ;;
    -h|--help) usage; exit 0 ;;
    *)         echo "fetch.sh: unknown option $1 (try --help)" >&2; exit 2 ;;
esac

# repo, commit, rule file
repos="
earino/beautiful-prose 51c7bd562ba40f896a3ca68d5bcee649725f2800 skills/beautiful-prose/references/editorial.md
blader/humanizer 772ddef05eaca885ea74a24eb3ff56c96a200a3b SKILL.md
hardikpandya/stop-slop 8da1f030185bdfe8471220585162991eaeb970e9 SKILL.md
AIScientists-Dev/academic-humanizer 4055cde3ef36c60e2deffde5eb73a50bc0d27c64 SKILL.md
tae898/academic-de-llm 38d56bf8bd4c10890fc592da420d45fdb489b818 skills/academic-de-llm/SKILL.md
skymanbp/sci-paper cdc0143c1be5285da1d94853e0e0b26de428a626 skills/de-ai/SKILL.md
dongshuyan/compass-skills f5d5e2c8820eb86735cf1dad8f9a7606150802d8 skills/academic-humanizer/SKILL.md
"

for tool in git curl python3; do
    command -v "$tool" > /dev/null || { echo "fetch.sh: $tool is not installed" >&2; exit 1; }
done
here="$(cd "$(dirname "$0")" && pwd)"
home="${UNAI_HOME:-$HOME/.local/share/unai}"
vendor="$home/vendor"
strunk="$home/strunk-1920.txt"
export GIT_TERMINAL_PROMPT=0   # fail, do not ask for a password

each_repo() {   # call "$1 slug commit rule-file dir" for every repo
    local slug commit rules
    while read -r slug commit rules; do
        [ -n "$slug" ] || continue
        "$1" "$slug" "$commit" "$rules" "$vendor/${slug%%/*}__${slug##*/}"
    done <<< "$repos"
}

installed() {
    if ! git -C "$4" --git-dir=.git rev-parse --quiet --verify HEAD > /dev/null 2>&1; then
        echo "fetch.sh: $1 is not installed; run fetch.sh first" >&2
        exit 1
    fi
}

download() {   # fetch the wanted commit and check it; install nothing
    local want=HEAD
    [ "$mode" != pinned ] || want="$2"
    [ -d "$4/.git" ] || git init --quiet "$4"
    git -C "$4" fetch --quiet --depth 1 "https://github.com/$1.git" "$want"
    case "$(git -C "$4" ls-tree FETCH_HEAD -- "$3")" in
        100*) ;;   # an ordinary file, not a symlink
        *) echo "fetch.sh: $1 no longer has $3; nothing was installed" >&2; exit 1 ;;
    esac
}

show_diff() {
    echo "== $1"
    git -C "$4" --no-pager diff --no-ext-diff HEAD FETCH_HEAD -- "$3"
}

checkout() {
    git -C "$4" -c advice.detachedHead=false -c core.symlinks=false \
        checkout --quiet --force --detach FETCH_HEAD
    printf '%s %s\n' "$1" "$(git -C "$4" rev-parse HEAD)"
}

if [ "$mode" = diff ]; then
    each_repo installed
    each_repo download
    each_repo show_diff
    exit 0
fi

mkdir -p "$vendor"
trap 'rm -f "$vendor/PINS.txt.new" "$strunk.new"' EXIT
each_repo download
rm -f "$vendor/PINS.txt"   # so a failure below leaves no outdated list
each_repo checkout > "$vendor/PINS.txt.new"
mv "$vendor/PINS.txt.new" "$vendor/PINS.txt"
cat "$vendor/PINS.txt"

# The Strunk text only verifies the quotes, so a failure is a warning.
if [ ! -s "$strunk" ]; then
    if curl -fsSL --max-time 60 -o "$strunk.new" \
        https://www.gutenberg.org/cache/epub/37134/pg37134.txt; then
        mv "$strunk.new" "$strunk"
    else
        echo "fetch.sh: warning: could not download the Strunk text, so its" >&2
        echo "fetch.sh: quotes were not verified. The skill works without it." >&2
        exit 0
    fi
fi
if ! python3 "$here/check-quotes.py" "$here/references/strunk-1920.md" "$strunk"; then
    mv "$strunk" "$strunk.bad"
    echo "fetch.sh: warning: $strunk.bad does not match the quotes: a bad" >&2
    echo "fetch.sh: download or a revised text. The skill works without it." >&2
fi
