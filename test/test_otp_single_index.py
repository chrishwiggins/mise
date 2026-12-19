"""otp and otp-add take one message index; more than one is refused.

The bug: `m gv 2,3 otp` ran `msg_index = indices[0]`, read message 2,
dropped message 3 without a word, and exited 0. Now two or more indexes
print an error naming the extras and exit non-zero, before any account
is opened. One index, and no index (message 1), behave as before.

Hermetic: HOME points at a temp dir, the venv re-exec is disabled while
loading, and every function that would open an account or fetch mail is
replaced by a recorder. Nothing here touches Gmail, OAuth tokens or mail
on disk.
"""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "py" / "gmail-api-rw"


TMP_HOME = tempfile.mkdtemp()
FAKE_ENV = {"HOME": TMP_HOME, "XDG_CACHE_HOME": TMP_HOME}


def load_module():
    """Load py/gmail-api-rw as a module without its venv re-exec.

    HOME is a temp dir while loading, so the config, token and alias
    paths the script expands at import time point nowhere real. The
    environment and bytecode setting are restored afterward.
    """
    loader = importlib.machinery.SourceFileLoader("gmail_api_rw", str(SCRIPT))
    spec = importlib.util.spec_from_loader("gmail_api_rw", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    real_execv, real_dwb = os.execv, sys.dont_write_bytecode
    os.execv = lambda *a, **k: None
    sys.dont_write_bytecode = True
    try:
        with mock.patch.dict(os.environ, FAKE_ENV):
            loader.exec_module(mod)
    finally:
        os.execv = real_execv
        sys.dont_write_bytecode = real_dwb
    return mod


G = load_module()


class OtpIndexTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.saved = {}

        def record(name, exit_code=None):
            def stub(*a, **k):
                self.calls.append((name, a))
                if exit_code is not None:
                    raise SystemExit(exit_code)
                return (object(), "x@example.com") if name == "auth" else 0
            return stub

        stubs = {
            "check_dependencies": lambda: True,
            "_authenticated_service": record("auth"),
            "do_otp_index": record("otp_index"),
            "do_otp_add": record("otp_add"),
            # The real one always exits once it has looked.
            "do_otp_newest": record("otp_newest", exit_code=0),
            "build": record("NETWORK", exit_code=99),
            "get_credentials": record("NETWORK", exit_code=99),
        }
        for name, fn in stubs.items():
            self.saved[name] = getattr(G, name)
            setattr(G, name, fn)

    def tearDown(self):
        for name, fn in self.saved.items():
            setattr(G, name, fn)

    def run_main(self, *argv):
        """Run main() on argv; return (exit code, stderr)."""
        err = io.StringIO()
        saved_argv = sys.argv
        sys.argv = ["gmail-api-rw", *argv]
        code = 0
        try:
            with mock.patch.dict(os.environ, FAKE_ENV), \
                    contextlib.redirect_stderr(err), \
                    contextlib.redirect_stdout(io.StringIO()):
                G.main()
        except SystemExit as exc:
            code = exc.code or 0
        finally:
            sys.argv = saved_argv
        return code, err.getvalue()

    def names(self):
        return [name for name, _ in self.calls]

    def test_two_indexes_refused(self):
        for mode in ("otp", "otp-add"):
            for argv in (("2,3", mode), ("2", "3", mode), (mode, "2-3")):
                with self.subTest(argv=argv):
                    self.calls.clear()
                    code, err = self.run_main(*argv)
                    self.assertNotEqual(code, 0)
                    self.assertIn(f"{mode} only works with a single message", err)
                    self.assertIn("extra: [3]", err)
                    self.assertEqual(self.calls, [], "nothing may run")

    def test_one_index_accepted(self):
        code, _ = self.run_main("2", "otp")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["auth", "otp_index"])
        self.assertEqual(self.calls[1][1][1], 2)

        self.calls.clear()
        code, _ = self.run_main("2", "otp-add")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["auth", "otp_add"])
        self.assertEqual(self.calls[1][1][1], 2)

    def test_no_index_accepted(self):
        # otp-add, and otp with a query, default to message 1.
        code, _ = self.run_main("otp-add")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["auth", "otp_add"])
        self.assertEqual(self.calls[1][1][1], 1)

        self.calls.clear()
        code, _ = self.run_main("otp", "-q", "from:x")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["auth", "otp_index"])
        self.assertEqual(self.calls[1][1][1], 1)

        # Bare otp still scans for the newest code.
        self.calls.clear()
        code, _ = self.run_main("otp")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["otp_newest"])


if __name__ == "__main__":
    unittest.main()
