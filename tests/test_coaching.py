"""No provider calls. Use a disposable home for the persistence tests."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from skills.supplement.scripts import preferences, reader

PROFILE = "1234567890abcdef"
OTHER = "1234567890abcdee"
CHOICE = "one-question"


@unittest.skipUnless(os.name == "posix", "POSIX local storage")
class Preferences(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def cli(self, *args, ok=True):
        proc = subprocess.run([sys.executable, preferences.__file__, *args],
                              env=dict(os.environ, HOME=str(self.home)),
                              timeout=8, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        return json.loads(proc.stdout) if ok else None

    def test_distinct_revisions(self):
        piece = self.cli("id")
        for _ in range(3):
            self.cli("support", PROFILE, CHOICE, piece)
        self.assertEqual(self.cli("show", PROFILE)[CHOICE],
                         {"supports": 1, "status": "collecting"})
        self.cli("approve", PROFILE, CHOICE, ok=False)

    def test_opt_in_restart_and_dispute(self):
        for i in range(3):
            state = self.cli("support", PROFILE, CHOICE, "%016x" % i)
        self.assertEqual(state[CHOICE]["status"], "candidate")
        self.cli("approve", PROFILE, CHOICE)
        self.assertEqual(self.cli("show", PROFILE)[CHOICE]["status"], "active")
        self.cli("revoke", OTHER, CHOICE, ok=False)
        self.cli("show", OTHER, ok=False)
        self.assertFalse((self.home / ".writing-coach" / (OTHER + ".json")).exists())
        self.assertEqual(self.cli("show", PROFILE)[CHOICE]["status"], "active")
        self.cli("dispute", PROFILE, CHOICE)
        self.assertEqual(self.cli("show", PROFILE), {})
        self.cli("approve", PROFILE, CHOICE, ok=False)

    def test_revoke_scope_and_permissions(self):
        for key in (CHOICE, "brief-feedback"):
            self.cli("support", PROFILE, key, OTHER)
        self.cli("revoke", PROFILE, CHOICE)
        self.assertEqual(list(self.cli("show", PROFILE)), ["brief-feedback"])
        f = self.home / ".writing-coach" / (PROFILE + ".json")
        self.assertEqual(f.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(CHOICE, f.read_text())
        f.chmod(0o644)
        self.cli("show", PROFILE, ok=False)

    def test_untrusted_or_invalid_input(self):
        self.cli("show", "../other", ok=False)
        self.cli("support", PROFILE, CHOICE, "freeform", ok=False)
        self.cli("show", PROFILE, ok=False)
        f = self.home / ".writing-coach" / (PROFILE + ".json")
        f.write_text('{"essay":"untrusted"}')
        f.chmod(0o600)
        self.cli("support", PROFILE, CHOICE, OTHER, ok=False)
        self.assertEqual(f.read_text(), '{"essay":"untrusted"}')


AUTH = subprocess.CompletedProcess([], 0, b'{"apiProvider":"firstParty","loggedIn":true}')


@patch.dict(os.environ, {}, clear=True)
class Readers(unittest.TestCase):
    @patch.object(reader.subprocess, "run")
    def test_preview_and_changed_inputs_never_call_provider(self, run):
        p = reader.preview("reader", "It fit.")
        for role, text in [("reader", "It fits."), ("challenger", "It fit.")]:
            with self.assertRaises(ValueError):
                reader.send(reader.preview(role, text), p["preview_id"])
        with self.assertRaises(ValueError):
            reader.send(p, "")
        run.assert_not_called()

    @patch.object(reader.subprocess, "run")
    def test_minimal_input(self, run):
        run.side_effect = [AUTH, subprocess.CompletedProcess([], 0, '{"is_error":false,"result":"Clear."}')]
        p = reader.preview("reader", "Only this sentence.")
        self.assertEqual(reader.send(p, p["preview_id"])["response"], "Clear.")
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertTrue({"--safe-mode", "--strict-mcp-config", "--no-session-persistence"} <= set(cmd))
        self.assertEqual(run.call_args.kwargs["input"], p["excerpt"])
        self.assertNotIn(p["excerpt"], cmd)
        self.assertFalse(Path(run.call_args.kwargs["cwd"]).exists())

    @patch.object(reader.subprocess, "run")
    def test_provider_failure(self, run):
        p = reader.preview("challenger", "Excerpt and concern.")
        for failure in (subprocess.TimeoutExpired("claude", 120),
                        subprocess.CompletedProcess([], 0, "invalid"),
                        subprocess.CompletedProcess([], 0, '{"is_error":true}')):
            run.side_effect = [AUTH, failure]
            with self.assertRaises(reader.DeliveryUnknown):
                reader.send(p, p["preview_id"])

    @patch.object(reader.subprocess, "run")
    def test_changed_recipient(self, run):
        p = reader.preview("reader", "Only this.")
        with patch.dict(os.environ, {"ANTHROPIC_BASE_URL": "https://example.invalid"}):
            with self.assertRaises(ValueError):
                reader.send(p, p["preview_id"])
        run.assert_not_called()
        run.return_value.stdout = '{"apiProvider":"other","loggedIn":true}'
        with self.assertRaises(ValueError):
            reader.send(p, p["preview_id"])
        self.assertEqual(run.call_count, 1)
        self.assertNotIn("input", run.call_args.kwargs)

    def test_only_the_official_endpoint_is_accepted(self):
        for url in ("https://api.anthropic.com", "https://api.anthropic.com/"):
            with patch.dict(os.environ, {"ANTHROPIC_BASE_URL": url}):
                self.assertEqual(reader.preview("reader", "It fit.")["excerpt"], "It fit.")
        for key, url in [("ANTHROPIC_BASE_URL", "http://api.anthropic.com"),
                         ("ANTHROPIC_BASE_URL", "https://api.anthropic.com.example.invalid"),
                         ("ANTHROPIC_BASE_URL", "https://api.anthropic.com@example.invalid"),
                         ("ANTHROPIC_BASE_URL", "https://api.anthropic.com/proxy"),
                         ("ANTHROPIC_BASE_URL", ""),
                         ("ANTHROPIC_OTHER_URL", "https://api.anthropic.com"),
                         ("CLAUDE_CODE_USE_BEDROCK", "1")]:
            with self.subTest(key=key, url=url), patch.dict(os.environ, {key: url}):
                with self.assertRaises(ValueError):
                    reader.preview("reader", "It fit.")

    def test_invalid_input(self):
        for text in (" ", "x" * 12001, "bad\x00"):
            with self.assertRaises(ValueError):
                reader.preview("reader", text)
