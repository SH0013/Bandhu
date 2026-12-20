"""Filter a WhatsApp chat export (.txt) for a specific speaker and summarize patterns.

Usage:
    python scripts/filter_pappa_chat.py --input path/to/_chat.txt --speaker "Speaker Name" --persona-id my_persona
    python scripts/filter_pappa_chat.py --input path/to/_chat.txt --speaker "Speaker Name" --before 2026-01-01
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SKIP_MARKERS = (
    "<attached:",
    "<Media omitted>",
    "Missed video call",
    "Missed voice call",
    "Messages and calls are end-to-end",
    "You pinned a message",
    "deleted this message",
    "This message was deleted",
    "Voice call,",
    "Video call,",
)

# Matches iOS ("[YYYY-MM-DD, HH:MM:SS] Name: Msg" or "[DD/MM/YY, HH:MM:SS] Name: Msg")
# and Android ("DD/MM/YYYY, HH:MM - Name: Msg")
LINE_PATTERNS = (
    re.compile(r"\[(\d{4}-\d{2}-\d{2}),?\s*([^\]]+)\]\s*([^:]+):\s*(.*)"),
    re.compile(r"\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s*([^\]]+)\]\s*([^:]+):\s*(.*)"),
    re.compile(r"(\d{1,2}/\d{1,2}/\d{2,4}),?\s*([0-9:]+\s*(?:AM|PM|am|pm)?)\s*-\s*([^:]+):\s*(.*)"),
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Filter a WhatsApp chat export for one speaker.")
    parser.add_argument("--input", required=True, help="Path to exported WhatsApp _chat.txt file")
    parser.add_argument("--speaker", required=True, help="Substring matching the target speaker's name")
    parser.add_argument("--persona-id", default="custom_persona", help="Output folder under data/personas/")
    parser.add_argument("--before", default=None, help="Optional YYYY-MM-DD cutoff date (ISO exports only)")
    args = parser.parse_args()

    raw_chat_path = Path(args.input)
    if not raw_chat_path.exists():
        sys.exit(f"File not found: {raw_chat_path}")

    content = raw_chat_path.read_text(encoding="utf-8", errors="replace")
    target_messages: list[dict[str, str]] = []
    other_messages: list[dict[str, str]] = []
    dialogue_pairs: list[dict[str, str]] = []

    last_role: str | None = None
    last_msg: str | None = None

    for line in content.splitlines():
        match = None
        for pat in LINE_PATTERNS:
            match = pat.search(line)
            if match:
                break
        if not match:
            continue

        dt, time_str, sender, msg = match.groups()
        if args.before and re.match(r"^\d{4}-\d{2}-\d{2}$", dt) and dt > args.before:
            continue

        sender = sender.strip()
        msg = msg.strip()
        if not msg or any(marker in msg for marker in SKIP_MARKERS):
            continue

        if args.speaker.lower() in sender.lower():
            target_messages.append({"date": dt, "time": time_str, "text": msg})
            if last_role == "other" and last_msg:
                dialogue_pairs.append({"user": last_msg, "speaker": msg, "date": dt})
            last_role = "target"
            last_msg = msg
        else:
            other_messages.append({"date": dt, "time": time_str, "text": msg})
            last_role = "other"
            last_msg = msg

    print(f"Target speaker turns ({args.speaker}): {len(target_messages)}")
    print(f"Other speaker turns: {len(other_messages)}")
    print(f"Dialogue pairs extracted: {len(dialogue_pairs)}")

    out_dir = Path("data/personas") / args.persona_id / "chat_exports"
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "extracted_messages.txt").write_text(
        "\n".join(m["text"] for m in target_messages),
        encoding="utf-8",
    )
    (out_dir / "analysis.json").write_text(
        json.dumps(
            {
                "speaker": args.speaker,
                "cutoff_date": args.before,
                "total_turns": len(target_messages),
                "dialogue_samples": dialogue_pairs[:50],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Saved filtered chat export to {out_dir}")


if __name__ == "__main__":
    main()
