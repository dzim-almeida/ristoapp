import logging
from pathlib import Path

from src.core.logging import setup_logging


def test_team_events_go_to_their_own_log():
    """Team 01 pending item: team_member_* (info) reached no handler before."""
    setup_logging()
    logger = logging.getLogger("src.modules.team")

    files = [Path(h.baseFilename).name for h in logger.handlers if isinstance(h, logging.FileHandler)]
    assert files == ["team.log"]
    assert logger.level == logging.INFO
    # Like auth: its own file and the console, without repeating in the root handlers
    assert logger.propagate is False
