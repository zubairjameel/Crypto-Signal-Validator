"""
signal_parser.py - Step 2
Reads raw messages from JSON, sends each to GPT to determine if it's a
trading signal and extracts: coin, target price, direction, and signal date.
"""
import json
import time
from openai import OpenAI

import config

# ─── GPT Prompt ──────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are a trading signal parser. Your job is to read a Telegram message
and determine if it is a trading signal. The signals look like this:

Long
RLC
Target
0.3667
Dont pick old signals.

Or similar format with coin name and a target price.

Respond ONLY with valid JSON. No explanation, no markdown, no code blocks.

If the message IS a trading signal, respond:
{
  "is_signal": true,
  "direction": "Long" or "Short",
  "coin": "RLC",
  "target_price": 0.3667
}

If the message is NOT a trading signal (e.g. announcements, greetings, disclaimers):
{
  "is_signal": false
}

Rules:
- coin must be the ticker ONLY (e.g. "RLC", "BTC", "ETC") — no USDT suffix
- target_price must be a number (float), not a string
- direction must be exactly "Long" or "Short"
- If you cannot confidently extract coin or target_price, return is_signal: false
"""

def run():
    print("[Parser] Loading raw messages...")
    with open(config.RAW_MESSAGES_FILE, "r", encoding="utf-8") as f:
        messages = json.load(f)

    print(f"[Parser] Parsing {len(messages)} messages with GPT ({config.OPENAI_MODEL})...")

    client = OpenAI(api_key=config.OPENAI_API_KEY)
    parsed_signals = []
    skipped = 0

    for i, msg in enumerate(messages):
        text = msg["text"]

        # Quick pre-filter: skip very short messages or those with no digit
        # This avoids burning GPT tokens on obvious non-signals
        if len(text) < 5 or not any(c.isdigit() for c in text):
            skipped += 1
            continue

        try:
            response = client.chat.completions.create(
                model=config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": text}
                ],
                max_completion_tokens=300
            )
            raw_json = response.choices[0].message.content.strip()

            # gpt-5-mini sometimes wraps response in ```json ... ``` — strip it
            if raw_json.startswith("```"):
                lines = raw_json.splitlines()
                # Remove first line (```json or ```) and last line (```)
                lines = [l for l in lines if not l.strip().startswith("```")]
                raw_json = "\n".join(lines).strip()

            result = json.loads(raw_json)

        except json.JSONDecodeError:
            print(f"[Parser] WARNING: GPT returned non-JSON for message {msg['message_id']}. Skipping.")
            skipped += 1
            continue
        except Exception as e:
            print(f"[Parser] ERROR at message {msg['message_id']}: {e}")
            # Rate limit safety: wait and retry once
            time.sleep(5)
            skipped += 1
            continue

        if not result.get("is_signal"):
            skipped += 1
            continue

        # Build validated signal record
        try:
            signal = {
                "message_id":   msg["message_id"],
                "date":         msg["date"],           # ISO-8601 string
                "direction":    result["direction"],
                "coin":         result["coin"].upper().strip(),
                "target_price": float(result["target_price"]),
                "raw_text":     text
            }
        except (KeyError, ValueError, TypeError) as e:
            print(f"[Parser] Invalid signal data for message {msg['message_id']}: {e}. Skipping.")
            skipped += 1
            continue

        parsed_signals.append(signal)

        # Progress update every 20 messages
        if (i + 1) % 20 == 0:
            print(f"[Parser] Progress: {i + 1}/{len(messages)} — {len(parsed_signals)} signals found so far")

        # Small delay to respect OpenAI rate limits
        time.sleep(0.3)

    print(f"[Parser] Done. Found {len(parsed_signals)} signals. Skipped {skipped} non-signal messages.")

    with open(config.PARSED_SIGNALS_FILE, "w", encoding="utf-8") as f:
        json.dump(parsed_signals, f, indent=2, ensure_ascii=False)

    print(f"[Parser] Saved to {config.PARSED_SIGNALS_FILE}")

if __name__ == "__main__":
    run()
