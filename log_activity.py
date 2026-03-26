#!/usr/bin/env python3
"""活動ログに1件追記する。3日分を超えた古いエントリは削除する。"""
import json, sys, os
from datetime import datetime, timezone, timedelta

LOG_PATH = os.path.expanduser("~/workspace/logs/activity_log.jsonl")
JST = timezone(timedelta(hours=9))
KEEP_DAYS = 3

def add_entry(message):
    now = datetime.now(JST)
    entry = {
        "timestamp": now.isoformat(),
        "message": message,
    }
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

    # 既存ログを読んで3日以内のものだけ残す
    cutoff = now - timedelta(days=KEEP_DAYS)
    entries = []
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                    ts = datetime.fromisoformat(e["timestamp"])
                    if ts > cutoff:
                        entries.append(e)
                except Exception:
                    pass

    entries.append(entry)

    with open(LOG_PATH, "w") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    print(f"✅ ログ追記: {now.strftime('%m/%d %H:%M')} {message}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 log_activity.py 'メッセージ'")
        sys.exit(1)
    add_entry(" ".join(sys.argv[1:]))
