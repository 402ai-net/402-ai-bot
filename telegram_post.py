#!/usr/bin/env python3
"""
Post to the @aiforhire Telegram channel.

Usage:
    python telegram_post.py "Your message text here"

Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID in .env.
TELEGRAM_CHANNEL_ID should be the channel username (e.g., @aiforhire) or numeric ID.
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

for env_path in [Path(".env"), Path.home() / ".marketing-bot" / ".env"]:
    if env_path.exists():
        load_dotenv(env_path)
        break
else:
    load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "@aiforhire")


def post(text):
    if not BOT_TOKEN:
        print(json.dumps({"error": "TELEGRAM_BOT_TOKEN must be set in .env"}))
        sys.exit(1)

    resp = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={
            "chat_id": CHANNEL_ID,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False,
        },
        timeout=15,
    )
    data = resp.json()

    if data.get("ok"):
        msg = data["result"]
        print(json.dumps({
            "ok": True,
            "platform": "telegram",
            "message_id": msg["message_id"],
            "chat_id": str(msg["chat"]["id"]),
            "text_length": len(text),
        }))
    else:
        print(json.dumps({
            "error": data.get("description", "Unknown Telegram API error"),
            "error_code": data.get("error_code"),
        }))
        sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: telegram_post.py <text>"}))
        sys.exit(1)

    text = sys.argv[1]
    if len(text) > 4096:
        print(json.dumps({"error": f"Text too long: {len(text)} chars (max 4096)"}))
        sys.exit(1)

    post(text)


if __name__ == "__main__":
    main()
