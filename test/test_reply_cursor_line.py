"""The answer editor opens in insert mode two lines below the last header.

The bug: edit_headers_and_body passed vim a fixed `+16`. The commented
list of outboxes above the headers grows with the number of accounts,
so with 13 accounts Subject sat near line 21 and the cursor landed
inside the comments. Now the line is computed from the header block.

Hermetic: HOME points at a temp dir while loading, the venv re-exec is
disabled, the accounts config is a stub, and the editor is a recorder
that reads the file instead of opening vim. Nothing touches Gmail.
"""

import importlib.machinery
import importlib.util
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
TEMPLATE = "\n\nOn Mon, A wrote:\n> hi\n"


def run_editor(n_accounts, headers):
    """Run edit_headers_and_body with a stub vi; return (args, file lines)."""
    seen = {}

    def fake_call(args):
        seen["args"] = args
        seen["lines"] = Path(args[-1]).read_text().split("\n")
        return 0

    cfg = {"accounts": {f"a{i}": {"email": f"u{i}@example.com"}
                        for i in range(n_accounts)}}
    with mock.patch.dict(os.environ, {"EDITOR": "/usr/bin/vi",
                                      "HOME": TMP_HOME}), \
         mock.patch.object(G, "_load_accounts_config", lambda: cfg), \
         mock.patch.object(G, "_save_draft_recovery", lambda *a: None), \
         mock.patch.object(G, "EDITOR_TMP_DIR", TMP_HOME + "/m"), \
         mock.patch.object(G.subprocess, "call", fake_call):
        G.edit_headers_and_body(headers, TEMPLATE, "u0@example.com")
    return seen["args"], seen["lines"]


def cursor_line(args):
    nums = [a for a in args if a.startswith("+") and a[1:].isdigit()]
    assert len(nums) == 1, args
    return int(nums[0][1:])


class CursorLineTest(unittest.TestCase):
    def check(self, n_accounts, headers, last_header):
        args, lines = run_editor(n_accounts, headers)
        self.assertIn("+startinsert", args)
        line = cursor_line(args)
        last = max(i for i, s in enumerate(lines, 1)
                   if s.startswith(last_header + ":"))
        self.assertEqual(line, last + 2, (line, last, lines[:line + 1]))
        self.assertEqual(lines[last], "")          # blank separator
        self.assertEqual(lines[line - 1], "")      # cursor on an empty line
        self.assertFalse(lines[line - 1].startswith("#"))

    def test_reply_all_13_accounts(self):
        self.check(13, {"From": "u0@example.com", "To": "x@example.com",
                        "Cc": "y@example.com, z@example.com",
                        "Subject": "Re: hi"}, "Subject")

    def test_no_cc_one_account(self):
        self.check(1, {"From": "u0@example.com", "To": "x@example.com",
                       "Subject": "Re: hi"}, "Subject")

    def test_many_accounts(self):
        self.check(30, {"From": "u0@example.com", "To": "x@example.com",
                        "Subject": "Re: hi"}, "Subject")


if __name__ == "__main__":
    unittest.main()
