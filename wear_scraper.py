#!/usr/bin/env python3
"""
WEAR ガーリーコーデ スクレイパー
- SOCKSプロキシ経由（localhost:1080 = teddy経由日本IP）
- 人気順上位からランダムに1件選んでコーデ情報を返す
- 使用済みIDは wear_posted.json に記録して重複回避
"""
import json, re, sys, random, requests
from datetime import datetime, timedelta
from pathlib import Path

PROXIES = {'http': 'socks5h://localhost:1080', 'https': 'socks5h://localhost:1080'}
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36',
    'Accept-Language': 'ja,en-US;q=0.9',
}

# ガーリー系タグID一覧
TAG_IDS = {
    'girly': '2198',
    'feminine': '2201',
    'casual': '2200',
}

# 使用済みIDの記録ファイル（30日以上前のIDは自動削除）
POSTED_FILE = Path('/home/bizeny/workspace/data/wear_posted.json')
POSTED_KEEP_DAYS = 30


def load_posted() -> dict:
    """使用済みコーデID辞書を読み込む {id: iso_date}"""
    if not POSTED_FILE.exists():
        return {}
    try:
        return json.loads(POSTED_FILE.read_text())
    except Exception:
        return {}


def save_posted(posted: dict):
    """使用済みコーデID辞書を保存（30日以上前のIDを自動削除）"""
    cutoff = datetime.now() - timedelta(days=POSTED_KEEP_DAYS)
    cleaned = {
        k: v for k, v in posted.items()
        if datetime.fromisoformat(v) > cutoff
    }
    POSTED_FILE.parent.mkdir(parents=True, exist_ok=True)
    POSTED_FILE.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2))
    return cleaned


def mark_posted(coord_id: int):
    """コーデIDを使用済みに記録"""
    posted = load_posted()
    posted[str(coord_id)] = datetime.now().isoformat()
    save_posted(posted)


def fetch_coordinates(tag_id='2198', limit=30):
    """WEARからコーデ一覧を取得"""
    url = f'https://wear.jp/coordinate/?searchword_flag=1&tag_ids={tag_id}'
    resp = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=15)
    html = resp.text

    idx = html.find('__NEXT_DATA__')
    if idx < 0:
        return []
    start = html.index('>', idx) + 1
    end = html.index('</script>', start)
    data = json.loads(html[start:end])

    fallback = data.get('props', {}).get('pageProps', {}).get('fallback', {})
    key = list(fallback.keys())[0]
    tiles = fallback[key].get('content_tiles', [])

    results = []
    for tile in tiles:
        if tile.get('content_tile_type') != 'coordinate_tile':
            continue
        c = tile['coordinate_tile']['coordinate']
        member = c.get('member', {})
        results.append({
            'id': c.get('id'),
            'user_name': member.get('user_name', ''),
            'nick_name': member.get('nick_name', ''),
            'title': c.get('display_title', ''),
            'img_url': c.get('image', {}).get('url_1000', ''),
            'wear_url': c.get('url', ''),
            'is_wearista': member.get('is_wearista', False),
        })
        if len(results) >= limit:
            break

    return results


def fetch_instagram_id(wear_username):
    """WEARユーザーページからInstagram IDを取得"""
    url = f'https://wear.jp/{wear_username}/'
    try:
        resp = requests.get(url, headers=HEADERS, proxies=PROXIES, timeout=10)
        hits = re.findall(r'instagram\.com/([^/"\'\\]+)', resp.text)
        hits = [h for h in hits if h not in ('wear_official',) and not h.startswith('_')]
        seen = []
        for h in hits:
            if h not in seen:
                seen.append(h)
        return seen[0] if seen else None
    except Exception:
        return None


def pick_one(tag_id='2198', prefer_wearista=True):
    """未使用のコーデを1件選んでIG IDも付与して返す"""
    coords = fetch_coordinates(tag_id, limit=30)
    if not coords:
        return None

    posted = load_posted()

    # 使用済みIDを除外
    unused = [c for c in coords if str(c['id']) not in posted]
    if not unused:
        # 全件使用済みならポストを全リセットして再取得
        print('⚠️ 全件使用済み。履歴をリセットして再選択します', file=sys.stderr)
        save_posted({})
        unused = coords

    # ウェアリスタ優先
    wearistas = [c for c in unused if c['is_wearista']]
    pool = wearistas if (prefer_wearista and wearistas) else unused
    coord = random.choice(pool[:10])

    # Instagram IDを取得
    ig_id = fetch_instagram_id(coord['user_name'])
    coord['instagram_id'] = ig_id

    return coord


if __name__ == '__main__':
    tag_id = sys.argv[1] if len(sys.argv) > 1 else '2198'
    result = pick_one(tag_id)
    if result:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print('{}')
        sys.exit(1)
