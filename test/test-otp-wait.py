"""m otp --wait: skips shown codes, takes a new one, times out. No mail, no clipboard."""
import contextlib, importlib.machinery, importlib.util, io, os, sys, tempfile, time, types

os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()
loader = importlib.machinery.SourceFileLoader("gar", "/Users/wiggins/mise/py/gmail-api-rw")
g = importlib.util.module_from_spec(importlib.util.spec_from_loader("gar", loader))
loader.exec_module(g)
g._OTP_WAIT_POLL_S = 0.05
sounds, fails = [], 0
g._otp_sound = sounds.append
g._otp_extract = lambda raw: (types.SimpleNamespace(
    code=raw.decode() or None, ambiguous=False, rule="", candidates=[]), "subj")
g._otp_sender = lambda raw: "x@example.com"


def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


def wait(polls, timeout=0.5, emails=("a",)):
    """polls: list of scan results, the last one repeating."""
    calls, cutoffs = [], []

    def scan(args, email, cutoff_ms):
        calls.append(email)
        cutoffs.append(cutoff_ms)
        return polls[min(len(calls) - 1, len(polls) - 1)]

    g._otp_scan_account = scan
    sounds.clear()
    out, err, status = io.StringIO(), io.StringIO(), None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            g.do_otp_wait(None, list(emails), timeout, 30, copy_clip=False)
        except SystemExit as e:
            status = e.code
    return status, out.getvalue(), err.getvalue(), len(calls), cutoffs


now = int(time.time() * 1000)
old, new = (now - 5000, b"1111111", "a"), (now, b"2222222", "a")

g._otp_seen_before("1111111", old[0])
s, out, err, n, cut = wait([[], [old], [new, old]])
check("shown code skipped, new one taken on poll 3", (s, out, n) == (0, "2222222\n", 3))
check("beeps Glass once", sounds == ["Glass"])
check("no NOT NEW warning on a new code", "NOT NEW" not in err)
check("cutoff stays fixed at start - grace",
      len(set(cut)) == 1 and abs(cut[0] - (time.time() - 30) * 1000) < 5000)
s, out, err, n, _ = wait([[new, old]])
check("the code it just gave counts as shown: exit 3", (s, out) == (3, ""))
check("timeout is silent", sounds == [])
s, out, _, _, _ = wait([[(now + 1, b"", "a")], [(now + 2, b"3333333", "a")]])
check("unreadable message does not end the wait", (s, out) == (0, "3333333\n"))
s, out, err, n, _ = wait([None])
check("account will not open: exit 1, error sound", (s, n, sounds) == (1, 1, ["Basso"]))
sys.exit(fails)
