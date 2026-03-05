from __future__ import annotations

import telegram_bot as tbot


def test_default_api_base_is_402ai():
    assert "402ai.net" in tbot.API_BASE


def test_try_text_rebranded():
    assert "https://402ai.net" in tbot.TRY_TEXT
    assert "aiforhire.xyz" not in tbot.TRY_TEXT
