"""Settings 03: registry of the notification sources in the core."""

from src.core.notifications import notification_sources, register_notification_source


class _Source:
    def __init__(self, name: str) -> None:
        self.name = name

    async def sweep(self, session, company_id, now):
        return []


def test_sources_are_returned_in_registration_order(clean_notification_sources):
    """Settings 03 · case 1."""
    first, second = _Source("lots"), _Source("other")

    register_notification_source(first)
    register_notification_source(second)

    assert notification_sources() == (first, second)


def test_registry_starts_empty_in_each_test(clean_notification_sources):
    """Settings 03 · case 2: the fixture cleared what the previous test registered."""
    assert notification_sources() == ()
