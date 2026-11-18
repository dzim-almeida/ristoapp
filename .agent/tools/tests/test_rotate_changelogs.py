"""Tests of `.agent/tools/rotate_changelogs.py`: it moves history, so nothing may be lost."""

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import rotate_changelogs as rc  # noqa: E402


def entry(day: int, body: str = "- did something") -> str:
    return f"## 2026-11-{day:02d} — Entry {day}\n**Módulos afetados:** x\n{body}\n\n"


def changelog_text(days: list[int]) -> str:
    """Newest first, as the real files are."""
    return "# M — Histórico de alterações\n\n" + "".join(entry(d) for d in sorted(days, reverse=True))


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    module = tmp_path / ".agent" / "docs" / "m"
    module.mkdir(parents=True)
    return module


def titles(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]


def test_parse_splits_the_preface_from_the_entries_and_ignores_headings_in_code_fences():
    text = "# T\n\nintro\n\n## 2026-11-02 — B\n```\n## not an entry\n```\n\n## 2026-11-01 — A\nx\n"

    parsed = rc.parse(text)

    assert parsed.preface == "# T\n\nintro\n\n"
    assert len(parsed.entries) == 2
    assert "## not an entry" in parsed.entries[0]
    assert "".join([parsed.preface, *parsed.entries]) == text  # lossless


def test_rotate_keeps_the_newest_entries_and_archives_the_rest_newest_first(docs):
    changelog = docs / "CHANGELOG.md"
    changelog.write_text(changelog_text(list(range(1, 13))), encoding="utf-8")  # 12 entries

    assert rc.rotate(changelog, keep=5) == (7, 5)

    assert [t[:13] for t in titles(changelog)] == [f"## 2026-11-{d:02d}" for d in (12, 11, 10, 9, 8)]
    assert [t[:13] for t in titles(docs / "archive" / "CHANGELOG.md")] == [f"## 2026-11-{d:02d}" for d in (7, 6, 5, 4, 3, 2, 1)]
    assert "> Entradas anteriores a 2026-11-08: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md)." in changelog.read_text(encoding="utf-8")


def test_rotate_loses_no_entry_and_alters_no_entry_text(docs):
    original = changelog_text(list(range(1, 13)))
    changelog = docs / "CHANGELOG.md"
    changelog.write_text(original, encoding="utf-8")

    rc.rotate(changelog, keep=4)

    before = rc.parse(original).entries
    after = rc.parse(changelog.read_text(encoding="utf-8")).entries + rc.parse((docs / "archive" / "CHANGELOG.md").read_text(encoding="utf-8")).entries
    assert after == before


def test_rotate_is_idempotent_and_does_nothing_when_there_is_nothing_to_move(docs):
    changelog = docs / "CHANGELOG.md"
    changelog.write_text(changelog_text(list(range(1, 8))), encoding="utf-8")
    assert rc.rotate(changelog, keep=3) is not None
    snapshot = (changelog.read_text(encoding="utf-8"), (docs / "archive" / "CHANGELOG.md").read_text(encoding="utf-8"))

    assert rc.rotate(changelog, keep=3) is None

    assert (changelog.read_text(encoding="utf-8"), (docs / "archive" / "CHANGELOG.md").read_text(encoding="utf-8")) == snapshot


def test_a_second_rotation_puts_the_newly_archived_entries_above_the_old_ones_with_one_pointer(docs):
    changelog = docs / "CHANGELOG.md"
    changelog.write_text(changelog_text(list(range(1, 8))), encoding="utf-8")
    rc.rotate(changelog, keep=3)  # keeps 7,6,5; archives 4..1
    changelog.write_text(
        changelog.read_text(encoding="utf-8").replace("## 2026-11-07", entry(9) + entry(8) + "## 2026-11-07", 1),
        encoding="utf-8",
    )  # two new entries on top: 9,8,7,6,5

    assert rc.rotate(changelog, keep=3) == (2, 3)  # keeps 9,8,7; archives 6,5 above 4..1

    assert [t[:13] for t in titles(docs / "archive" / "CHANGELOG.md")] == [f"## 2026-11-{d:02d}" for d in (6, 5, 4, 3, 2, 1)]
    text = changelog.read_text(encoding="utf-8")
    assert sum(line.startswith("> Entradas anteriores") for line in text.splitlines()) == 1
    assert "> Entradas anteriores a 2026-11-07:" in text


def test_main_rotates_only_modules_over_the_limit_unless_all_and_dry_run_changes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rc, "MAX_CHANGELOG_LINES", 30)
    small = tmp_path / ".agent/docs/small"
    big = tmp_path / ".agent/docs/big"
    for folder, days in ((small, 3), (big, 14)):
        folder.mkdir(parents=True)
        (folder / "CHANGELOG.md").write_text(changelog_text(list(range(1, days + 1))), encoding="utf-8")
    big_before = (big / "CHANGELOG.md").read_text(encoding="utf-8")

    rc.main(["--root", str(tmp_path), "--keep", "4", "--dry-run"])
    assert (big / "CHANGELOG.md").read_text(encoding="utf-8") == big_before
    assert "big:" in capsys.readouterr().out

    rc.main(["--root", str(tmp_path), "--keep", "4"])
    assert (big / "archive" / "CHANGELOG.md").exists()
    assert not (small / "archive").exists()

    rc.main(["--root", str(tmp_path), "--keep", "2", "--all"])
    assert (small / "archive" / "CHANGELOG.md").exists()


def test_deepen_links_rebases_relative_links_and_leaves_everything_else_alone():
    text = (
        "[a](x.md) [b](./y.md) [c](../z.md#sec) [d](https://e.com/f.md) [e](#top) [f](/abs.md)\n"
        "```\n[in fence](keep.md)\n```\n"
    )

    assert rc.deepen_links(text) == (
        "[a](../x.md) [b](../y.md) [c](../../z.md#sec) [d](https://e.com/f.md) [e](#top) [f](/abs.md)\n"
        "```\n[in fence](keep.md)\n```\n"
    )


def test_rotate_rebases_the_links_of_archived_entries_only(docs):
    body = "- see [spec](../../specs/m/S.md)"
    text = "# M\n\n" + entry(3, body) + entry(2, body) + entry(1, body)
    changelog = docs / "CHANGELOG.md"
    changelog.write_text(text, encoding="utf-8")

    rc.rotate(changelog, keep=1)

    assert "](../../specs/m/S.md)" in changelog.read_text(encoding="utf-8")  # kept entry untouched
    archived = (docs / "archive" / "CHANGELOG.md").read_text(encoding="utf-8")
    assert archived.count("](../../../specs/m/S.md)") == 2  # moved entries rebased
    assert "](../CHANGELOG.md)" in archived  # the archive's own pointer back is correct
