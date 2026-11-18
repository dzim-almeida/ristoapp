#!/usr/bin/env python3
"""Rotate the CHANGELOG.md of each docs module: keep the newest entries, archive the rest.

The skill `doc` reads only the recent entries of a CHANGELOG, so a file that keeps growing just
costs reading time. Entries are `## ` sections, newest first. Older ones move to
`docs/<module>/archive/CHANGELOG.md` (newest first as well), and the CHANGELOG gets a pointer.

Only modules above ``MAX_CHANGELOG_LINES`` rotate (the limit of ``check_harness.py``), unless
``--all`` is given. Idempotent: running it twice changes nothing the second time.

Usage:
    python3 .agent/tools/rotate_changelogs.py              rotate what is over the limit
    python3 .agent/tools/rotate_changelogs.py --dry-run    show what would move
    python3 .agent/tools/rotate_changelogs.py --keep 8 --all
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from check_harness import MAX_CHANGELOG_LINES, ROOT

DEFAULT_KEEP = 10
LINK = re.compile(r"(\]\()([^)\s]+)(\))")
POINTER = re.compile(r"^> Entradas anteriores a .*archive/CHANGELOG\.md.*\n?", re.M)
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Parsed:
    preface: str
    entries: list[str]


def parse(text: str) -> Parsed:
    """Split a changelog into the text before the first `## ` and its `## ` entries."""
    preface: list[str] = []
    entries: list[list[str]] = []
    fenced = False
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            entries.append([line])
        elif entries:
            entries[-1].append(line)
        else:
            preface.append(line)
    return Parsed("".join(preface), ["".join(entry) for entry in entries])


def entry_date(entry: str) -> str:
    match = re.match(r"## (\d{4}-\d{2}-\d{2})", entry)
    return match.group(1) if match else "?"


def deepen_links(text: str) -> str:
    """Rebase the relative links of entries that move one folder down (docs/m/ -> docs/m/archive/).

    URLs, anchors, absolute paths and links inside code fences are left alone."""

    def fix(match: re.Match) -> str:
        target = match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("#", "/", "{{")):
            return match.group(0)
        return match.group(1) + "../" + target.removeprefix("./") + match.group(3)

    out, fenced = [], False
    for line in text.splitlines(keepends=True):
        if FENCE.match(line):
            fenced = not fenced
            out.append(line)
        else:
            out.append(line if fenced else LINK.sub(fix, line))
    return "".join(out)


def ensure_trailing_blank(text: str) -> str:
    return text if text.endswith("\n\n") else text.rstrip("\n") + "\n\n"


def rotate(changelog: Path, keep: int) -> tuple[int, int] | None:
    """Rotate one CHANGELOG. Returns (moved, kept) or None when there is nothing to move."""
    parsed = parse(changelog.read_text(encoding="utf-8"))
    if len(parsed.entries) <= keep:
        return None
    kept, moved = parsed.entries[:keep], parsed.entries[keep:]

    archive = changelog.parent / "archive" / "CHANGELOG.md"
    module = changelog.parent.name
    if archive.exists():
        old = parse(archive.read_text(encoding="utf-8"))
        archive_preface, archive_entries = old.preface, old.entries
    else:
        archive_preface = (
            f"# {module} — Histórico de alterações (arquivo)\n\n"
            "Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por "
            "`.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.\n\n"
        )
        archive_entries = []
    archive.parent.mkdir(exist_ok=True)
    moved = [deepen_links(entry) for entry in moved]
    archive.write_text(ensure_trailing_blank(archive_preface) + "".join(moved + archive_entries), encoding="utf-8")

    preface = POINTER.sub("", parsed.preface).rstrip("\n") + "\n\n"
    pointer = f"> Entradas anteriores a {entry_date(kept[-1])}: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).\n\n"
    changelog.write_text(preface + pointer + "".join(kept), encoding="utf-8")
    return len(moved), len(kept)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rotate docs module changelogs.")
    parser.add_argument("--keep", type=int, default=DEFAULT_KEEP, help=f"entries to keep (default {DEFAULT_KEEP})")
    parser.add_argument("--all", action="store_true", help="rotate every module, not only those over the limit")
    parser.add_argument("--dry-run", action="store_true", help="show what would move, change nothing")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    if args.keep < 1:
        parser.error("--keep must be at least 1")

    docs = args.root / ".agent" / "docs"
    rotated = 0
    for changelog in sorted(docs.glob("*/CHANGELOG.md")):
        lines = len(changelog.read_text(encoding="utf-8").splitlines())
        if not args.all and lines <= MAX_CHANGELOG_LINES:
            continue
        name = changelog.parent.name
        if args.dry_run:
            parsed = parse(changelog.read_text(encoding="utf-8"))
            move = max(0, len(parsed.entries) - args.keep)
            print(f"{name}: {lines} lines, {len(parsed.entries)} entries -> would move {move}, keep {min(args.keep, len(parsed.entries))}")
            continue
        result = rotate(changelog, args.keep)
        if result:
            rotated += 1
            print(f"{name}: moved {result[0]} entries to archive/CHANGELOG.md, kept {result[1]}")
    if not args.dry_run:
        print(f"{rotated} changelog(s) rotated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
