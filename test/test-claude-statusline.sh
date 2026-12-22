#!/bin/bash
# Feed bash/claude-statusline saved payloads and check the line it prints.
here="$(cd "$(/usr/bin/dirname "$0")/.." && pwd)"
tool="${1:-$here/bash/claude-statusline}"
tmp=$(/usr/bin/mktemp -d); trap '/bin/rm -rf "$tmp"' EXIT
now=1800000000; half=$((now + 302400)); bad=0
export CLAUDE_METER_NOW=$now CLAUDE_METER_LOG="$tmp/log.tsv" CLAUDE_SETTINGS="$tmp/s.json"
echo '{"autoCompactWindow":200000,"modelSettings":{"m-ok":{"autoCompactWindow":"auto"}}}' > "$tmp/s.json"

payload() { # id pct resets expires recache
  printf '{"model":{"id":"%s","display_name":"%s"},"rate_limits":{"five_hour":{"used_percentage":12},"seven_day":{"used_percentage":%s,"resets_at":%s}},"prompt_cache":{"expires_at":%s,"recache_tokens_if_cold":%s}}' "$1" "$1" "$2" "$3" "$4" "$5"
}
check() { # name, want|!unwanted, line
  case "$2" in
    !*) case "$3" in *"${2#!}"*) ok=0 ;; *) ok=1 ;; esac ;;
    *)  case "$3" in *"$2"*) ok=1 ;; *) ok=0 ;; esac ;;
  esac
  [ $ok = 1 ] && echo "ok   $1" || { echo "FAIL $1: [$3]"; bad=$((bad + 1)); }
}
Y=$'\033[33m'; RED=$'\033[1;31m'; DIM=$'\033[2m'

out=$(payload m-ok 40 $half $((now + 60)) 180000 | "$tool")
check "under pace is dim"      "${DIM}7d 40% / wk 50%" "$out"
check "warm cache is quiet"    "!COLD" "$out"
check "known model is quiet"   "!window?" "$out"
out=$(payload m-ok 60 $half $((now - 60)) 180000 | "$tool")
check "over pace is yellow"    "${Y}7d 60% / wk 50%" "$out"
check "cold large session"     "COLD 180k" "$out"
check "cold small is quiet"    "!COLD" "$(payload m-ok 60 $half $((now - 60)) 60000 | "$tool")"
check "above 85 is red"        "${RED}7d 90%" "$(payload m-ok 90 $half null null | "$tool")"
check "new model warns"        "window?" "$(payload m-new 10 $half null null | "$tool")"
check "1m suffix is stripped"  "!window?" "$(payload 'm-ok[1m]' 10 $half null null | "$tool")"
check "expired week is hidden" "!7d" "$(payload m-ok 99 $((now - 5)) null null | "$tool")"
out=$(payload claude-fable-9 30 $half null null | "$tool")
check "Fable banner stays"     "FABLE - METERED" "$out"
check "Fable shows 5h"         "5h 12%" "$out"
out=$(echo '{"model":{"id":"m-ok","display_name":"Only"}}' | "$tool" 2>&1)
check "missing fields"         "Only" "$out"
check "missing fields, no 7d"  "!7d" "$out"
check "missing fields, no err" "!line " "$out"
check "log keeps rises only"   "40 60 90 " "$(/usr/bin/cut -f2 "$tmp/log.tsv" | /usr/bin/tr '\n' ' ')"
echo "$bad failed"; [ $bad = 0 ]
