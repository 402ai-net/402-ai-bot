#!/usr/bin/env python3
"""
Search X/Twitter for recent tweets matching a query.

Usage:
    python x_search.py "query text"
    python x_search.py "query text" 25    # with limit
"""

import json
import sys
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

# Try multiple .env locations
for env_path in [Path(".env"), Path.home() / ".marketing-bot" / ".env"]:
    if env_path.exists():
        load_dotenv(env_path, override=True)
        break
else:
    load_dotenv(override=True)

BEARER_TOKEN = os.getenv("X_API_BEAR")


def search(query, max_results=25):
    import tweepy

    if not BEARER_TOKEN:
        print(json.dumps({"error": "X_API_BEAR must be set"}))
        sys.exit(1)

    client = tweepy.Client(bearer_token=BEARER_TOKEN)

    # Search recent tweets (last 7 days), but we only care about last 24h
    # Request tweet fields and user/public metrics
    response = client.search_recent_tweets(
        query=query + " -is:retweet -is:reply",
        max_results=min(max_results, 100),
        tweet_fields=["created_at", "public_metrics", "author_id", "conversation_id"],
        user_fields=["username", "name", "public_metrics"],
        expansions=["author_id"],
    )

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    # Build author lookup from includes
    authors = {}
    if response.includes and "users" in response.includes:
        for user in response.includes["users"]:
            authors[user.id] = {
                "handle": user.username,
                "display_name": user.name,
                "follower_count": user.public_metrics.get("followers_count", 0) if user.public_metrics else 0,
            }

    results = []
    if not response.data:
        print(json.dumps({"query": query, "result_count": 0, "results": []}))
        return

    for tweet in response.data:
        created_at = tweet.created_at
        if created_at and created_at < cutoff:
            continue

        author = authors.get(tweet.author_id, {})
        metrics = tweet.public_metrics or {}

        results.append({
            "id": str(tweet.id),
            "text": tweet.text,
            "author_handle": author.get("handle", "unknown"),
            "author_display_name": author.get("display_name", "unknown"),
            "follower_count": author.get("follower_count", 0),
            "created_at": str(created_at) if created_at else None,
            "like_count": metrics.get("like_count", 0),
            "reply_count": metrics.get("reply_count", 0),
            "retweet_count": metrics.get("retweet_count", 0),
            "conversation_id": str(tweet.conversation_id) if tweet.conversation_id else None,
        })

    print(json.dumps({
        "query": query,
        "result_count": len(results),
        "results": results,
    }, indent=2))


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: x_search.py <query> [max_results]"}))
        sys.exit(1)

    query = sys.argv[1]
    max_results = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    search(query, max_results)


if __name__ == "__main__":
    main()
