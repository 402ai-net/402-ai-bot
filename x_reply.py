#!/usr/bin/env python3
"""
Reply to an X/Twitter tweet.

Usage:
    python x_reply.py "tweet_id" "reply text"
"""

import json
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Try multiple .env locations
for env_path in [Path(".env"), Path.home() / ".marketing-bot" / ".env"]:
    if env_path.exists():
        load_dotenv(env_path, override=True)
        break
else:
    load_dotenv(override=True)

API_KEY = os.getenv("X_API_KEY")
API_SECRET = os.getenv("X_API_SECRET")
ACCESS_TOKEN = os.getenv("X_API_ACCESS_TOKEN")
ACCESS_TOKEN_SECRET = os.getenv("X_API_ACCESS_TOKEN_SECRET")


def reply(tweet_id, text):
    import tweepy

    if not all([API_KEY, API_SECRET, ACCESS_TOKEN, ACCESS_TOKEN_SECRET]):
        print(json.dumps({"error": "X API credentials must be set (X_API_KEY, X_API_SECRET, X_API_ACCESS_TOKEN, X_API_ACCESS_TOKEN_SECRET)"}))
        sys.exit(1)

    client = tweepy.Client(
        consumer_key=API_KEY,
        consumer_secret=API_SECRET,
        access_token=ACCESS_TOKEN,
        access_token_secret=ACCESS_TOKEN_SECRET,
    )

    response = client.create_tweet(
        text=text,
        in_reply_to_tweet_id=tweet_id,
    )

    print(json.dumps({
        "ok": True,
        "platform": "x",
        "type": "reply",
        "parent_tweet_id": tweet_id,
        "reply_tweet_id": str(response.data["id"]),
        "text_length": len(text),
    }))


def main():
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Usage: x_reply.py <tweet_id> <text>"}))
        sys.exit(1)

    tweet_id = sys.argv[1]
    text = sys.argv[2]

    if len(text) > 280:
        print(json.dumps({"error": f"Text too long: {len(text)} chars (max 280)"}))
        sys.exit(1)

    reply(tweet_id, text)


if __name__ == "__main__":
    main()
