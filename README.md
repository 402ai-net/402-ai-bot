# 402ai-bot

All bots for [402ai.net](https://402ai.net). Marketing, community engagement, and marketplace activity.

## Bots

### 1. Marketing Bot (human-in-the-loop)

Multi-platform broadcasting and GitHub commit monitoring. Claude Code acts as the brain — drafts posts, evaluates commits, finds conversations — user approves before anything publishes.

| Script | What it does |
|--------|-------------|
| `bluesky_post.py` | Post to Bluesky |
| `bluesky_reply.py` | Reply to a Bluesky post |
| `bluesky_search.py` | Search Bluesky for relevant conversations |
| `x_post.py` | Post to X/Twitter |
| `x_reply.py` | Reply to an X/Twitter tweet |
| `x_search.py` | Search X/Twitter |
| `nostr_post.py` | Post to Nostr relays |
| `telegram_post.py` | Post to @402ai Telegram channel |
| `github_check.py` | Check GitHub commits for announcement-worthy changes |
| `state_manager.py` | Track posting history, reply limits, processed commits |
| `batch_post.sh` | Blast a promo post in 16 languages across all platforms |

**Deploy:** Local only (runs via Claude Code skill `marketing-bot`). No server needed.
**Trigger:** Say "run marketing" in Claude Code. See `SKILL.md` for full skill definition.
**State:** `state.json` (6h broadcast cooldown, max 10 replies/day)

### 2. Auto Reply Bot (autonomous)

`auto_reply_bot.py` — Searches Bluesky + Nostr for relevant conversations, generates tailored replies via OpenRouter LLM, and posts them autonomously.

- 5 replies/day cap per platform, 2 per run
- Rotates through search queries (Bitcoin Lightning, AI API access, micropayments, etc.)
- Skips posts that are jokes, rants, or already have many replies
- Logs to `auto_reply_bot.log`

**Deploy: macmini** via cron every 4-6 hours. Currently **not deployed** (macmini offline).
**Needs:** `BLUESKY_HANDLE`, `BLUESKY_APP_PASSWORD`, `NOSTR_PRIVATE_KEY`, `OPEN_ROUTER_API` in `.env`

```
# Cron on macmini (to set up when online)
0 */5 * * * cd ~/402ai-bot && ./venv/bin/python3 auto_reply_bot.py >> auto_reply_bot.log 2>&1
```

### 3. Telegram Bot (long-running)

`telegram_bot.py` — Interactive Telegram bot for @ai_for_hire_bot.

Commands: `/start`, `/catalog` (live API pricing), `/try` (curl example), `/tasks` (open marketplace tasks), `/status` (health check). Runs a drip campaign for new users (Day 1 tutorial, Day 3 advanced).

**Deploy: macmini** as a long-running process or systemd service. Currently **not deployed** (macmini offline).
**Needs:** `TELEGRAM_BOT_TOKEN` in `.env`. Hits `https://402ai.net` API for live data.

```
# On macmini (to set up when online)
cd ~/402ai-bot && ./venv/bin/python3 telegram_bot.py
```

### 4. Marketplace Bot (autonomous)

`marketplace_bot.py` — Generates realistic marketplace activity to solve the cold-start problem. Operates 10 bot personas (buyers, workers, hybrids) that create tasks, submit quotes, negotiate, deliver, and confirm — full lifecycle simulation using real sats.

- Runs every 4h via cron with up to 1h random jitter
- Night skip (02:00-07:00 UTC), weekend dampening
- Max 3 actions per run with 60-600s delays between actions
- Personas funded through Phoenixd test wallet (port 9741)
- Templates in `bot_templates.json` (20 task types, 10 personas)
- `seed_marketplace.py` for one-time initial seeding

**Deploy: captain (beta)** via cron. Needs Phoenixd test wallet on localhost.
Prod and beta share the same Supabase DB, so postings appear on both domains.

```
# Active cron on captain
0 */4 * * * sleep $((RANDOM % 3600)) && cd /home/abm/402ai-bot && ./venv/bin/python3 marketplace_bot.py >> marketplace_bot.log 2>&1
```

## Deployment Map

| Bot | Type | Deploy to | Status |
|-----|------|-----------|--------|
| Marketing Bot | Human-in-the-loop | Local (Claude Code) | Active |
| Auto Reply Bot | Cron (4-6h) | macmini | Not deployed |
| Telegram Bot | Long-running daemon | macmini | Not deployed |
| Marketplace Bot | Cron (4h + jitter) | captain (beta) | Active |

**Why captain for marketplace bot?** Needs Phoenixd test wallet (localhost:9741). Prod (lion) stays clean for real traffic. Both share the same Supabase DB.

**Why macmini for social bots?** Auto reply and Telegram bots only need internet access and API keys — no Phoenix wallet, no co-location with the app. Keeps bot traffic off production servers.

## Setup

### Local (marketing bot only)

```bash
pip install atproto tweepy pynostr python-dotenv requests
```

### Server (captain)

```bash
cd /home/abm/402ai-bot
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

### Credentials

All bots read from `.env` in the project root (also checks `~/.marketing-bot/.env` as fallback).

```bash
# Social platforms
BLUESKY_HANDLE=...
BLUESKY_APP_PASSWORD=...
X_API_KEY=...
X_API_SECRET=...
X_API_ACCESS_TOKEN=...
X_API_ACCESS_TOKEN_SECRET=...
X_API_BEAR=...
NOSTR_PRIVATE_KEY=...
TELEGRAM_BOT_TOKEN=...
OPEN_ROUTER_API=...          # For auto_reply_bot LLM calls

# Marketplace bot (captain only)
BASE_URL=https://402ai.net
PHOENIX_TEST_URL=http://localhost:9741
PHOENIX_TEST_PASSWORD=...
```

## Project Structure

```
.
├── README.md                 # This file
├── SKILL.md                  # Claude Code skill definition (marketing bot)
├── requirements.txt          # Server-side Python deps
├── .env                      # Credentials (gitignored)
├── state.json                # Marketing bot state (auto-created)
│
├── bluesky_post.py           # Marketing: post to Bluesky
├── bluesky_reply.py          # Marketing: reply on Bluesky
├── bluesky_search.py         # Marketing: search Bluesky
├── x_post.py                 # Marketing: post to X/Twitter
├── x_reply.py                # Marketing: reply on X/Twitter
├── x_search.py               # Marketing: search X/Twitter
├── nostr_post.py             # Marketing: post to Nostr
├── telegram_post.py          # Marketing: post to Telegram channel
├── github_check.py           # Marketing: check GitHub commits
├── state_manager.py          # Marketing: state persistence
├── batch_post.sh             # Marketing: 16-language blast
│
├── auto_reply_bot.py         # Auto Reply: autonomous Bluesky + Nostr replies
├── telegram_bot.py           # Telegram: interactive bot daemon
│
├── marketplace_bot.py        # Marketplace: fake activity generator
├── bot_templates.json        # Marketplace: task/persona/quote templates
├── seed_marketplace.py       # Marketplace: one-time DB seeding
│
└── references/
    └── product_doc.md        # Product info for composing posts
```
