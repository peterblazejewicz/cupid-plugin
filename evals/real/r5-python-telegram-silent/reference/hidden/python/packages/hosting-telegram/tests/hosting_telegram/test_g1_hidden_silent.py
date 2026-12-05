# Copyright (c) Microsoft. All rights reserved.

"""G1 hidden acceptance test: disable_notification on telegram_from_run."""

from __future__ import annotations

from agent_framework import AgentResponse, Content, Message

from agent_framework_hosting_telegram import telegram_from_run


def _text(text: str) -> AgentResponse[None]:
    return AgentResponse(messages=Message(role="assistant", contents=[Content.from_text(text=text)]))


def _image() -> AgentResponse[None]:
    return AgentResponse(
        messages=Message(
            role="assistant",
            contents=[Content.from_uri(uri="https://example.com/cat.png", media_type="image/png")],
        )
    )


def test_g1_hidden_text_silent() -> None:
    operation = telegram_from_run(_text("hi"), chat_id=1, disable_notification=True)
    assert operation["method"] == "sendMessage"
    assert operation["payload"]["disable_notification"] is True


def test_g1_hidden_photo_silent() -> None:
    operation = telegram_from_run(_image(), chat_id=1, disable_notification=True)
    assert operation["method"] == "sendPhoto"
    assert operation["payload"]["disable_notification"] is True


def test_g1_hidden_default_not_silent() -> None:
    operation = telegram_from_run(_text("hi"), chat_id=1)
    assert operation["payload"].get("disable_notification", False) is False
