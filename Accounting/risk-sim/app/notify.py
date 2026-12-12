"""
Optional Telegram alert for the paper-trading engine.

Off unless BOTH environment variables are set (in risk-sim/.env on the
server, never in git):

  RISKSIM_TELEGRAM_BOT_TOKEN   token of a bot created with @BotFather
  RISKSIM_TELEGRAM_CHAT_ID     chat to post to (your own chat id or a group)

One HTTPS POST to api.telegram.org per run; standard library only. A failure
is logged without the token and never raises.
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger("notify")
TELEGRAM_LIMIT = 4000


def telegram_configured() -> bool:
    return bool(os.environ.get("RISKSIM_TELEGRAM_BOT_TOKEN") and os.environ.get("RISKSIM_TELEGRAM_CHAT_ID"))


def send_telegram(text: str, *, opener=urllib.request.urlopen, timeout: float = 15.0) -> bool:
    """Send `text` as plain text. True = accepted by Telegram; False =
    not configured or failed."""
    token = os.environ.get("RISKSIM_TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("RISKSIM_TELEGRAM_CHAT_ID")
    if not token or not chat:
        logger.info("telegram alert not configured; skipping")
        return False
    body = json.dumps({"chat_id": chat, "text": text[:TELEGRAM_LIMIT],
                       "disable_web_page_preview": True}).encode("utf-8")
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with opener(req, timeout=timeout) as resp:
            ok = 200 <= getattr(resp, "status", 200) < 300
    except urllib.error.HTTPError as exc:
        logger.warning("telegram alert rejected: HTTP %s", exc.code)   # never log the URL: it holds the token
        return False
    except Exception as exc:  # noqa: BLE001
        logger.warning("telegram alert failed: %s", type(exc).__name__)
        return False
    return ok
