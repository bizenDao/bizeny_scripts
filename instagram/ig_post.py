#!/usr/bin/env python3
"""Instagram投稿スクリプト - テディ用"""

import json
import sys
import os
import shutil
import time
import requests
import argparse
from pathlib import Path

TELEGRAM_MASTER = "8579868590"
TELEGRAM_BOT_TOKEN_PATH = os.path.expanduser("~/.config/telegram/bot_token")

LOG_PATH = os.path.expanduser("~/workspace/logs/ig_post_history.jsonl")
DASHBOARD_SCRIPT = os.path.expanduser("~/workspace/scripts/generate_schedule.py")

def _record_post(media_id, account, caption, post_type="single"):
    """投稿履歴をJSONLに記録してダッシュボードを更新する"""
    import datetime
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "media_id": media_id,
        "account": account,
        "type": post_type,
        "caption_preview": caption[:50] if caption else "",
    }
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    # ダッシュボード更新
    try:
        import subprocess
        subprocess.run(["python3", DASHBOARD_SCRIPT], timeout=30, capture_output=True)
    except Exception as e:
        print(f"⚠️ ダッシュボード更新失敗: {e}")

def _telegram_notify(message):
    """マスターにTelegram通知を送る"""
    try:
        with open(TELEGRAM_BOT_TOKEN_PATH) as f:
            token = f.read().strip()
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": TELEGRAM_MASTER, "text": message},
            timeout=10,
        )
    except Exception as e:
        print(f"⚠️ Telegram通知失敗: {e}")

def _get_media_count(user_id, token):
    """現在のmedia_countを取得する"""
    try:
        resp = requests.get(
            f"https://graph.instagram.com/v22.0/{user_id}",
            params={"fields": "media_count", "access_token": token},
            timeout=10,
        )
        return resp.json().get("media_count", None)
    except Exception:
        return None

def _publish_with_check(user_id, token, creation_id, acct_name, label=""):
    """publishを試みてエラー時にmedia_countで成功/失敗を判定する"""
    count_before = _get_media_count(user_id, token)

    resp = requests.post(
        f"https://graph.instagram.com/v22.0/{user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
    )
    result = resp.json()

    if "id" in result:
        media_id = result["id"]
        print(f"✅ {label}投稿成功! media_id: {media_id} (account: {acct_name})")
        return media_id

    # エラー発生 → 60秒待ってmedia_countで判定
    error_info = result.get("error", {})
    print(f"⚠️ publishエラー: {result} — 60秒後にmedia_countで確認します...")
    time.sleep(60)

    count_after = _get_media_count(user_id, token)
    if count_before is not None and count_after is not None and count_after > count_before:
        # 投稿成功していた
        media_id = creation_id
        msg = f"⚠️ IG投稿: エラー({error_info.get('code','?')})が出ましたが、media_countが{count_before}→{count_after}に増加したため投稿成功と判定しました。フィードをご確認ください。(account: {acct_name})"
        print(msg)
        _telegram_notify(msg)
        return media_id
    else:
        # 本当に失敗 → 再投稿
        print("❌ media_count変化なし → 投稿失敗。再投稿します...")
        resp2 = requests.post(
            f"https://graph.instagram.com/v22.0/{user_id}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
        )
        result2 = resp2.json()
        if "id" in result2:
            media_id = result2["id"]
            msg = f"⚠️ IG投稿: 1回目失敗後に再投稿しました。2重投稿の可能性があります。フィードをご確認ください。media_id: {media_id} (account: {acct_name})"
            print(msg)
            _telegram_notify(msg)
            return media_id
        else:
            print(f"❌ 再投稿も失敗: {result2}")
            sys.exit(1)

CRED_PATHS = {
    "teddy": os.path.expanduser("~/.config/instagram/credentials.json"),
    "bizenyakiko": os.path.expanduser("~/.config/instagram/bizenyakiko_credentials.json"),
}
DEFAULT_ACCOUNT = "bizenyakiko"
IMAGE_DIR = os.path.expanduser("~/projects/bizeny/images/ig_hosting")
DEFAULT_IMAGE_HOST = "https://bizeny.bon-soleil.com/images/ig_hosting"

def load_credentials(account=None):
    account = account or DEFAULT_ACCOUNT
    cred_path = CRED_PATHS.get(account, CRED_PATHS[DEFAULT_ACCOUNT])
    with open(cred_path) as f:
        creds = json.load(f)
    # Normalize key names
    if "ig_user_id" not in creds and "user_id" in creds:
        creds["ig_user_id"] = creds["user_id"]
    if "image_host" not in creds:
        creds["image_host"] = DEFAULT_IMAGE_HOST
    creds["_path"] = cred_path
    creds["_account"] = account
    return creds

FOOTER = ""


def _host_image(image_path: str, image_host: str):
    """画像をWebサーバーにコピーしURLを返す"""
    os.makedirs(IMAGE_DIR, exist_ok=True)
    filename = Path(image_path).name
    dest = os.path.join(IMAGE_DIR, filename)
    if os.path.abspath(image_path) != os.path.abspath(dest):
        shutil.copy2(image_path, dest)
        os.chmod(dest, 0o644)
    from urllib.parse import quote
    return f"{image_host}/{quote(filename)}", dest


def _wait_container(container_id: str, token: str, label: str = ""):
    """コンテナがFINISHEDになるまで待つ"""
    import time
    for i in range(10):
        time.sleep(3)
        status_resp = requests.get(
            f"https://graph.instagram.com/v22.0/{container_id}",
            params={"fields": "status_code", "access_token": token},
        )
        status_data = status_resp.json()
        status_code = status_data.get("status_code", "UNKNOWN")
        print(f"⏳ {label}ステータス: {status_code} ({i+1}/10)")
        if status_code == "FINISHED":
            return True
        if status_code == "ERROR":
            print(f"❌ メディア処理エラー: {status_data}")
            return False
    return False


def post_image(image_path: str, caption: str, account=None):
    """画像をInstagramに投稿する"""
    if FOOTER not in caption:
        caption = caption.rstrip() + FOOTER
    creds = load_credentials(account)
    token = creds["access_token"]
    user_id = creds["ig_user_id"]
    image_host = creds["image_host"]
    acct_name = creds["_account"]

    image_url, dest = _host_image(image_path, image_host)
    print(f"📸 画像URL: {image_url}")

    resp = requests.post(
        f"https://graph.instagram.com/v22.0/{user_id}/media",
        data={"image_url": image_url, "caption": caption, "access_token": token},
    )
    resp.raise_for_status()
    container = resp.json()
    if "id" not in container:
        print(f"❌ コンテナ作成失敗: {container}")
        sys.exit(1)

    creation_id = container["id"]
    print(f"📦 コンテナ作成: {creation_id}")

    if not _wait_container(creation_id, token):
        sys.exit(1)

    media_id = _publish_with_check(user_id, token, creation_id, acct_name)
    _record_post(media_id, acct_name, caption, "single")
    if os.path.abspath(image_path) != os.path.abspath(dest) and os.path.exists(dest):
        os.remove(dest)
    return media_id


def post_carousel(image_paths: list, caption: str, account=None):
    """カルーセル（複数画像）をInstagramに投稿する"""
    if FOOTER not in caption:
        caption = caption.rstrip() + FOOTER
    creds = load_credentials(account)
    token = creds["access_token"]
    user_id = creds["ig_user_id"]
    image_host = creds["image_host"]
    acct_name = creds["_account"]

    # Step 1: Create individual media containers (no caption)
    child_ids = []
    dests = []
    for i, img_path in enumerate(image_paths):
        image_url, dest = _host_image(img_path, image_host)
        dests.append(dest)
        print(f"📸 [{i+1}/{len(image_paths)}] {image_url}")

        resp = requests.post(
            f"https://graph.instagram.com/v22.0/{user_id}/media",
            data={"image_url": image_url, "is_carousel_item": "true", "access_token": token},
        )
        resp.raise_for_status()
        container = resp.json()
        if "id" not in container:
            print(f"❌ コンテナ作成失敗 [{i+1}]: {container}")
            sys.exit(1)
        child_ids.append(container["id"])
        print(f"📦 子コンテナ [{i+1}]: {container['id']}")

    # Wait for all children
    for i, cid in enumerate(child_ids):
        if not _wait_container(cid, token, f"[{i+1}] "):
            sys.exit(1)

    # Step 2: Create carousel container
    resp = requests.post(
        f"https://graph.instagram.com/v22.0/{user_id}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": token,
        },
    )
    resp.raise_for_status()
    carousel = resp.json()
    if "id" not in carousel:
        print(f"❌ カルーセルコンテナ作成失敗: {carousel}")
        sys.exit(1)
    carousel_id = carousel["id"]
    print(f"🎠 カルーセルコンテナ: {carousel_id}")

    if not _wait_container(carousel_id, token, "カルーセル"):
        sys.exit(1)

    # Step 3: Publish
    media_id = _publish_with_check(user_id, token, carousel_id, acct_name, "カルーセル")
    _record_post(media_id, acct_name, caption, "carousel")

    # Cleanup hosted images
    for dest in dests:
        if os.path.exists(dest):
            os.remove(dest)
    return media_id


def refresh_token(account=None):
    """長期トークンをリフレッシュする（60日ごと）"""
    creds = load_credentials(account)
    token = creds["access_token"]

    resp = requests.get(
        "https://graph.instagram.com/refresh_access_token",
        params={
            "grant_type": "ig_refresh_token",
            "access_token": token,
        },
    )
    resp.raise_for_status()
    result = resp.json()

    if "access_token" not in result:
        print(f"❌ リフレッシュ失敗: {result}")
        sys.exit(1)

    creds["access_token"] = result["access_token"]
    creds["token_expires_in"] = result.get("expires_in", 0)
    from datetime import datetime, timezone
    creds["token_updated_at"] = datetime.now(timezone.utc).isoformat()

    cred_path = creds.get("_path", CRED_PATHS.get(account or DEFAULT_ACCOUNT))
    # Remove internal keys before saving
    save_creds = {k: v for k, v in creds.items() if not k.startswith("_")}
    with open(cred_path, "w") as f:
        json.dump(save_creds, f, indent=2)

    print(f"✅ トークンリフレッシュ成功! 有効期限: {result.get('expires_in', 0) // 86400}日")
    return result["access_token"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Instagram投稿スクリプト")
    parser.add_argument("--account", "-a", choices=list(CRED_PATHS.keys()), default=DEFAULT_ACCOUNT, help="アカウント")
    sub = parser.add_subparsers(dest="command")

    post_cmd = sub.add_parser("post", help="画像を投稿（1枚）")
    post_cmd.add_argument("image", help="画像ファイルパス")
    post_cmd.add_argument("caption", help="キャプション")

    carousel_cmd = sub.add_parser("carousel", help="カルーセル投稿（複数枚）")
    carousel_cmd.add_argument("images", nargs="+", help="画像ファイルパス（2-10枚）")
    carousel_cmd.add_argument("--caption", "-c", required=True, help="キャプション")

    sub.add_parser("refresh", help="アクセストークンをリフレッシュ")
    sub.add_parser("profile", help="プロフィール情報を表示")

    args = parser.parse_args()

    if args.command == "post":
        post_image(args.image, args.caption, account=args.account)
    elif args.command == "carousel":
        if len(args.images) < 2:
            print("❌ カルーセルには2枚以上必要です")
            sys.exit(1)
        post_carousel(args.images, args.caption, account=args.account)
    elif args.command == "refresh":
        refresh_token(account=args.account)
    elif args.command == "profile":
        creds = load_credentials(args.account)
        resp = requests.get(
            f"https://graph.instagram.com/v22.0/{creds['ig_user_id']}",
            params={
                "fields": "id,username,name,biography,profile_picture_url,followers_count,follows_count,media_count",
                "access_token": creds["access_token"],
            },
        )
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
    else:
        parser.print_help()
