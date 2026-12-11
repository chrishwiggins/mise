#!/usr/bin/env python3.11
"""critic.py: send code or a technical paper to an open-weight model
for an adversarial review, and write the review to a markdown file.

Backends:
  ollama      (default) local, free, nothing leaves the Mac.
  cloudflare  Workers AI on your own account, through a temporary
              `wrangler dev --remote` Worker the script starts and stops.
              Kept under the free 10,000 neurons/day by a ledger.

Private settings live in ~/.config/critic/config (never in this repo),
one `key = value` per line:
  account_id = <Cloudflare account id>   passed to wrangler as
                                         CLOUDFLARE_ACCOUNT_ID; needed
                                         when your login sees more than
                                         one account
  deny = <regex>                         extra path pattern to refuse;
                                         repeatable
State (ledger, wrangler log) lives in ~/.local/state/critic/
($CRITIC_STATE overrides).

Examples:
  critic.py --kind code --out doc/review.md src/a.py src/b.py
  critic.py --kind paper --group --context rules.md --out r.md \
      paper.tex results.txt
  critic.py --dry-run ...            # print what would be sent; send nothing

Standard library only.
"""
import argparse, csv, datetime as dt, json, os, re, signal, socket
import subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = HERE / "critic_prompts"
WORKER = HERE / "critic_worker"
STATE = Path(os.environ.get("CRITIC_STATE",
                            Path.home() / ".local" / "state" / "critic"))
LEDGER = STATE / "ledger.csv"
WRANGLER_LOG = STATE / "wrangler.log"
CONFIG = Path.home() / ".config" / "critic" / "config"
LEDGER_FIELDS = ["time_utc", "backend", "model", "chunk", "tokens_in",
                 "tokens_out", "neurons", "seconds", "status"]


def read_config():
    cfg = {"deny": []}
    if CONFIG.is_file():
        for line in CONFIG.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = (x.strip() for x in line.split("=", 1))
            if k == "deny":
                cfg["deny"].append(v)
            else:
                cfg[k] = v
    return cfg


CFG = read_config()
DENY = [r"(^|/)\.env", r"\.pem$", r"\.key$", r"credentials", r"token",
        r"secret", r"id_rsa", r"\.pickle$"] + CFG["deny"]

# USD per million tokens (in, out) from the Workers AI catalog read
# 2026-12-10. Neurons = USD / 0.011 * 1000.
CF_PRICES = {
    "@cf/openai/gpt-oss-120b": (0.35, 0.75),
    "@cf/openai/gpt-oss-20b": (0.20, 0.30),
    "@cf/google/gemma-4-26b-a4b-it": (0.10, 0.30),
    "@cf/qwen/qwen3.8-27b": (0.45, 3.20),
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast": (0.293, 2.253),
    "@cf/mistralai/mistral-small-3.1-24b-instruct": (0.351, 0.555),
    "@cf/qwen/qwen2.5-coder-32b-instruct": (0.66, 1.00),
}
USD_PER_NEURON = 0.011 / 1000
FREE_NEURONS_PER_DAY = 10000

DEFAULT_MODEL = {"ollama": "gpt-oss:20b",
                 "cloudflare": "@cf/openai/gpt-oss-120b"}


def est_tokens(text):
    return int(len(text) / 3.5) + 1


def numbered(path):
    lines = Path(path).read_text(errors="replace").splitlines()
    width = len(str(len(lines)))
    body = "\n".join(f"{i + 1:>{width}}| {s}" for i, s in enumerate(lines))
    return f"=== FILE: {path} ===\n{body}\n=== END FILE: {path} ===\n"


def check_paths(paths):
    bad = [p for p in paths if any(re.search(d, str(p)) for d in DENY)]
    missing = [p for p in paths if not Path(p).is_file()]
    if bad:
        sys.exit("refusing: deny-listed path(s): " + ", ".join(map(str, bad)))
    if missing:
        sys.exit("missing file(s): " + ", ".join(map(str, missing)))


def build_chunks(args):
    if args.group:
        return [("all files", "".join(numbered(p) for p in args.files))]
    return [(str(p), numbered(p)) for p in args.files]


def messages_for(args, chunk_text):
    system = (PROMPTS / f"{args.kind}.md").read_text()
    parts = []
    if args.question:
        parts.append("QUESTION:\n" + Path(args.question).read_text())
    if args.context:
        for c in args.context:
            parts.append(f"CONTEXT ({c}):\n" + Path(c).read_text())
    parts.append("MATERIAL TO REVIEW:\n" + chunk_text)
    return [{"role": "system", "content": system},
            {"role": "user", "content": "\n\n".join(parts)}]


# ---------- ledger ----------

def ledger_today_neurons():
    if not LEDGER.exists():
        return 0.0
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    total = 0.0
    with LEDGER.open() as fh:
        for row in csv.DictReader(fh):
            if (row["backend"] == "cloudflare"
                    and row["time_utc"].startswith(today)):
                total += float(row["neurons"] or 0)
    return total


def ledger_add(row):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LEDGER_FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


# ---------- ollama ----------

def call_ollama(args, msgs):
    want = sum(est_tokens(x["content"]) for x in msgs)
    num_ctx = args.num_ctx or max(8192, int((want + args.max_tokens) * 1.25))
    body = {"model": args.model, "messages": msgs, "stream": False,
            "keep_alive": 0,
            "options": {"num_ctx": num_ctx, "num_predict": args.max_tokens,
                        "temperature": 0.2}}
    if args.think is not None:
        body["think"] = args.think
    req = urllib.request.Request(
        "http://localhost:11434/api/chat", data=json.dumps(body).encode(),
        headers={"content-type": "application/json"})
    t0 = time.time()
    d = json.loads(urllib.request.urlopen(req, timeout=3600).read())
    secs = time.time() - t0
    msg = d.get("message", {})
    tin, tout = d.get("prompt_eval_count", 0), d.get("eval_count", 0)
    status = "ok"
    # Truncation check: Ollama silently drops input beyond num_ctx.
    if tin < 0.6 * want:
        status = f"FAILED: input truncated ({tin} tokens read, about {want} sent)"
    elif not (msg.get("content") or "").strip():
        status = f"FAILED: empty answer (done_reason {d.get('done_reason')})"
    elif d.get("done_reason") == "length":
        status = "PARTIAL: stopped at token cap"
    return {"content": msg.get("content") or "", "tokens_in": tin,
            "tokens_out": tout, "neurons": 0.0, "seconds": secs,
            "status": status, "num_ctx": num_ctx,
            "thinking_chars": len(msg.get("thinking") or "")}


# ---------- cloudflare ----------

class Wrangler:
    """Start `wrangler dev --remote` for the critic Worker; stop it on exit."""

    def __enter__(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        STATE.mkdir(parents=True, exist_ok=True)
        self.log = open(WRANGLER_LOG, "w")
        env = dict(os.environ)
        if CFG.get("account_id"):
            env["CLOUDFLARE_ACCOUNT_ID"] = CFG["account_id"]
        self.proc = subprocess.Popen(
            ["wrangler", "dev", "--remote", "--port", str(self.port)],
            cwd=WORKER, stdout=self.log, stderr=subprocess.STDOUT,
            start_new_session=True, env=env)
        deadline = time.time() + 120
        while time.time() < deadline:
            time.sleep(2)
            text = Path(self.log.name).read_text(errors="replace")
            if "Ready on" in text:
                return self
            if self.proc.poll() is not None:
                break
        self.__exit__(None, None, None)
        sys.exit(f"wrangler dev did not start; see {WRANGLER_LOG}")

    def __exit__(self, *exc):
        if self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
        self.log.close()


def cf_neurons(model, tin, tout):
    pin, pout = CF_PRICES[model]
    return (tin * pin + tout * pout) / 1e6 / USD_PER_NEURON


def call_cloudflare(args, msgs, port):
    body = {"model": args.model, "messages": msgs,
            "max_tokens": args.max_tokens, "temperature": 0.2}
    if args.think is not None and args.think not in (True, False):
        body["reasoning"] = {"effort": args.think}
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}", data=json.dumps(body).encode(),
        headers={"content-type": "application/json",
                 "user-agent": "curl/8.7.1"})
    t0 = time.time()
    try:
        raw = urllib.request.urlopen(req, timeout=900).read()
    except urllib.error.HTTPError as e:
        raw = e.read()
    secs = time.time() - t0
    d = json.loads(raw)
    if "error" in d:
        return {"content": "", "tokens_in": 0, "tokens_out": 0,
                "neurons": 0.0, "seconds": secs,
                "status": "FAILED: " + d["error"][:200], "thinking_chars": 0}
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message", {})
    usage = d.get("usage", {})
    tin, tout = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
    neurons = usage.get("neurons") or cf_neurons(args.model, tin, tout)
    content = msg.get("content") or ""
    status = "ok"
    if not content.strip():
        status = f"FAILED: empty answer (finish {ch.get('finish_reason')})"
    elif ch.get("finish_reason") == "length":
        status = "PARTIAL: stopped at token cap"
    return {"content": content, "tokens_in": tin, "tokens_out": tout,
            "neurons": float(neurons), "seconds": secs, "status": status,
            "thinking_chars": len(msg.get("reasoning") or
                                  msg.get("reasoning_content") or "")}


# ---------- main ----------

def parse_think(v):
    if v is None:
        return None
    return {"true": True, "false": False}.get(v.lower(), v.lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--kind", choices=["code", "paper"], required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--backend", choices=["ollama", "cloudflare"], default="ollama")
    ap.add_argument("--model")
    ap.add_argument("--question", help="file holding the specific question")
    ap.add_argument("--context", action="append",
                    help="file sent with every chunk (repeatable)")
    ap.add_argument("--group", action="store_true",
                    help="send all files in one call instead of one per file")
    ap.add_argument("--think", help="false | true | low | medium | high")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--num-ctx", type=int, help="ollama context size")
    ap.add_argument("--daily-cap", type=float, default=9000,
                    help="cloudflare neurons/day this script may use (default 9000)")
    ap.add_argument("--max-cents", type=float, default=0.0,
                    help="allow cloudflare spend above the daily cap, in cents")
    ap.add_argument("--yes", action="store_true", help="skip the cloudflare prompt")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    args.model = args.model or DEFAULT_MODEL[args.backend]
    args.think = parse_think(args.think)
    check_paths(args.files + [Path(c) for c in (args.context or [])])

    chunks = build_chunks(args)
    plan = []
    for name, text in chunks:
        msgs = messages_for(args, text)
        plan.append((name, msgs, sum(est_tokens(x["content"]) for x in msgs)))

    where = "this Mac only" if args.backend == "ollama" else "Cloudflare Workers AI"
    print(f"backend: {args.backend} ({where}); model: {args.model}")
    for name, _, tok in plan:
        print(f"  chunk {name}: about {tok} tokens in")
    if args.backend == "cloudflare":
        if args.model not in CF_PRICES:
            sys.exit(f"no price for {args.model}; add it to CF_PRICES first")
        est = sum(cf_neurons(args.model, tok, args.max_tokens) for _, _, tok in plan)
        used = ledger_today_neurons()
        # only this run's neurons can be billed by this run
        over = max(0.0, min(est, used + est - args.daily_cap))
        print(f"  neurons: about {est:.0f} at most; used today (UTC) per ledger "
              f"{used:.0f}; daily cap {args.daily_cap:.0f}")
        if over > 0:
            cents = over * USD_PER_NEURON * 100
            if cents > args.max_cents:
                sys.exit(f"refusing: would pass the daily cap by about {over:.0f} "
                         f"neurons (about {cents:.2f} cents). Raise --max-cents to allow.")
            print(f"  allowed by --max-cents: about {cents:.2f} cents over the cap")
    if args.dry_run:
        print("dry run: nothing sent")
        return
    if args.backend == "cloudflare" and not args.yes:
        if input("send to Cloudflare? [y/N] ").strip().lower() != "y":
            sys.exit("not sent")

    results = []

    def run_all(port=None):
        for name, msgs, tok in plan:
            print(f"  sending {name} ...", flush=True)
            if args.backend == "ollama":
                r = call_ollama(args, msgs)
            else:
                r = call_cloudflare(args, msgs, port)
            ledger_add({"time_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                        "backend": args.backend, "model": args.model, "chunk": name,
                        "tokens_in": r["tokens_in"], "tokens_out": r["tokens_out"],
                        "neurons": round(r["neurons"], 1),
                        "seconds": round(r["seconds"], 1), "status": r["status"]})
            print(f"    {r['status']}; {r['tokens_in']} in, {r['tokens_out']} out, "
                  f"{r['seconds']:.0f} s", flush=True)
            results.append((name, r))

    if args.backend == "cloudflare":
        with Wrangler() as w:
            run_all(w.port)
    else:
        run_all()

    neurons = sum(r["neurons"] for _, r in results)
    usd = neurons * USD_PER_NEURON
    tin = sum(r["tokens_in"] for _, r in results)
    tout = sum(r["tokens_out"] for _, r in results)
    secs = sum(r["seconds"] for _, r in results)
    provider = ("Ollama on this Mac (nothing sent off the machine)"
                if args.backend == "ollama" else
                "Cloudflare Workers AI (through wrangler dev --remote)")
    cost = ("$0 (local)" if args.backend == "ollama" else
            f"{neurons:.0f} neurons, about ${usd:.4f} at list price; "
            f"free if within the 10,000 neurons/day allowance")
    out = [f"# Open-weight review ({args.kind})", "",
           f"Model: {args.model}", "", f"Provider: {provider}", "",
           f"Cost: {cost}", "",
           f"Date: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}", "",
           f"Tokens: {tin} in, {tout} out; {secs:.0f} seconds", "",
           f"Think setting: {args.think}", "",
           "Inputs: " + ", ".join(str(p) for p in args.files), ""]
    if args.context:
        out += ["Context files: " + ", ".join(args.context), ""]
    out += ["This review was written by the model named above and has not",
            "been checked. Treat each finding as a lead to verify.", ""]
    for name, r in results:
        out += [f"## {name}", "", f"Status: {r['status']}", "",
                r["content"].strip() or "(no answer)", ""]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(out))
    print(f"wrote {args.out}")
    if any(not r["status"].startswith("ok") for _, r in results):
        sys.exit(3)


if __name__ == "__main__":
    main()
