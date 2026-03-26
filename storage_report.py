#!/usr/bin/env python3
"""EC2ストレージ状況レポート生成スクリプト"""
import subprocess
import os
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))

def get_disk_usage():
    result = subprocess.run(['df', '-B1', '/'], capture_output=True, text=True)
    line = result.stdout.strip().splitlines()[1].split()
    total = int(line[1])
    used = int(line[2])
    free = int(line[3])
    pct = round(used / total * 100, 1)
    return {"total": total, "used": used, "free": free, "pct": pct}

def get_dir_sizes():
    home = os.path.expanduser("~")
    dirs = [
        ("openclaw",    f"{home}/.nvm/versions/node"),
        ("backup",      f"{home}/backup"),
        ("www",         "/var/www"),
        ("workspace",   f"{home}/workspace"),
        ("rag",         f"{home}/rag"),
        ("charsheets",  f"{home}/workspace/HR/charsheets"),
        ("generates",   f"{home}/generates"),
    ]
    results = []
    for name, path in dirs:
        if not os.path.exists(path):
            continue
        try:
            r = subprocess.run(
                ['du', '-sb', path],
                capture_output=True, text=True, timeout=15
            )
            size = int(r.stdout.split()[0])
            results.append((name, size))
        except Exception:
            pass
    results.sort(key=lambda x: x[1], reverse=True)
    return results

def format_bytes(b):
    gb = b / 1024**3
    if gb >= 1:
        return f"{gb:.1f}GB"
    mb = b / 1024**2
    return f"{mb:.0f}MB"

def build_report():
    now = datetime.now(JST)
    disk = get_disk_usage()
    dirs = get_dir_sizes()

    total_gb = disk['total'] / 1024**3
    used_gb = disk['used'] / 1024**3
    free_gb = disk['free'] / 1024**3

    if disk['pct'] < 60:
        status = "🟢 まだ余裕あり"
    elif disk['pct'] < 80:
        status = "🟡 やや注意"
    else:
        status = "🔴 残り少ない"

    lines = [
        f"💾 EC2ストレージ状況レポート",
        f"📅 {now.strftime('%Y-%m-%d %H:%M')} JST",
        "",
        "全体:",
        f"  {total_gb:.0f}GB中 {used_gb:.1f}GB使用（{disk['pct']}%）",
        f"  残り: {free_gb:.1f}GB",
        "",
        "主要ディレクトリサイズ:",
    ]

    for i, (name, size) in enumerate(dirs[:7], 1):
        lines.append(f"  {i}. {name} — {format_bytes(size)}")

    lines += [
        "",
        f"評価:",
        f"  {status}（{disk['pct']}%使用）",
    ]

    if disk['pct'] >= 80:
        lines.append("  ⚠️ ストレージ残量に注意してください！")

    return "\n".join(lines)

if __name__ == "__main__":
    print(build_report())
