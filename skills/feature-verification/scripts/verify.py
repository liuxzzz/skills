"""Read-only local checks. JSON checks validate supplied observations, never grant permission."""

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path


def need(ok, message):
    if not ok:
        raise ValueError(message)


def call(*cmd):
    return (
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
        .stdout.decode()
        .strip()
    )


def timestamp(s):
    m = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})", s)
    need(m, "bad time " + s)
    h, m, s, ms = map(int, m.groups())
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def subtitles(path, seconds, edge):
    rows = re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip())
    prev = 0
    gaps = []
    for k, row in enumerate(rows, 1):
        number, span, words = row.split("\n", 2)
        start, end = map(timestamp, span.split(" --> "))
        need(
            number == str(k)
            and words.strip()
            and prev <= start < end <= seconds * 1000 + 100,
            f"invalid SRT cue {k}",
        )
        if k == 1:
            need(start <= edge * 1000, "late start, inspect lead-in")
        if start - prev > 10000:
            gaps.append(prev / 1000)
        prev = end
    need(seconds * 1000 - prev <= edge * 1000, "early end, inspect tail")
    return {"cues": len(rows), "last": prev / 1000, "inspect_gaps_after": gaps}


def media(a):
    def probe(f):
        return json.loads(
            call(
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=duration,codec_name,channels,sample_rate",
                "-of",
                "json",
                f,
            )
        )["streams"][0]

    orig, out = probe(a.source), probe(a.audio)
    dur = float(orig["duration"])
    need(
        math.isfinite(dur) and dur > 0 and abs(float(out["duration"]) - dur) <= 0.25,
        "duration mismatch",
    )

    def digest(f):
        return call(
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-i",
            f,
            "-map",
            "0:a:0",
            "-c:a",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        )

    if a.copy:
        need(
            all(orig[k] == out[k] for k in ("channels", "sample_rate", "codec_name"))
            and digest(a.source) == digest(a.audio),
            "audio packets differ",
        )
    return {
        "duration": dur,
        "copy_checked": a.copy,
        "subtitles": {p: subtitles(p, dur, a.edge) for p in a.srt},
    }


def remote(a):
    def git(*c):
        return call("git", "-C", a.repo, *c)

    need(
        not a.remote.startswith("-") and a.remote in git("remote").splitlines(),
        "unknown remote",
    )
    ref = "refs/heads/" + a.branch
    git("check-ref-format", ref)
    sha = git("rev-parse", "--verify", "--end-of-options", a.commit + "^{commit}")
    head = git("ls-remote", "--exit-code", "--refs", a.remote, ref).split()[0]
    if sha != head:
        git("merge-base", "--is-ancestor", sha, head)
    return {"contains": sha, "head": head, "branch": a.branch}


def asset(a):
    h = Path(a.headers).read_text().strip().split("\n\n")[-1]
    need(re.match(r"HTTP/\S+ 200\b", h), "not HTTP 200")
    mime = re.search(r"(?im)^content-type:\s*([^;\s]+)", h)
    allowed = {
        "js": ["application/javascript", "text/javascript", "application/x-javascript"],
        "css": ["text/css"],
    }
    need(mime and mime[1].lower() in allowed[a.kind], "unexpected MIME")
    with open(a.body, "rb") as f:
        prefix = f.read(1024).lstrip(b"\xef\xbb\xbf \r\n\t")
    need(prefix and not prefix.startswith(b"<"), "empty or HTML response")
    return {"mime": mime[1]}


def evidence(p, o):
    need(
        all(
            isinstance(p[k], str) and p[k].strip() and p[k] == o[k]
            for k in ("run", "target", "version")
        ),
        "wrong run, version or target",
    )
    checks = p["checks"]
    need(isinstance(checks, dict) and checks, "empty checks")
    for kind, goal in checks.items():
        x = o["checks"][kind]
        if kind == "write":
            need(
                x["source"] == "live" and x["id"] and x["id"] == x["read_id"],
                "mock or wrong record",
            )
            need(
                isinstance(goal, dict)
                and goal
                and x["before"] != goal
                and x["readback"] == goal,
                "write not observed",
            )
            need(x["restored"] == x["before"], "cleanup not verified")
        elif kind == "ui":
            need(
                goal is not None
                and x["source"] == "browser"
                and x["action"]
                and x["before"] != goal
                and x["after"] == goal
                and x["errors"] == [],
                "UI transition failed",
            )
        elif kind == "job":
            need(
                isinstance(x["states"], list)
                and x["states"]
                and type(x["submits"]) is int
                and type(x["polls_after_terminal"]) is int
                and goal["terminal"] not in x["states"][:-1]
                and x["id"]
                and x["id"] == x["result_id"]
                and x["submits"] == 1
                and x["states"][-1] == goal["terminal"]
                and x["polls_after_terminal"] == 0,
                "job lifecycle failed",
            )
            need(
                x["outcome"] == goal["outcome"] and x["source"] == goal["source"],
                "wrong result or provider",
            )
        elif kind == "release":
            need(
                re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", p["version"])
                and goal == x["environment"]
                and x["artifact_revision"] == p["version"]
                and x["smoke"] == "passed",
                "release not observed",
            )
        elif kind == "facts":
            need(
                isinstance(goal, list)
                and goal
                and len(goal) == len(set(goal))
                and set(goal) == set(x.keys())
                and all(isinstance(v, str) and v.strip() for v in x.values()),
                "missing evidence reference",
            )
        else:
            raise ValueError("unknown check " + kind)
    return {"consistent": list(checks), "run": p["run"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)
    for name, fields in [
        ("media", "source audio"),
        ("remote", "repo remote branch commit"),
        ("asset", "kind headers body"),
        ("evidence", "plan observed"),
    ]:
        c = sub.add_parser(name)
        for f in fields.split():
            c.add_argument(f)
        if name == "media":
            c.add_argument("--copy", action="store_true")
            c.add_argument("--srt", nargs="+", default=[])
            c.add_argument("--edge", type=float, default=3)
    a = parser.parse_args()
    try:
        if a.mode == "evidence":
            result = evidence(
                *(json.loads(Path(f).read_text()) for f in (a.plan, a.observed))
            )
        else:
            result = {"media": media, "remote": remote, "asset": asset}[a.mode](a)
        print(json.dumps(result, ensure_ascii=False))
    except (
        OSError,
        ValueError,
        TypeError,
        LookupError,
        AttributeError,
        subprocess.SubprocessError,
    ) as e:
        print(
            json.dumps(
                {
                    "failed": a.mode,
                    "reason": (
                        "subprocess failed or timed out"
                        if isinstance(e, subprocess.SubprocessError)
                        else str(e)
                    ),
                },
                ensure_ascii=False,
            )
        )
        sys.exit(1)
