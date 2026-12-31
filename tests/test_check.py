"""Run from the repository root with python3 -m unittest discover -s tests."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from skills.supplement.scripts import check

SCRIPT = Path(check.__file__)


def run_cli(*args, draft=b"one two three four five six"):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=draft,
                          capture_output=True, timeout=5)


class Checks(unittest.TestCase):
    def test_english(self):
        self.assertEqual(check.tokens("I’m re‑reading Cafe\u0301—again."),
                         ["i'm", "re-reading", "café", "again"])

    def test_exact_limit(self):
        self.assertEqual(check.check("word " * 150, 150, "words")["remaining"], 0)

    def test_count_includes_whitespace(self):
        self.assertEqual(check.check("A B\r\n", 4, "characters")["remaining"], -1)

    def test_chinese_characters(self):
        r = run_cli("--limit", "6", "--unit", "characters", draft="我搬走桌子。".encode())
        self.assertEqual(json.loads(r.stdout)["counts"], dict(characters=6, words=None))
        self.assertEqual(json.loads(r.stdout)["remaining"], 0)

    def test_mixed_text_does_not_produce_a_false_word_count(self):
        r = run_cli("--limit", "150", draft="我的 story".encode())
        self.assertEqual(r.returncode, 2)
        self.assertIn(b"--unit characters", r.stderr)
        self.assertNotIn("我的".encode(), r.stderr)

    def test_overlap_requires_supported_input(self):
        with self.assertRaises(check.UnsupportedWordCount):
            check.check("a b c d e", 20, "characters", ["我搬走桌子。"])

    def test_marks(self):
        r = check.check("a: b；c; d：", 10, "words")
        self.assertEqual([p["position"] for p in r["punctuation"]], [2, 5, 7, 10])
        self.assertEqual(r["overlap"], [])

    def test_four_words_do_not_match(self):
        self.assertFalse(check.shared_ranges(check.tokens("one two three four five"),
                                             "one two three four six", set()))

    def test_long_run(self):
        words = check.tokens("Here, I'm buying a red hat again today.")
        runs = check.shared_ranges(words, "Yes. Yes. I’M buying a red hat, again!", set())
        self.assertEqual(runs, [dict(start=2, end=7, sample_start=3, in_prior=False)])

    def test_prior_does_not_excuse_new_tail(self):
        text = "a b c d e f g"
        result = check.check(text, 9, "words", [text], ["a b c d e"])
        self.assertEqual(result["overlap"][0]["runs"], [
            dict(start=1, end=5, sample_start=1, in_prior=True),
            dict(start=2, end=7, sample_start=2, in_prior=False)])

    def test_no_cross_file_matches(self):
        r = check.check("a b c d e", 9, "words", ["a b", "c d e", "a b c d e"],
                        ["a b c", "d e"])
        self.assertEqual([len(x["runs"]) for x in r["overlap"]], [0, 0, 1])
        self.assertFalse(r["overlap"][2]["runs"][0]["in_prior"])

    def test_disjoint_example_passages(self):
        words = check.tokens("a b c d e f")
        runs = check.shared_ranges(words, "a b c d e gap b c d e f", set())
        self.assertEqual([(x["start"], x["end"]) for x in runs], [(1, 5), (2, 6)])

    def test_cli_result_and_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, "private file.txt")
            f.write_text("one two three four five", encoding="utf-8")
            r = run_cli("--limit", "5", "--sample", f, "--prior", f)
            self.assertEqual(r.returncode, 0)
            data = json.loads(r.stdout)
            self.assertEqual(data["remaining"], -1)
            self.assertTrue(data["overlap"][0]["runs"][0]["in_prior"])
            self.assertNotIn(b"private file", r.stdout + r.stderr)
            self.assertNotIn(b"one two", r.stdout + r.stderr)

    def test_cli_rejects_bad_data(self):
        for raw in [b"", b"   ", b"bad\xff"]:
            self.assertEqual(run_cli("--limit", "1", draft=raw).returncode, 2)
        self.assertEqual(run_cli("--limit", "0").returncode, 2)
        r = run_cli("--limit", "5", "--sample", "missing-private-path.txt")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"missing-private-path", r.stderr)


if __name__ == "__main__":
    unittest.main()
