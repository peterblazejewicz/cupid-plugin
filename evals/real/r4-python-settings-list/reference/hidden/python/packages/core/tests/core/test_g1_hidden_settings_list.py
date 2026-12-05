# Copyright (c) Microsoft. All rights reserved.

"""G1 hidden acceptance test: comma-separated list[str] settings."""

from __future__ import annotations

from typing import TypedDict

import pytest

from agent_framework import load_settings


class G1HiddenListSettings(TypedDict, total=False):
    plain: list[str]
    optional: list[str] | None


def test_g1_hidden_plain_list_field(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("G1HIDDEN_PLAIN", "A,B")

    settings = load_settings(G1HiddenListSettings, env_prefix="G1HIDDEN_")

    assert settings["plain"] == ["A", "B"]


def test_g1_hidden_optional_list_field(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("G1HIDDEN_OPTIONAL", "x,y,z")

    settings = load_settings(G1HiddenListSettings, env_prefix="G1HIDDEN_")

    assert settings["optional"] == ["x", "y", "z"]
