"""Shared test setup."""

import pytest

from nakoja.pipeline import retry


@pytest.fixture(autouse=True)
def no_backoff_sleep(request, monkeypatch):
    """Keep the suite fast.

    The retries themselves are asserted; only the waiting between them is
    removed. `test_retry_is_configured_on` guards the real defaults.
    """
    if "real_backoff" in request.keywords:
        return
    monkeypatch.setattr(retry, "SLEEP_SECONDS", 0.0)
