#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

STATE_PATH_DEFAULT = "/data/workspace/memory/bluesky-post-state.json"


def load_state(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except Exception:
        return {}


def save_state(path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_session(identifier: str, password: str) -> dict:
    req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        data=json.dumps({"identifier": identifier, "password": password}).encode("utf-8"),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def create_post(access_jwt: str, did: str, text: str) -> dict:
    payload = {
        "repo": did,
        "collection": "app.bsky.feed.post",
        "record": {
            "$type": "app.bsky.feed.post",
            "text": text,
            "createdAt": now_iso(),
        },
    }
    req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.createRecord",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "authorization": f"Bearer {access_jwt}",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    p = argparse.ArgumentParser(description="Post to Bluesky with cooldown guard")
    p.add_argument("--text", help="Post text")
    p.add_argument("--min-interval-seconds", type=int, default=900)
    p.add_argument("--state-path", default=STATE_PATH_DEFAULT)
    p.add_argument("--check", action="store_true", help="Only check cooldown; do not post")
    args = p.parse_args()

    state = load_state(args.state_path)
    last_ts = state.get("last_post_epoch")
    now = int(time.time())

    if isinstance(last_ts, (int, float)):
        wait = int(args.min_interval_seconds - (now - int(last_ts)))
        if wait > 0:
            print(json.dumps({
                "ok": False,
                "reason": "cooldown_active",
                "wait_seconds": wait,
                "last_post_utc": state.get("last_post_utc"),
                "min_interval_seconds": args.min_interval_seconds,
            }))
            return 2

    if args.check:
        print(json.dumps({"ok": True, "reason": "cooldown_clear", "min_interval_seconds": args.min_interval_seconds}))
        return 0

    if not args.text:
        print(json.dumps({"ok": False, "reason": "missing_text"}))
        return 1

    identifier = os.getenv("BLUESKY_IDENTIFIER")
    app_password = os.getenv("BLUESKY_APP_PASSWORD")
    if not identifier or not app_password:
        print(json.dumps({"ok": False, "reason": "missing_env", "required": ["BLUESKY_IDENTIFIER", "BLUESKY_APP_PASSWORD"]}))
        return 1

    if len(args.text) > 300:
        print(json.dumps({"ok": False, "reason": "text_too_long", "max": 300, "length": len(args.text)}))
        return 1

    try:
        sess = create_session(identifier, app_password)
        out = create_post(sess["accessJwt"], sess["did"], args.text)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(json.dumps({"ok": False, "reason": "http_error", "status": e.code, "body": body}))
        return 1
    except Exception as e:
        print(json.dumps({"ok": False, "reason": "exception", "error": str(e)}))
        return 1

    state.update({
        "last_post_epoch": now,
        "last_post_utc": now_iso(),
        "last_post_uri": out.get("uri"),
        "last_post_cid": out.get("cid"),
    })
    save_state(args.state_path, state)

    print(json.dumps({"ok": True, "uri": out.get("uri"), "cid": out.get("cid"), "min_interval_seconds": args.min_interval_seconds}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
