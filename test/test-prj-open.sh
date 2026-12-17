#!/bin/bash
# prj -open / -open=NAME / --agents. Hermetic: HOME is a temp dir, the model
# list is a seeded cache, osascript and tc are stubs that record what prj
# would have typed into iTerm, and Ollama is a closed port.
set -u
PRJ=${PRJ:-$(cd "$(dirname "$0")/.." && pwd)/bash/prj}
BASH4=/opt/homebrew/bin/bash
H=$(mktemp -d /tmp/prj-open-XXXXXX)
fails=0
has() { if grep -qF -- "$2" <<< "$3"; then echo "ok   $1"; else echo "FAIL $1: no '$2' in: $3"; fails=$((fails + 1)); fi; }
hasnt() { if grep -qF -- "$2" <<< "$3"; then echo "FAIL $1: found '$2'"; fails=$((fails + 1)); else echo "ok   $1"; fi; }

mkdir -p "$H/.config/prj" "$H/.cache/prj" "$H/work" "$H/stub"
echo "{\"t\": {\"dir\": \"$H/work\", \"color\": \"sage\"}}" > "$H/.config/prj/projects.json"
cat > "$H/.cache/prj/openrouter-models.json" <<'EOF'
{"data": [
 {"id": "moonshotai/kimi-k3.1-pro", "hugging_face_id": "m/k", "supported_parameters": ["tools"], "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
 {"id": "z-ai/glm-5.3", "hugging_face_id": "z/g", "supported_parameters": ["tools"], "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
 {"id": "other/open-model", "hugging_face_id": "o/m", "supported_parameters": ["tools"], "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
 {"id": "closed/model", "hugging_face_id": "", "supported_parameters": ["tools"], "pricing": {"prompt": "0.000001", "completion": "0.000002"}}
]}
EOF
# Queries about existing windows print nothing; the create call prints an id.
cat > "$H/stub/osascript" <<'EOF'
#!/bin/bash
printf '%s\n' "$@" >> "$HOME/osa.log"
case "$*" in *"create window"*) echo 4242 ;; esac
EOF
printf '#!/bin/bash\n' > "$H/stub/tc"
chmod +x "$H/stub/osascript" "$H/stub/tc"

run() {
    : > "$H/osa.log"
    out=$(HOME=$H PATH="$H/stub:$PATH" PRJ_OLLAMA_URL=http://127.0.0.1:9 "$BASH4" "$PRJ" "$@" 2>&1 < /dev/null)
    rc=$?
    typed=$(cat "$H/osa.log")
}

run -open t
has "-open types the best model" "write text \"pi --model openrouter/moonshotai/kimi-k3.1-pro --thinking medium -c\"" "$typed"
has "-open titles the tab" "prj:t [open]" "$typed"
run t --open
has "flag after the slug works" "kimi-k3.1-pro" "$typed"
run -0 -open=glm t
has "-open=NAME picks the model" "pi --model openrouter/z-ai/glm-5.3 --thinking medium\"" "$typed"
hasnt "-0 drops -c" " -c" "$(grep 'pi --model' <<< "$typed")"
run -open=other/open-model t
has "an OpenRouter id works" "openrouter/other/open-model" "$typed"
run -open t "don't \"stop\""
has "prompt quoting reaches AppleScript escaped" "-- 'don'\\\\''t \\\"stop\\\"'" "$typed"

run -open=closed/model t
has "closed model is refused" "not an open-weight model" "$out"
hasnt "closed model opens no window" "create window" "$typed"
[ "$rc" -ne 0 ] && echo "ok   closed model exits nonzero" || { echo "FAIL closed model exit 0"; fails=$((fails + 1)); }
run -open=nosuch t
has "unknown name is refused" "no open agent named 'nosuch'" "$out"
hasnt "unknown name opens no window" "create window" "$typed"
run -open=local t
has "Ollama down is named" "Ollama is not answering" "$out"

run -edit t agent=open=glm
run t
has "agent=open=NAME is the project default" "openrouter/z-ai/glm-5.3" "$typed"
run -edit t agent=bogus
has "-edit refuses an unknown agent" "agent must be" "$out"

run --agents
has "--agents marks the best" "* kimi" "$out"
has "--agents flags a delisted pick" "NOT LISTED" "$out"
hasnt "--agents leaves out closed models" "closed/model" "$out"
run --agents all
has "--agents all lists the rest" "other/open-model" "$out"

/bin/rm -rf "$H"
echo "$fails failure(s)"
[ "$fails" -eq 0 ]
