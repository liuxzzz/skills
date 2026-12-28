import json
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from verify import asset, evidence, remote, subtitles


class Tests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "references"
        self.p, self.o = [
            json.loads((root / f).read_text()) for f in ["plan.json", "observed.json"]
        ]

    def test_positive(self):
        self.assertEqual(len(evidence(self.p, self.o)["consistent"]), 4)

    def test_terminal_reentry(self):
        self.o["checks"]["job"]["states"] = ["succeeded", "running", "succeeded"]
        with self.assertRaises(ValueError):
            evidence(self.p, self.o)

    def test_bool_count(self):
        self.o["checks"]["job"]["submits"] = True
        with self.assertRaises(ValueError):
            evidence(self.p, self.o)

    def test_release(self):
        p = {
            "version": "a" * 40,
            "run": "1",
            "target": "test",
            "checks": {"release": "test"},
        }
        x = {"environment": "test", "artifact_revision": "a" * 40, "smoke": "passed"}
        o = {**p, "checks": {"release": x}}
        evidence(p, o)
        x["artifact_revision"] = "b" * 40
        with self.assertRaises(ValueError):
            evidence(p, o)

    def test_asset(self):
        with tempfile.TemporaryDirectory() as d:
            a = Namespace(headers=Path(d) / "h", body=Path(d) / "b", kind="js")
            a.headers.write_text("HTTP/2 200\nContent-Type: text/javascript")
            a.body.write_text("<!DOCTYPE html>")
            with self.assertRaises(ValueError):
                asset(a)
            a.body.write_text("void 0")
            asset(a)
            a.headers.write_text("HTTP/2 200\nContent-Type: text/html")
            with self.assertRaises(ValueError):
                asset(a)

    def test_subtitles(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s"
            p.write_text("1\n00:00:00,000 --> 00:00:04,000\nwords")
            subtitles(p, 4, 1)
            with self.assertRaises(ValueError):
                subtitles(p, 10, 1)
            p.write_text(p.read_text() + "\n\n2\n00:00:03,000 --> 00:00:04,000\nmore")
            with self.assertRaises(ValueError):
                subtitles(p, 4, 1)

    def test_remote(self):
        with tempfile.TemporaryDirectory() as d:

            def git(*args):
                subprocess.run(
                    [
                        "git",
                        "-C",
                        d,
                        "-c",
                        "user.name=Fixture",
                        "-c",
                        "user.email=example@example.invalid",
                        "-c",
                        "commit.gpgsign=false",
                        "-c",
                        "core.hooksPath=/dev/null",
                        *args,
                    ],
                    check=True,
                    capture_output=True,
                )

            git("init", "-b", "main")
            git("remote", "add", "fixture", d)
            git("commit", "--allow-empty", "-m", "a")
            git("branch", "old")
            git("commit", "--allow-empty", "-m", "b")
            remote(Namespace(repo=d, remote="fixture", branch="main", commit="old"))
            with self.assertRaises(subprocess.CalledProcessError):
                remote(Namespace(repo=d, remote="fixture", branch="old", commit="main"))


def negative(path, value):
    def check(self):
        x = self.o
        *keys, last = path.split(".")
        for k in keys:
            x = x[k]
        x[last] = value
        with self.assertRaises(ValueError):
            evidence(self.p, self.o)

    return check


for path, value in {
    "target": "prod",
    "version": "old",
    "run": "previous",
    "checks.write.source": "mock",
    "checks.write.read_id": "other",
    "checks.write.readback": {},
    "checks.write.restored": None,
    "checks.ui.errors": ["crash"],
    "checks.ui.after": "member",
    "checks.job.submits": 2,
    "checks.job.result_id": "other",
    "checks.job.polls_after_terminal": 1,
    "checks.job.states": ["running"],
    "checks.job.source": "live",
    "checks.facts": {},
}.items():
    setattr(Tests, "test_" + path.replace(".", "_"), negative(path, value))
if __name__ == "__main__":
    unittest.main()
