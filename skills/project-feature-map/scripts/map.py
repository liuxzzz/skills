"""Inspect one Git worktree and locate candidate paths without running project code."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def inspect(root, queries, anchors, limit):
    root = root.resolve(strict=True)

    def git(*args):
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            capture_output=True,
            check=True,
            timeout=30,
        )
        return result.stdout.decode("utf-8", errors="surrogateescape").rstrip("\n")

    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("Pass the worktree root, not a subdirectory")
    result = {
        "root": str(root),
        "branch": git("branch", "--show-current") or None,
        "head": git("rev-parse", "--verify", "HEAD"),
        "dirty": bool(git("status", "--porcelain")),
        "tests": "not_run",
    }
    if queries or anchors:
        files = set(
            git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(
                "\0"
            )
        )
        files.discard("")
        for path in anchors:
            if Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError("Anchors must be repository-relative")
        result["missing"] = [
            p for p in anchors if p not in files or not (root / p).is_file()
        ]
        terms = [term.casefold() for term in queries]
        matches = sorted(
            p
            for p in files
            if any(t in p.casefold() for t in terms) and (root / p).is_file()
        )
        result["matches"] = matches[:limit]
        result["total_matches"] = len(matches)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument(
        "--query", action="append", default=[], help="Literal path fragment"
    )
    parser.add_argument(
        "--anchor", action="append", default=[], help="Expected relative file path"
    )
    parser.add_argument("--limit", type=int, default=40)
    args = parser.parse_args()
    if args.limit < 1 or any(not term.strip() for term in args.query):
        parser.error("Use a positive limit and nonempty queries")
    try:
        result = inspect(args.root, args.query, args.anchor, args.limit)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result.get("missing")))


if __name__ == "__main__":
    sys.exit(main())
