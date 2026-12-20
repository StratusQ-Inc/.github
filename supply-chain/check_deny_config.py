#!/usr/bin/env python3
"""Validate a repo's deny.toml before the supply-chain checks run.

Fails when the file is missing, cannot be parsed, or when an advisory exception in
[advisories].ignore has no reason. Prints the ignored advisory IDs (RUSTSEC-... and GHSA-...),
space-separated, so cargo audit can accept the same exceptions as cargo deny.

Usage: check_deny_config.py [path/to/deny.toml]
Exit codes: 0 valid, 1 invalid. Errors go to stderr as GitHub Actions ::error:: annotations.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

ADVISORY_ID = re.compile(r"^(RUSTSEC-\d{4}-\d{4}|GHSA(-[0-9a-z]{4}){3})$")


def check(path: Path) -> tuple[list[str], list[str]]:
    """Return (errors, advisory ids to ignore) for the deny.toml at path."""
    if not path.is_file():
        return ["deny.toml not found"], []
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as err:
        return [f"deny.toml is not valid TOML: {err}"], []

    errors: list[str] = []
    ignored: list[str] = []
    entries = config.get("advisories", {}).get("ignore", [])
    if not isinstance(entries, list):
        return ["[advisories].ignore must be a list"], []
    for entry in entries:
        if isinstance(entry, str):
            name, reason = entry, ""
        elif isinstance(entry, dict):
            name = str(entry.get("id") or entry.get("crate") or "<unnamed>")
            reason = str(entry.get("reason") or "")
        else:
            errors.append(f"advisory exception {entry!r} must be a string or a table")
            continue
        if not reason.strip():
            errors.append(f"advisory exception {name} needs a reason")
        elif ADVISORY_ID.match(name):
            ignored.append(name)
    return errors, ignored


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else Path("deny.toml")
    errors, ignored = check(path)
    for error in errors:
        print(f"::error file={path}::{error}", file=sys.stderr)
    if errors:
        return 1
    print(" ".join(ignored))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
