"""
find_channel_id.py — Diagnostic script
Run this once to print all your Telegram dialogs (chats/channels/groups)
with their exact IDs and types as Telethon sees them.
Look for 'ByBit Godzilla' in the output and note its ID.

Usage:
    python find_channel_id.py
"""
from telethon.sync import TelegramClient
import config

print("Listing all your Telegram dialogs...\n")

with TelegramClient(config.TELEGRAM_SESSION, config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH) as client:
    for dialog in client.iter_dialogs():
        entity_type = dialog.entity.__class__.__name__
        print(f"Name: {dialog.name:<40} | ID: {dialog.id:<15} | Type: {entity_type}")
