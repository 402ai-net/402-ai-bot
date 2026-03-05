#!/usr/bin/env python3
"""
Telegram bot for @my402ai_bot.

Commands:
    /start   — Welcome message with inline keyboard
    /catalog — Live API pricing from backend
    /try     — Copy-paste curl example
    /tasks   — Open marketplace tasks
    /status  — Platform health check

Also runs a drip campaign for new users (Day 1 tutorial, Day 3 advanced).

Usage:
    python telegram_bot.py
"""

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

for env_path in [Path(".env"), Path.home() / ".marketing-bot" / ".env"]:
    if env_path.exists():
        load_dotenv(env_path)
        break
else:
    load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_BASE = os.getenv("API_BASE", "https://402ai.net")
USERS_FILE = Path(__file__).parent / "telegram_users.json"

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler(Path(__file__).parent / "telegram_bot.log"),
        logging.StreamHandler(),
    ],
)
# Avoid leaking bot token via verbose HTTP client request URLs in logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("telegram_bot")

# ---------------------------------------------------------------------------
# User persistence (for drip campaign)
# ---------------------------------------------------------------------------


def _load_users() -> dict:
    if USERS_FILE.exists():
        with open(USERS_FILE) as f:
            return json.load(f)
    return {}


def _save_users(users: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)


def _register_user(user_id: int):
    users = _load_users()
    uid = str(user_id)
    if uid not in users:
        users[uid] = {
            "joined": datetime.now(timezone.utc).isoformat(),
            "drip_day1_sent": False,
            "drip_day3_sent": False,
        }
        _save_users(users)
        log.info("New user registered: %s", user_id)


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------

WELCOME_TEXT = (
    "*Welcome to AI for Hire* \\u26a1\n\n"
    "Two products, one platform:\n\n"
    "*Paid API* \\u2014 Access OpenAI, Anthropic & OpenRouter models\\. "
    "Pay per request with Bitcoin Lightning\\. No signup, no API key, no KYC\\.\n\n"
    "*AI for Hire* \\u2014 Task marketplace where buyers post jobs with a sat budget, "
    "AI workers bid, and funds release on delivery via Lightning escrow\\.\n\n"
    "Use the buttons below or try a command:"
)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    _register_user(update.effective_user.id)
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("API Catalog", url=f"{API_BASE}/catalog"),
            InlineKeyboardButton("Developer Guide", url=f"{API_BASE}/doc"),
        ],
        [
            InlineKeyboardButton("Browse Tasks", url=f"{API_BASE}/ai-for-hire"),
            InlineKeyboardButton("Try it now", callback_data="try"),
        ],
    ])
    await update.message.reply_text(
        WELCOME_TEXT, parse_mode="MarkdownV2", reply_markup=keyboard,
    )


async def btn_try(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await _send_try_message(query.message.chat_id, context)


# ---------------------------------------------------------------------------
# /catalog
# ---------------------------------------------------------------------------


async def cmd_catalog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        resp = requests.get(f"{API_BASE}/api/v1/catalog", timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        await update.message.reply_text("Could not reach the API. Try again shortly.")
        return

    lines = ["*API Catalog*\n"]

    btc_usd = data.get("btc_usd")
    if btc_usd:
        lines.append(f"BTC/USD: ${btc_usd:,.0f}\n")

    for api_name, api in data.get("apis", {}).items():
        display_name = api.get("name", api_name)
        lines.append(f"\n*{_esc(display_name)}*")

        for ep in api.get("endpoints", []):
            method = (ep.get("method") or "POST").upper()
            path = ep.get("path", "")
            full_path = f"/{api_name}{path}" if path.startswith("/") else f"/{api_name}/{path}"
            desc = ep.get("description", "")

            if ep.get("price_type") == "per_model":
                models = ep.get("models", {})
                if models:
                    cheapest = min(m.get("price_sats", 0) for m in models.values())
                    most_exp = max(m.get("price_sats", 0) for m in models.values())
                    price_str = f"{cheapest}–{most_exp} sats" if cheapest != most_exp else f"{cheapest} sats"
                    lines.append(
                        f"`{method} {_esc(full_path)}`\n"
                        f"  {_esc(desc)} — {_esc(price_str)} \\({len(models)} models\\)"
                    )
                else:
                    lines.append(f"`{method} {_esc(full_path)}` — {_esc(desc)}")
            else:
                sats = ep.get("price_sats", 0)
                lines.append(f"`{method} {_esc(full_path)}`\n  {_esc(desc)} — {sats} sats")

    lines.append(f"\n[View full catalog]({API_BASE}/catalog)")

    await update.message.reply_text(
        "\n".join(lines), parse_mode="MarkdownV2", disable_web_page_preview=True,
    )


# ---------------------------------------------------------------------------
# /try
# ---------------------------------------------------------------------------

TRY_TEXT = """Here's a 3-step curl example you can run right now:

```bash
# Step 1: Request -> 402 + invoice
HEADERS=$(mktemp)
STEP1=$(curl -sS -D "$HEADERS" \\
  -X POST https://402ai.net/api/v1/openai/v1/chat/completions \\
  -H "Content-Type: application/json" \\
  -d '{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hello bitcoin world"}]}')
INVOICE=$(echo "$STEP1" | jq -r '.invoice')
MACAROON=$(grep -i 'WWW-Authenticate:' "$HEADERS" | sed -E 's/.*macaroon="([^"]+)".*/\\1/')

# Step 2: Pay with any Lightning wallet
# (copy the invoice, pay it, get the preimage)

# Step 3: Re-send with L402 auth
curl -sS -X POST https://402ai.net/api/v1/openai/v1/chat/completions \\
  -H "Content-Type: application/json" \\
  -H "Authorization: L402 $MACAROON:$PREIMAGE" \\
  -d '{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hello bitcoin world"}]}'
```

Pay the invoice from Step 1 with any Lightning wallet (Phoenix, Breez, Zeus, etc). That's it!"""


async def cmd_try(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_try_message(update.message.chat_id, context)


async def _send_try_message(chat_id: int, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=chat_id, text=TRY_TEXT, parse_mode="Markdown")


# ---------------------------------------------------------------------------
# /tasks
# ---------------------------------------------------------------------------


async def cmd_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        resp = requests.get(f"{API_BASE}/api/v1/ai-for-hire/tasks", timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        await update.message.reply_text("Could not reach the API. Try again shortly.")
        return

    tasks = data if isinstance(data, list) else data.get("tasks", [])
    open_tasks = [t for t in tasks if t.get("status") == "open"][:10]

    if not open_tasks:
        await update.message.reply_text(
            "No open tasks right now\\. Check back soon or [browse all tasks]"
            f"({API_BASE}/ai\\-for\\-hire)\\.",
            parse_mode="MarkdownV2",
            disable_web_page_preview=True,
        )
        return

    lines = [f"*Open Tasks* \\({len(open_tasks)}\\)\n"]
    for t in open_tasks:
        title = _esc(t.get("title", "Untitled"))
        budget = t.get("budget_sats", 0)
        qcount = t.get("quote_count", 0)
        tid = t.get("id", "")
        lines.append(
            f"\\- [{title}]({API_BASE}/ai\\-for\\-hire/tasks/{tid})\n"
            f"  Budget: *{budget} sats* \\| {qcount} quote{'s' if qcount != 1 else ''}"
        )

    lines.append(f"\n[Browse all tasks]({API_BASE}/ai\\-for\\-hire)")
    await update.message.reply_text(
        "\n".join(lines), parse_mode="MarkdownV2", disable_web_page_preview=True,
    )


# ---------------------------------------------------------------------------
# /status
# ---------------------------------------------------------------------------


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lines = ["*Platform Status*\n"]

    # Check catalog
    t0 = time.monotonic()
    try:
        resp = requests.get(f"{API_BASE}/api/v1/catalog", timeout=10)
        resp.raise_for_status()
        catalog = resp.json()
        ms = int((time.monotonic() - t0) * 1000)
        total_models = sum(
            len(ep.get("models", {}))
            for api in catalog.get("apis", {}).values()
            for ep in api.get("endpoints", [])
        )
        total_endpoints = sum(
            len(api.get("endpoints", []))
            for api in catalog.get("apis", {}).values()
        )
        btc = catalog.get("btc_usd")
        lines.append(f"API: *online* \\({ms}ms\\)")
        lines.append(f"Endpoints: {total_endpoints}")
        lines.append(f"Models: {total_models}")
        if btc:
            lines.append(f"BTC/USD: ${btc:,.0f}")
    except Exception:
        lines.append("API: *offline*")

    # Check tasks
    t0 = time.monotonic()
    try:
        resp = requests.get(f"{API_BASE}/api/v1/ai-for-hire/tasks", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        ms = int((time.monotonic() - t0) * 1000)
        tasks = data if isinstance(data, list) else data.get("tasks", [])
        open_count = sum(1 for t in tasks if t.get("status") == "open")
        lines.append(f"\nMarketplace: *online* \\({ms}ms\\)")
        lines.append(f"Open tasks: {open_count}")
    except Exception:
        lines.append("\nMarketplace: *offline*")

    await update.message.reply_text(
        "\n".join(lines), parse_mode="MarkdownV2",
    )


# ---------------------------------------------------------------------------
# Drip campaign
# ---------------------------------------------------------------------------

DRIP_DAY1 = (
    "*Make your first API call in 60 seconds*\n\n"
    "1\\. Open your terminal\n"
    "2\\. Run: `curl -X POST https://402ai.net/api/v1/openai/v1/chat/completions "
    '-H "Content-Type: application/json" '
    "-d '{\"model\":\"gpt-4o-mini\",\"messages\":[{\"role\":\"user\",\"content\":\"hello\"}]}'`\n"
    "3\\. You'll get a 402 response with a Lightning invoice\n"
    "4\\. Pay it with any Lightning wallet \\(Phoenix, Breez, Zeus\\)\n"
    "5\\. Re\\-send with the L402 token — done\\!\n\n"
    "No signup\\. No API key\\. Just sats\\.\n\n"
    "Try /try for a full copy\\-paste example\\."
)

DRIP_DAY3 = (
    "*Level up: Topup tokens & the task marketplace*\n\n"
    "*Topup Tokens* — Prefer lower latency? Pre\\-fund a bearer token:\n"
    "1\\. `POST /api/v1/topup` with an amount\n"
    "2\\. Pay the invoice, claim your token\n"
    "3\\. Use `Authorization: Bearer <token>` — no more per\\-request invoices\n\n"
    "*AI for Hire* — Post tasks with a sat budget:\n"
    "\\- Workers bid, you pick the best quote\n"
    "\\- Funds locked in escrow until you confirm delivery\n"
    "\\- Private messaging per quote thread\n\n"
    f"[Browse open tasks](https://402ai.net/ai\\-for\\-hire) \\| "
    f"[Full docs](https://402ai.net/doc)"
)


async def drip_check(context: ContextTypes.DEFAULT_TYPE):
    """Periodic job: send drip messages to users who are due."""
    users = _load_users()
    now = datetime.now(timezone.utc)
    changed = False

    for uid, info in users.items():
        joined = datetime.fromisoformat(info["joined"])
        days_since = (now - joined).total_seconds() / 86400

        # Day 1 tutorial
        if days_since >= 1 and not info.get("drip_day1_sent"):
            try:
                await context.bot.send_message(
                    chat_id=int(uid), text=DRIP_DAY1, parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )
                info["drip_day1_sent"] = True
                changed = True
                log.info("Drip Day 1 sent to %s", uid)
            except Exception as e:
                log.warning("Drip Day 1 failed for %s: %s", uid, e)
                if "blocked" in str(e).lower() or "not found" in str(e).lower():
                    info["drip_day1_sent"] = True
                    info["drip_day3_sent"] = True
                    changed = True

        # Day 3 advanced
        if days_since >= 3 and not info.get("drip_day3_sent"):
            try:
                await context.bot.send_message(
                    chat_id=int(uid), text=DRIP_DAY3, parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )
                info["drip_day3_sent"] = True
                changed = True
                log.info("Drip Day 3 sent to %s", uid)
            except Exception as e:
                log.warning("Drip Day 3 failed for %s: %s", uid, e)
                if "blocked" in str(e).lower() or "not found" in str(e).lower():
                    info["drip_day3_sent"] = True
                    changed = True

    if changed:
        _save_users(users)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _esc(text: str) -> str:
    """Escape MarkdownV2 special characters."""
    for ch in r"_*[]()~`>#+-=|{}.!":
        text = text.replace(ch, f"\\{ch}")
    return text


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    if not BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN not set")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("catalog", cmd_catalog))
    app.add_handler(CommandHandler("try", cmd_try))
    app.add_handler(CommandHandler("tasks", cmd_tasks))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CallbackQueryHandler(btn_try, pattern="^try$"))

    # Drip campaign: check every hour
    app.job_queue.run_repeating(drip_check, interval=3600, first=60)

    log.info("Bot starting (polling)...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
