"""Test fixtures."""

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    yield


@pytest.fixture(autouse=True)
def no_write_gap(monkeypatch):
    """The fake scale takes writes back to back."""
    monkeypatch.setattr("custom_components.xiaomi_s400.s400.parcel.WRITE_GAP", 0)
