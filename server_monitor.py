#!/usr/bin/env python3
"""サーバープロセス監視レポート生成スクリプト"""
import subprocess
import json
import os
import re
from datetime import datetime, timezone, timedelta

JST = timezone(timedelta(hours=9))

def get_memory_info():
    result = subprocess.run(['free', '-b'], capture_output=True, text=True)
    lines = result.stdout.strip().splitlines()
    mem_line = lines[1].split()
    swap_line = lines[2].split()
    total = int(mem_line[1])
    used = int(mem_line[2])
    free = int(mem_line[3])
    available = int(mem_line[6])
    swap_total = int(swap_line[1])
    swap_used = int(swap_line[2])
    return {
        "total": total, "used": used, "free": free,
        "available": available, "swap_total": swap_total, "swap_used": swap_used,
        "pct": round(used / total * 100, 1)
    }

def get_top_processes(n=5):
    result = subprocess.run(
        ['ps', 'aux', '--sort=-%mem'],
        capture_output=True, text=True
    )
    lines = result.stdout.strip().splitlines()[1:]  # skip header
    procs = []
    for line in lines[:n]:
        parts = line.split(None, 10)
        if len(parts) < 11:
            continue
        cmd = parts[10][:60]
        procs.append({
            "cpu": parts[2], "mem_pct": parts[3],
            "rss_kb": int(parts[5]),
            "cmd": cmd
        })
    return procs

def label_process(cmd):
    if 'openclaw' in cmd or 'gateway' in cmd.lower():
        return "openclaw-gateway"
    if 'uvicorn' in cmd:
        port = re.search(r'port[: ]+(\d+)', cmd)
        return f"uvicorn {port.group(0) if port else 'api'}"
    if 'tailscale' in cmd:
        return "tailscaled"
    if 'python' in cmd:
        m = re.search(r'python\S*\s+(\S+)', cmd)
        return f"python {m.group(1) if m else 'app'}"
    return cmd[:40]

def format_bytes(b):
    gb = b / 1024**3
    if gb >= 1:
        return f"{gb:.1f}GB"
    mb = b / 1024**2
    return f"{mb:.0f}MB"

def build_report():
    now = datetime.now(JST)
    mem = get_memory_info()
    procs = get_top_processes(5)

    swap_str = f"{format_bytes(mem['swap_used'])} / {format_bytes(mem['swap_total'])}" if mem['swap_total'] > 0 else "0B（未使用）"

    status = "✅ 正常" if mem['pct'] < 80 else "⚠️ 注意" if mem['pct'] < 90 else "🚨 警告"

    lines = [
        f"🖥️ サーバープロセス監視レポート",
        f"📅 {now.strftime('%Y-%m-%d %H:%M')} JST",
        "",
        "メモリ使用状況:",
        f"  Total:     {format_bytes(mem['total'])}",
        f"  Used:      {format_bytes(mem['used'])} ({mem['pct']}%)",
        f"  Free:      {format_bytes(mem['free'])}",
        f"  Available: {format_bytes(mem['available'])}",
        f"  Swap:      {swap_str}",
        "",
        "メモリ使用量トップ5:",
    ]

    for i, p in enumerate(procs, 1):
        rss_fmt = format_bytes(p['rss_kb'] * 1024)
        lbl = label_process(p['cmd'])
        lines.append(f"  {i}. {lbl} ({p['mem_pct']}%, {rss_fmt})")

    lines += [
        "",
        f"{status}",
        f"• メモリ使用率{mem['pct']}%",
        "• スワップ未使用" if mem['swap_used'] == 0 else f"• スワップ使用中: {format_bytes(mem['swap_used'])}",
    ]

    return "\n".join(lines)

if __name__ == "__main__":
    print(build_report())
