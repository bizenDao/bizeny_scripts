#!/usr/bin/env python3
"""フォロワー数確認 → 差分計算 → Telegram通知（Linux cron用）"""
import json, requests, datetime
from pathlib import Path

CREDS   = Path.home() / '.config/instagram/bizenyakiko_credentials.json'
STATE   = Path.home() / 'logs/ig_followers_state.json'
TG_CONF = Path.home() / '.openclaw/openclaw.json'
MASTER  = '8579868590'
HINO    = '7107850192'

def tg_send(token, chat_id, text):
    requests.post(f'https://api.telegram.org/bot{token}/sendMessage',
                  data={'chat_id': chat_id, 'text': text}, timeout=10)

def main():
    creds = json.load(open(CREDS))
    token_ig = creds['access_token']
    ig_id    = creds['ig_account_id']

    # フォロワー数取得
    r = requests.get(
        f'https://graph.instagram.com/v21.0/{ig_id}',
        params={'fields': 'followers_count', 'access_token': token_ig},
        timeout=15
    )
    data = r.json()
    current = data.get('followers_count', 0)

    # 前回との差分
    prev = 0
    if STATE.exists():
        prev = json.load(open(STATE)).get('followers_count', 0)
    diff = current - prev

    # 状態ファイル更新
    STATE.parent.mkdir(exist_ok=True)
    json.dump({'followers_count': current, 'updated_at': datetime.datetime.utcnow().isoformat()},
              open(STATE, 'w'))

    # メッセージ作成
    sign = f'+{diff}' if diff > 0 else str(diff)
    msg = f'📊 @bizenyakiko フォロワー確認（JST {datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%m/%d %H:%M")}）\n\n現在: {current:,}人（{sign}人）'
    if diff > 0:
        msg += '\n\n新規フォロワーがいます！DMのご対応をお願いします🙏'

    tg_token = json.load(open(TG_CONF))['channels']['telegram']['botToken']
    tg_send(tg_token, MASTER, msg)
    tg_send(tg_token, HINO, msg)
    print(msg)

if __name__ == '__main__':
    main()
