from __future__ import annotations

import auto_reply_bot as bot


def _post(**kwargs):
    base = {
        "id": "p1",
        "text": "Looking for OpenAI API without account and no credit card?",
        "author_handle": "alice",
        "author_display_name": "alice",
        "created_at": "2026-03-04T00:00:00Z",
        "like_count": 0,
        "reply_count": 0,
        "follower_count": 10,
        "platform": "bluesky",
    }
    base.update(kwargs)
    return base


def test_rebrand_domain_present():
    assert "402ai.net" in bot.SERVICE_DESCRIPTION
    assert "aiforhire.xyz" not in bot.SERVICE_DESCRIPTION


def test_score_post_rejects_already_replied():
    score, reasons = bot.score_post(_post(), {"p1"})
    assert score == 0
    assert "already replied" in reasons


def test_score_post_rejects_short_posts():
    score, reasons = bot.score_post(_post(text="too short"), set())
    assert score == 0
    assert any("too short" in r for r in reasons)


def test_score_post_accepts_relevant_problem_post():
    score, reasons = bot.score_post(_post(), set())
    assert score > 0
    assert isinstance(reasons, list)
