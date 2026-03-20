"""
telegram_extractor.py - Step 1
Connects to the ByBit Godzilla private Telegram group using Telethon,
extracts all messages from the last 3 months, and saves them raw to JSON.
"""
import json
import os
import asyncio
from datetime import datetime, timezone, timedelta
from telethon import TelegramClient

import config

def run():
    asyncio.run(_extract())

async def _extract():
    os.makedirs(config.DATA_DIR, exist_ok=True)

    print("[Telegram] Connecting...")
    client = TelegramClient(
        config.TELEGRAM_SESSION,
        config.TELEGRAM_API_ID,
        config.TELEGRAM_API_HASH
    )

    await client.start(phone=config.TELEGRAM_PHONE)
    print("[Telegram] Connected successfully.")

    # IMPORTANT: Telethon cannot resolve a numeric group ID unless the entity
    # is already in its local cache. Calling get_dialogs() populates that cache
    # by loading all your chats — then we find the group by its ID.
    print("[Telegram] Loading your chats to locate the channel (this may take a moment)...")
    target_entity = None

    async for dialog in client.iter_dialogs():
        if dialog.id == config.TELEGRAM_GROUP_ID:   # dialog.id = -1003510353849 (full ID)
            target_entity = dialog.entity
            print(f"[Telegram] Found channel: '{dialog.name}'")
            break

    if target_entity is None:
        print(f"[Telegram] ERROR: Could not find group with ID {config.TELEGRAM_GROUP_ID} in your chats.")
        print("[Telegram] Hint: Make sure your Telegram account is a member of the ByBit Godzilla group.")
        await client.disconnect()
        return

    # Calculate the cutoff date (3 months ago in UTC)
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=config.LOOKBACK_DAYS)
    print(f"[Telegram] Fetching messages since {cutoff_date.strftime('%Y-%m-%d')} ...")

    messages = []
    async for msg in client.iter_messages(target_entity, reverse=False):
        # Stop when we go past the cutoff date
        if msg.date < cutoff_date:
            break

        # Only keep messages with text
        if not msg.text or msg.text.strip() == "":
            continue

        messages.append({
            "message_id": msg.id,
            "date": msg.date.isoformat(),          # ISO-8601 with timezone
            "text": msg.text.strip()
        })

    print(f"[Telegram] Extracted {len(messages)} messages with text.")

    # Save raw messages to JSON
    with open(config.RAW_MESSAGES_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, indent=2, ensure_ascii=False)

    print(f"[Telegram] Saved to {config.RAW_MESSAGES_FILE}")
    await client.disconnect()

if __name__ == "__main__":
    run()
