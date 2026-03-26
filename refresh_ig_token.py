#!/usr/bin/env python3
"""
refresh_ig_token.py - Instagramアクセストークンを月次リフレッシュ
"""
import json, requests, time
from pathlib import Path

cred_path = Path('/home/bizeny/.config/instagram/bizenyakiko_credentials.json')
cred = json.loads(cred_path.read_text())
token = cred['access_token']

r = requests.get('https://graph.instagram.com/refresh_access_token', params={
    'grant_type': 'ig_refresh_token',
    'access_token': token
})
data = r.json()

if 'access_token' in data:
    expires_in = data.get('expires_in', 5184000)
    cred['access_token'] = data['access_token']
    cred['token_updated_at'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    cred['token_expires_in'] = expires_in
    cred_path.write_text(json.dumps(cred, indent=2, ensure_ascii=False))
    print(f'✅ IGトークンリフレッシュ完了（有効期限: {expires_in // 86400}日）')
else:
    print(f'❌ リフレッシュ失敗: {data}')
    exit(1)
