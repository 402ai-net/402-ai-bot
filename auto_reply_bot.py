#!/usr/bin/env python3
"""
Autonomous Bluesky + Nostr reply bot for aiforhire.xyz.
Searches for relevant posts, generates tailored replies via OpenRouter LLM,
and posts them.

Designed to run via cron every 4-6 hours.
Cap: 5 replies per day per platform, 2 per run max per platform.
"""

import json
import sys
import os
import random
import logging
import requests
from datetime import datetime, timezone, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MAX_REPLIES_PER_RUN = 2       # per platform
MAX_REPLIES_PER_DAY = 5       # per platform
QUERIES_PER_RUN = 4
MAX_REPLY_COUNT = 5           # skip posts with >= this many replies
MAX_FOLLOWER_COUNT = 50000
MIN_POST_LENGTH = 20          # skip very short posts

BOT_DIR = Path(__file__).resolve().parent
LOG_FILE = BOT_DIR / "auto_reply_bot.log"
STATE_FILE = BOT_DIR / "state.json"

# Load .env — check bot dir, then ~/.marketing-bot, then project .env.secrets
for env_path in [
    BOT_DIR / ".env",
    Path.home() / ".marketing-bot" / ".env",
    BOT_DIR.parent / "alittlebitofmoney" / ".env.secrets",
]:
    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path, override=True)

# Bluesky credentials
BLUESKY_HANDLE = os.getenv("BLUESKY_HANDLE")
BLUESKY_APP_PASSWORD = os.getenv("BLUESKY_APP_PASSWORD")

# Nostr credentials
NOSTR_PRIVATE_KEY = os.getenv("NOSTR_PRIVATE_KEY")
NOSTR_SEARCH_RELAYS = ["wss://relay.nostr.band"]  # NIP-50 search support
NOSTR_PUBLISH_RELAYS = [
    "wss://relay.damus.io",
    "wss://relay.primal.net",
    "wss://nos.lol",
    "wss://relay.nostr.band",
]

# OpenRouter LLM
OPENROUTER_API_KEY = os.getenv("OPEN_ROUTER_API")
OPENROUTER_MODEL = "google/gemini-2.0-flash-lite-001"  # cheap & fast

# Service description for LLM context
SERVICE_DESCRIPTION = """aiforhire.xyz is a pay-per-request proxy for OpenAI APIs (GPT-4o, DALL-E, Whisper, embeddings, TTS) paid via Bitcoin Lightning Network.

Key facts:
- No account signup needed
- No API key management
- No credit card required
- Pay per request via Lightning invoice (L402 protocol)
- Currently 10 sats per API call (promotional price)
- Works great for developers in countries where OpenAI accounts are restricted
- AI agents can pay programmatically without human-managed credentials
- Privacy-preserving: no identity tied to API calls
- URL: https://aiforhire.xyz"""

# Search queries
SEARCH_QUERIES = [
    "OpenAI API no account",
    "pay per request AI",
    "Lightning Network API",
    "API key annoying",
    "AI API micropayments",
    "L402 protocol",
    "Bitcoin AI payment",
    "OpenAI blocked country",
    "ChatGPT not available",
    "AI API without credit card",
    "pay AI bitcoin",
    "OpenAI API alternative",
    "sats API",
    "AI agent payment",
    "GPT API anonymous",
    "API without signup",
]

# Pain-point keywords — post must contain at least one
PAIN_KEYWORDS = [
    "no account", "without account", "without signing up", "without signup",
    "no signup", "no sign up", "don't want to sign up", "don't want account",
    "api key", "api keys", "annoying", "frustrating", "blocked", "banned",
    "not available", "can't access", "cant access", "can't use", "cant use",
    "restricted", "sanctions", "censored", "pay per request", "pay per call",
    "micropayment", "micro payment", "satoshi", "sats", "lightning",
    "bitcoin", "btc", "without credit card", "no credit card",
    "anonymous", "privacy", "private", "no kyc", "permissionless",
    "looking for", "anyone know", "alternative", "any way to",
    "how can i", "how do i", "is there", "wish i could", "wish there was",
    "expensive", "pricing", "cost", "cheaper", "afford",
]

# Question indicators
QUESTION_INDICATORS = [
    "?", "how", "anyone", "looking for", "is there", "does anyone",
    "can i", "can you", "where can", "any way", "wish", "need",
    "want to", "trying to", "help", "recommend", "suggestion",
    "alternative", "know of", "know any",
]

# Skip indicators
SKIP_INDICATORS = [
    "hiring", "job", "salary", "interview", "resume",
    "meme", "lol", "lmao", "rofl", "joke",
    "my product", "we built", "we launched", "i built", "check out my",
    "sponsored", "advertisement", "promo code",
]

# Fallback templates (used when LLM fails)
FALLBACK_TEMPLATES_300 = [
    "You might want to check out aiforhire.xyz \u2014 it's a pay-per-request proxy for OpenAI APIs over Lightning. No account or API key needed, just pay a Lightning invoice per call. Currently 10 sats/call.",
    "There's aiforhire.xyz \u2014 it proxies OpenAI APIs and you pay per request via Bitcoin Lightning. No signup, no credit card, no API key management. Running a 10 sats/call promo currently.",
    "aiforhire.xyz does exactly this \u2014 OpenAI API access paid per request over Lightning. No signup or API key required. It's 10 sats per call right now.",
]

FALLBACK_TEMPLATES_500 = [
    "You might want to check out aiforhire.xyz \u2014 it's a pay-per-request proxy for OpenAI APIs (GPT-4o, DALL-E, Whisper, embeddings, TTS) over the Lightning Network. No account signup, no API key management, no credit card. Just pay a Lightning invoice per call. Currently running a 10 sats/call promo. Works great for developers and AI agents that need permissionless API access.",
    "There's aiforhire.xyz \u2014 it proxies OpenAI APIs and you pay per request via Bitcoin Lightning. No signup, no credit card, no API key management. GPT-4o, DALL-E, Whisper all available. Running a 10 sats per call promo right now. Perfect if you need private, permissionless access to AI APIs.",
    "Worth checking out aiforhire.xyz \u2014 pay-per-request OpenAI API access over Lightning Network. No account needed, no API key, no credit card. Just send your request, pay the Lightning invoice, and get your response. Currently 10 sats per call. Great for developers in regions where OpenAI accounts are restricted.",
]

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("auto_reply_bot")

# ---------------------------------------------------------------------------
# LLM reply generation via OpenRouter
# ---------------------------------------------------------------------------

def generate_reply(post_text, author_handle, platform, max_chars):
    """Generate a tailored reply using OpenRouter LLM."""
    if not OPENROUTER_API_KEY:
        log.warning("No OPEN_ROUTER_API key set, using fallback template")
        return None

    system_prompt = f"""You are a helpful developer who built aiforhire.xyz. You're replying to a social media post where someone has a problem or question that your service can help with.

{SERVICE_DESCRIPTION}

Rules:
- Write a natural, helpful reply that directly addresses what the person said
- Connect their specific problem to how aiforhire.xyz solves it
- Sound like a real developer helping out, NOT a marketer or bot
- Be concise — strict max {max_chars} characters
- Do NOT use hashtags or emojis (except ⚡ for Lightning is ok)
- Do NOT start with "Hey" or "Hi" or greetings
- Always mention the URL aiforhire.xyz
- Always mention the 10 sats per call promo
- Do NOT claim to be the creator or say "I built this" — just recommend it naturally"""

    user_prompt = f"""Platform: {platform}
Author: @{author_handle}
Their post: "{post_text}"

Write a reply (max {max_chars} chars):"""

    try:
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.7,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        reply = data["choices"][0]["message"]["content"].strip()

        # Strip quotes if LLM wrapped it
        if reply.startswith('"') and reply.endswith('"'):
            reply = reply[1:-1]

        # Hard enforce char limit
        if len(reply) > max_chars:
            # Try to cut at last sentence
            truncated = reply[:max_chars]
            last_period = truncated.rfind(".")
            if last_period > max_chars // 2:
                reply = truncated[:last_period + 1]
            else:
                reply = truncated[:max_chars - 3] + "..."

        log.info(f"  LLM generated ({len(reply)} chars): {reply}")
        return reply

    except Exception as e:
        log.error(f"  LLM generation failed: {e}")
        return None

# ---------------------------------------------------------------------------
# State management
# ---------------------------------------------------------------------------

DEFAULT_STATE = {
    "last_broadcast_time": None,
    "last_commit_sha": None,
    "last_bluesky_search_time": None,
    "replied_to_posts": [],
    "replied_to_nostr": [],
    "replies_today": 0,
    "replies_today_date": None,
    "nostr_replies_today": 0,
    "nostr_replies_today_date": None,
    "post_history": [],
}


def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            state = json.load(f)
        for k, v in DEFAULT_STATE.items():
            if k not in state:
                state[k] = v
        return state
    return dict(DEFAULT_STATE)


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def replies_remaining_today(state, platform):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key_map = {
        "bluesky": ("replies_today_date", "replies_today"),
        "nostr": ("nostr_replies_today_date", "nostr_replies_today"),
    }
    date_key, count_key = key_map[platform]
    if state.get(date_key) != today:
        return MAX_REPLIES_PER_DAY
    return max(0, MAX_REPLIES_PER_DAY - state.get(count_key, 0))


def record_reply_state(state, platform, post_id, reply_text, reply_type="reply"):
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")

    list_map = {
        "bluesky": "replied_to_posts",
        "nostr": "replied_to_nostr",
    }
    date_map = {
        "bluesky": "replies_today_date",
        "nostr": "nostr_replies_today_date",
    }
    count_map = {
        "bluesky": "replies_today",
        "nostr": "nostr_replies_today",
    }

    list_key = list_map[platform]
    state[list_key].append(post_id)
    state[list_key] = state[list_key][-500:]

    date_key = date_map[platform]
    count_key = count_map[platform]
    if state.get(date_key) != today:
        state[count_key] = 1
        state[date_key] = today
    else:
        state[count_key] = state.get(count_key, 0) + 1

    if platform == "bluesky":
        state["last_bluesky_search_time"] = now.isoformat()

    state["post_history"].append({
        "time": now.isoformat(),
        "type": f"auto_{reply_type}_{platform}",
        "content_preview": reply_text[:200],
    })
    state["post_history"] = state["post_history"][-50:]
    save_state(state)

# ---------------------------------------------------------------------------
# Bluesky client
# ---------------------------------------------------------------------------

_bsky_client = None


def get_bsky_client():
    global _bsky_client
    if _bsky_client is None:
        from atproto import Client
        _bsky_client = Client()
        _bsky_client.login(BLUESKY_HANDLE, BLUESKY_APP_PASSWORD)
    return _bsky_client


def bsky_search(query, limit=15):
    client = get_bsky_client()
    response = client.app.bsky.feed.search_posts(
        params={"q": query, "limit": limit, "sort": "latest"}
    )

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    results = []

    for post in response.posts:
        created = post.record.created_at
        if isinstance(created, str):
            created_clean = created.replace("Z", "+00:00")
            if "." in created_clean and "+" in created_clean:
                parts = created_clean.split(".")
                microsecs_and_tz = parts[1].split("+")
                if len(microsecs_and_tz[0]) > 6:
                    microsecs_and_tz[0] = microsecs_and_tz[0][:6]
                created_clean = parts[0] + "." + "+".join(microsecs_and_tz)
            created_dt = datetime.fromisoformat(created_clean)
        else:
            created_dt = created

        if created_dt.tzinfo and created_dt < cutoff:
            continue

        follower_count = 0
        if hasattr(post.author, "followers_count"):
            follower_count = post.author.followers_count or 0

        results.append({
            "id": post.uri,
            "text": post.record.text,
            "author_handle": post.author.handle,
            "author_display_name": post.author.display_name or post.author.handle,
            "created_at": str(created),
            "like_count": post.like_count or 0,
            "reply_count": post.reply_count or 0,
            "follower_count": follower_count,
            "platform": "bluesky",
        })

    return results


def bsky_reply(parent_uri, text):
    from atproto import models, client_utils

    client = get_bsky_client()
    thread = client.app.bsky.feed.get_post_thread(params={"uri": parent_uri})
    parent_post = thread.thread.post
    parent_ref = models.create_strong_ref(parent_post)

    if hasattr(parent_post.record, "reply") and parent_post.record.reply:
        root_ref = parent_post.record.reply.root
    else:
        root_ref = parent_ref

    tb = client_utils.TextBuilder()
    tb.text(text)

    response = client.send_post(
        tb,
        reply_to=models.AppBskyFeedPost.ReplyRef(parent=parent_ref, root=root_ref),
    )
    return response.uri

# ---------------------------------------------------------------------------
# Nostr client
# ---------------------------------------------------------------------------

_nostr_own_pubkey = None


def nostr_search(query, limit=15):
    """Search Nostr via NIP-50 relays. Returns list of post dicts (last 24h)."""
    import asyncio

    async def _search():
        global _nostr_own_pubkey
        from nostr_sdk import Client, Filter, Kind, RelayUrl, Keys, NostrSigner

        keys = Keys.parse(NOSTR_PRIVATE_KEY)
        _nostr_own_pubkey = keys.public_key().to_hex()
        signer = NostrSigner.keys(keys)
        client = Client(signer)

        for relay in NOSTR_SEARCH_RELAYS:
            await client.add_relay(RelayUrl.parse(relay))
        await client.connect()

        f = Filter().kind(Kind(1)).search(query).limit(limit)
        events = await client.fetch_events(f, timedelta(seconds=10))

        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        results = []

        for event in events.to_vec():
            created_ts = event.created_at().as_secs()
            created_dt = datetime.fromtimestamp(created_ts, tz=timezone.utc)
            if created_dt < cutoff:
                continue

            author_hex = event.author().to_hex()
            # Skip our own posts
            if author_hex == _nostr_own_pubkey:
                continue

            results.append({
                "id": event.id().to_hex(),
                "text": event.content(),
                "author_handle": author_hex[:12] + "...",
                "author_display_name": author_hex[:12] + "...",
                "author_pubkey": author_hex,
                "created_at": str(created_dt),
                "like_count": 0,
                "reply_count": 0,
                "follower_count": 0,
                "platform": "nostr",
                "_event": event,  # keep for reply threading
            })

        await client.disconnect()
        return results

    return asyncio.run(_search())


def nostr_reply(event_id_hex, text, parent_event=None):
    """Reply to a Nostr event. Returns reply event ID hex."""
    import asyncio

    async def _reply():
        from nostr_sdk import Client, EventBuilder, RelayUrl, Keys, NostrSigner

        keys = Keys.parse(NOSTR_PRIVATE_KEY)
        signer = NostrSigner.keys(keys)
        client = Client(signer)

        for relay in NOSTR_PUBLISH_RELAYS:
            await client.add_relay(RelayUrl.parse(relay))
        await client.connect()

        if parent_event:
            builder = EventBuilder.text_note_reply(text, parent_event)
        else:
            builder = EventBuilder.text_note(text)

        output = await client.send_event_builder(builder)
        await client.disconnect()
        return output.id.to_hex()

    return asyncio.run(_reply())


# ---------------------------------------------------------------------------
# Scoring / filtering (shared)
# ---------------------------------------------------------------------------

def score_post(post, replied_to_set):
    text_lower = post["text"].lower()
    reasons = []

    if post["id"] in replied_to_set:
        return 0, ["already replied"]

    if len(post["text"]) < MIN_POST_LENGTH:
        return 0, ["too short"]

    if post["reply_count"] >= MAX_REPLY_COUNT:
        return 0, [f"too many replies ({post['reply_count']})"]

    if post["follower_count"] >= MAX_FOLLOWER_COUNT:
        return 0, [f"too many followers ({post['follower_count']})"]

    own_handle = BLUESKY_HANDLE if post["platform"] == "bluesky" else None
    if own_handle and post["author_handle"] == own_handle:
        return 0, ["own post"]

    if "aiforhire" in text_lower:
        return 0, ["already mentions us"]

    for skip_word in SKIP_INDICATORS:
        if skip_word in text_lower:
            return 0, [f"skip indicator: {skip_word}"]

    score = 0

    question_hits = [q for q in QUESTION_INDICATORS if q in text_lower]
    if not question_hits:
        return 0, ["not a question"]
    score += len(question_hits)
    reasons.append(f"question indicators: {question_hits[:3]}")

    pain_hits = [p for p in PAIN_KEYWORDS if p in text_lower]
    if not pain_hits:
        return 0, ["no pain keywords"]
    score += len(pain_hits) * 2
    reasons.append(f"pain keywords: {pain_hits[:3]}")

    if post["reply_count"] == 0:
        score += 3
        reasons.append("zero replies (fresh)")
    elif post["reply_count"] <= 2:
        score += 1

    if post["like_count"] > 0:
        score += 1
        reasons.append(f"has {post['like_count']} likes")

    return score, reasons

# ---------------------------------------------------------------------------
# Platform runners
# ---------------------------------------------------------------------------

def run_bluesky(state):
    platform = "bluesky"
    remaining = replies_remaining_today(state, platform)
    log.info(f"[{platform}] Replies remaining today: {remaining}")

    if remaining <= 0:
        log.info(f"[{platform}] Daily reply cap reached. Skipping.")
        return 0

    replied_to_set = set(state.get("replied_to_posts", []))
    max_this_run = min(MAX_REPLIES_PER_RUN, remaining)

    queries = random.sample(SEARCH_QUERIES, min(QUERIES_PER_RUN, len(SEARCH_QUERIES)))
    log.info(f"[{platform}] Searching with queries: {queries}")

    candidates = []
    seen_ids = set()

    for query in queries:
        try:
            results = bsky_search(query)
            log.info(f"[{platform}]   Query '{query}': {len(results)} results (24h)")
            for post in results:
                if post["id"] not in seen_ids:
                    seen_ids.add(post["id"])
                    score, reasons = score_post(post, replied_to_set)
                    if score > 0:
                        candidates.append((score, post, reasons))
                        log.info(f"[{platform}]     Candidate (score={score}): @{post['author_handle']} \u2014 {post['text'][:80]}...")
                        log.info(f"[{platform}]       Reasons: {reasons}")
        except Exception as e:
            log.error(f"[{platform}]   Query '{query}' failed: {e}")

    if not candidates:
        log.info(f"[{platform}] No suitable candidates found.")
        return 0

    candidates.sort(key=lambda x: x[0], reverse=True)
    top = candidates[:max_this_run]
    log.info(f"[{platform}] Selected {len(top)} posts to reply to")

    replies_made = 0
    for score, post, reasons in top:
        # Generate tailored reply via LLM
        reply_text = generate_reply(post["text"], post["author_handle"], platform, 300)
        if not reply_text:
            reply_text = random.choice(FALLBACK_TEMPLATES_300)

        if len(reply_text) > 300:
            reply_text = reply_text[:297] + "..."

        log.info(f"[{platform}] Replying to @{post['author_handle']} (score={score})")
        log.info(f"[{platform}]   Original: {post['text'][:120]}")
        log.info(f"[{platform}]   Reply: {reply_text}")

        try:
            reply_uri = bsky_reply(post["id"], reply_text)
            log.info(f"[{platform}]   Reply posted: {reply_uri}")
            record_reply_state(state, platform, post["id"], reply_text)
            replies_made += 1
        except Exception as e:
            log.error(f"[{platform}]   Reply failed: {e}")

    return replies_made


def run_nostr(state):
    platform = "nostr"
    remaining = replies_remaining_today(state, platform)
    log.info(f"[{platform}] Replies remaining today: {remaining}")

    if remaining <= 0:
        log.info(f"[{platform}] Daily reply cap reached. Skipping.")
        return 0

    replied_to_set = set(state.get("replied_to_nostr", []))
    max_this_run = min(MAX_REPLIES_PER_RUN, remaining)

    queries = random.sample(SEARCH_QUERIES, min(QUERIES_PER_RUN, len(SEARCH_QUERIES)))
    log.info(f"[{platform}] Searching with queries: {queries}")

    candidates = []
    seen_ids = set()

    for query in queries:
        try:
            results = nostr_search(query)
            log.info(f"[{platform}]   Query '{query}': {len(results)} results (24h)")
            for post in results:
                if post["id"] not in seen_ids:
                    seen_ids.add(post["id"])
                    score, reasons = score_post(post, replied_to_set)
                    if score > 0:
                        candidates.append((score, post, reasons))
                        log.info(f"[{platform}]     Candidate (score={score}): {post['author_handle']} \u2014 {post['text'][:80]}...")
                        log.info(f"[{platform}]       Reasons: {reasons}")
        except Exception as e:
            log.error(f"[{platform}]   Query '{query}' failed: {e}")

    if not candidates:
        log.info(f"[{platform}] No suitable candidates found.")
        return 0

    candidates.sort(key=lambda x: x[0], reverse=True)
    top = candidates[:max_this_run]
    log.info(f"[{platform}] Selected {len(top)} posts to reply to")

    replies_made = 0
    for score, post, reasons in top:
        reply_text = generate_reply(post["text"], post["author_handle"], platform, 500)
        if not reply_text:
            reply_text = random.choice(FALLBACK_TEMPLATES_500)

        if len(reply_text) > 500:
            reply_text = reply_text[:497] + "..."

        log.info(f"[{platform}] Replying to {post['author_handle']} (score={score})")
        log.info(f"[{platform}]   Original: {post['text'][:120]}")
        log.info(f"[{platform}]   Reply: {reply_text}")

        try:
            parent_event = post.get("_event")
            reply_id = nostr_reply(post["id"], reply_text, parent_event)
            log.info(f"[{platform}]   Reply posted: {reply_id}")
            record_reply_state(state, platform, post["id"], reply_text)
            replies_made += 1
        except Exception as e:
            log.error(f"[{platform}]   Reply failed: {e}")

    return replies_made

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    log.info("=" * 60)
    log.info("Auto-reply bot starting (Bluesky + Nostr) [LLM-powered]")

    state = load_state()
    total_replies = 0

    # --- Bluesky ---
    if BLUESKY_HANDLE and BLUESKY_APP_PASSWORD:
        try:
            total_replies += run_bluesky(state)
        except Exception as e:
            log.error(f"[bluesky] Platform error: {e}")
    else:
        log.warning("[bluesky] Credentials not set. Skipping.")

    # --- Nostr ---
    if NOSTR_PRIVATE_KEY:
        try:
            total_replies += run_nostr(state)
        except Exception as e:
            log.error(f"[nostr] Platform error: {e}")
    else:
        log.warning("[nostr] Credentials not set. Skipping.")

    bsky_remaining = replies_remaining_today(state, "bluesky")
    nostr_remaining = replies_remaining_today(state, "nostr")
    log.info(f"Run complete. Total replies: {total_replies}. Remaining \u2014 Bluesky: {bsky_remaining}, Nostr: {nostr_remaining}")
    log.info("=" * 60)


if __name__ == "__main__":
    run()
