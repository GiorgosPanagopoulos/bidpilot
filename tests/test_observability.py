from __future__ import annotations

from unittest.mock import patch

from app.core import observability
from app.core.settings import settings


def test_sentry_off_without_dsn() -> None:
    with patch.object(settings, "sentry_dsn", ""), patch("sentry_sdk.init") as init:
        assert observability.init_sentry() is False
    init.assert_not_called()


def test_sentry_on_with_dsn_and_no_sensitive_data() -> None:
    dsn = "https://key@o1.ingest.de.sentry.io/1"
    with (
        patch.object(settings, "sentry_dsn", dsn),
        patch.object(settings, "environment", "production"),
        patch("sentry_sdk.init") as init,
    ):
        assert observability.init_sentry() is True
    kwargs = init.call_args.kwargs
    assert kwargs["dsn"] == dsn
    assert kwargs["environment"] == "production"
    assert "traces_sample_rate" not in kwargs
    dc = kwargs["data_collection"]
    assert dc["user_info"] is False
    assert dc["http_bodies"] == []
    assert dc["stack_frame_variables"] is False
    assert dc["gen_ai"] == {"inputs": False, "outputs": False}
