"""The application never switches the ledger triggers off (Transactions decision 7.1)."""

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "src"


def test_no_source_file_disables_a_trigger():
    """Transactions 01 · case 09: only the migration of decision 7.1 may do it."""
    offenders = [
        str(path.relative_to(SRC))
        for path in SRC.rglob("*.py")
        if re.search(r"disable\s+trigger", path.read_text(encoding="utf-8"), re.IGNORECASE)
    ]

    assert SRC.is_dir()
    assert offenders == []
