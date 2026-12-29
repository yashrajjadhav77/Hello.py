"""Swap orion.server.desktop_control for a fake in a test."""

import sys

import pytest

import orion.server


def fake_desktop_control(monkeypatch: pytest.MonkeyPatch, fake: object) -> None:
    """Install `fake` as orion.server.desktop_control (None: it can't be imported).

    sys.modules alone isn't enough: once the real module has been imported (it
    imports fine on Windows), `from orion.server import desktop_control` returns
    the package attribute, and the test drives the real desktop."""
    monkeypatch.setitem(sys.modules, "orion.server.desktop_control", fake)
    if fake is None:
        monkeypatch.delattr(orion.server, "desktop_control", raising=False)
    else:
        monkeypatch.setattr(orion.server, "desktop_control", fake, raising=False)
