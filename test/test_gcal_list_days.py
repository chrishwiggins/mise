#!/usr/bin/env python3.11
"""Tests for `gcal-list [offset] --days N`: several days from one run, each printed
exactly as a single-day run prints it, and the flag refused anywhere it could change
what another command does. No network: the Google modules are stubbed."""

import importlib.machinery
import importlib.util
import io
import sys
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

PY = Path.home() / "mise/py"


def _install_stub(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module


_install_stub("googleapiclient")
_install_stub("googleapiclient.discovery", build=lambda *a, **k: None)
_install_stub("googleapiclient.errors", HttpError=type("HttpError", (Exception,), {}))
_install_stub("google_auth", get_credentials=lambda **k: None)
sys.path.insert(0, str(PY))

loader = importlib.machinery.SourceFileLoader("gcal_list_days", str(PY / "gcal-list"))
spec = importlib.util.spec_from_loader("gcal_list_days", loader)
assert spec is not None
gcal = importlib.util.module_from_spec(spec)
loader.exec_module(gcal)

TODAY = date.today()


def fake_fetch(_service, day):
    """One event a day, named by its offset; nothing two days from now."""
    off = (day - TODAY).days
    if off == 2:
        return []
    return [{"id": f"id{off}", "summary": f"event {off}",
             "start": {"dateTime": f"{day}T09:00:00-05:00"},
             "end": {"dateTime": f"{day}T10:00:00-05:00"}}]


def run(*args):
    """(exit code, stdout, number of logins, describe_event mock)"""
    out, code = io.StringIO(), 0
    with mock.patch.object(sys, "argv", ["gcal-list", *args]), \
         mock.patch.object(gcal, "get_calendar_service") as login, \
         mock.patch.object(gcal, "fetch_events", side_effect=fake_fetch), \
         mock.patch.object(gcal, "describe_event") as describe, \
         redirect_stdout(out), redirect_stderr(io.StringIO()):
        try:
            gcal.main()
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), login, describe


class Days(unittest.TestCase):
    def test_same_text_as_single_days_with_one_login(self):
        singles = "".join(run(f"{o:+d}")[1] for o in range(-1, 4))
        code, out, login, _ = run("-1", "--days", "5")
        self.assertEqual((code, out), (0, singles))
        self.assertEqual(login.call_count, 1)

    def test_one_flush_left_line_per_day(self):
        _, out, _, _ = run("--days", "4")
        heads = [line for line in out.splitlines() if line and not line[0].isspace()]
        self.assertEqual(len(heads), 4)
        for i, head in enumerate(heads):
            self.assertIn((TODAY + timedelta(days=i)).strftime("%A, %B %-d"), head)

    def test_refused_before_any_login(self):
        for args in (("--days",), ("--days", "0"), ("--days", "32"), ("--days", "x"),
                     ("--days", "2", "delete", "1"), ("--all", "--days", "2")):
            code, out, login, _ = run(*args)
            self.assertEqual((code, out), (1, ""), args)
            login.assert_not_called()

    def test_description_text_is_left_alone(self):
        code, _, _, describe = run("desc", "1", "--days", "3")
        self.assertEqual(code, 0)
        self.assertEqual(describe.call_args.args[2:], (1, "--days 3", False))


if __name__ == "__main__":
    unittest.main()
