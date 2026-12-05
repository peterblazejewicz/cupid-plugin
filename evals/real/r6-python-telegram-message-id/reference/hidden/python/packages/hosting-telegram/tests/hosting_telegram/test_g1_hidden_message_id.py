# Copyright (c) Microsoft. All rights reserved.

"""G1 hidden acceptance test: telegram_message_id."""

from __future__ import annotations

from agent_framework_hosting_telegram import telegram_message_id


def test_g1_hidden_message() -> None:
    assert telegram_message_id({"update_id": 1, "message": {"message_id": 11, "chat": {"id": 5}}}) == 11


def test_g1_hidden_edited_message() -> None:
    assert telegram_message_id({"update_id": 1, "edited_message": {"message_id": 12, "chat": {"id": 5}}}) == 12


def test_g1_hidden_callback_query_message() -> None:
    update = {"update_id": 1, "callback_query": {"id": "q", "message": {"message_id": 13, "chat": {"id": 5}}}}
    assert telegram_message_id(update) == 13


def test_g1_hidden_unsupported_update() -> None:
    assert telegram_message_id({"update_id": 1}) is None
