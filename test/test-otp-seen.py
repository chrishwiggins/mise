"""Exercise _otp_emit's not-new warning without touching mail or the clipboard."""
import importlib.machinery, importlib.util, os, sys, tempfile, types, io, contextlib

os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()
loader = importlib.machinery.SourceFileLoader("gar", "/Users/wiggins/mise/py/gmail-api-rw")
spec = importlib.util.spec_from_loader("gar", loader)
g = importlib.util.module_from_spec(spec)
loader.exec_module(g)

raw = b"From: voice-noreply@google.com\r\nSubject: code\r\n\r\nYour code is 123456\r\n"
fails = 0


def run(code, ms):
    res = types.SimpleNamespace(code=code, ambiguous=False, rule="", candidates=[])
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = g._otp_emit(res, raw, ms, "x@example.com", copy_clip=False)
    return rc, out.getvalue(), err.getvalue()


def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1


rc, out, err = run("1981934", 1000)
check("first showing: no warning", "NOT NEW" not in err and out == "1981934\n" and rc == 0)
rc, out, err = run("1981934", 1000)
check("repeat: warning on stderr", "NOT NEW" in err and out == "1981934\n")
check("repeat: warning precedes from-line", err.index("NOT NEW") < err.index("from "))
rc, out, err = run("1570776", 2000)
check("new code: no warning", "NOT NEW" not in err)
rc, out, err = run("1981934", 3000)
check("same digits, newer mail: no warning", "NOT NEW" not in err)
seen = open(g._otp_seen_path()).read()
check("file holds no code", "1981934" not in seen and "1570776" not in seen)
check("file mode 600", oct(os.stat(g._otp_seen_path()).st_mode & 0o777) == "0o600")
os.chmod(os.path.dirname(g._otp_seen_path()), 0o500)
rc, out, err = run("9999999", 4000)
check("unwritable cache still prints code", out == "9999999\n" and rc == 0)
for text, want in (("600", 600), ("90s", 90), ("10m", 600), ("2h", 7200),
                   ("10M", 600), ("", None), ("ten", None), ("5d", None), ("-5", None)):
    check(f"--within {text!r} -> {want}", g._otp_window_seconds(text) == want)
check("label 900 s reads 15 min", g._otp_window_label(900) == "15 min")
check("label 90 s reads 90 s", g._otp_window_label(90) == "90 s")
sys.exit(fails)
