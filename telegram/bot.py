#!/usr/bin/env python3
"""Telegram query/push example for Sewage-Channel-Blockage-Prediction-Platform.

Standard library only. The platform is browser-only (data in
localStorage, no HTTP API), so the bot reads a backup JSON exported
from the platform on the operator's own machine. Never commit real
event data or backups to this public repository. The bot token is read
from the environment and never stored here. Only chat IDs in
TELEGRAM_ALLOWED_CHAT_IDS may query or subscribe. Risk figures here
are a simplified recurrence summary, not the platform model; inspection
suggestions require human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

BACKUP_PATH = Path(os.environ.get("SEWER_BACKUP_PATH", "sewer_backup.json"))
STATE_PATH = Path(os.environ.get("TELEGRAM_STATE_PATH", "telegram_subscriptions.json"))
PUSH_INTERVAL_SECS = int(os.environ.get("TELEGRAM_PUSH_INTERVAL_SECS", "3600"))
MAX_MESSAGE = 3900
ERROR_HINT = (f"請先在平台「資料備份與還原」匯出備份 JSON，放到 {BACKUP_PATH}"
              "（或設定 SEWER_BACKUP_PATH）；真實資料勿提交公開 repo。")
PUSH_TITLE = "🔔 污水下水道堵塞新事件"

HELP = """桃園污水下水道堵塞查詢 / Sewage blockage platform
/dashboard - 事件彙總（總數、溢流、行政區／樣態分布）
/records [關鍵字] - 搜尋事件（道路、管段、原因、行政區）
/risk - 再發關注清單（簡化統計，非平台模型）
/plan - 巡檢計畫狀態
/subscribe [行政區或關鍵字] - 訂閱新事件推播（去重，不補推）
/unsubscribe、/subscriptions - 取消／查看訂閱
/id - 顯示 chat id（設定白名單用）
也可直接輸入：儀表板、風險
資料來自本機匯出的備份 JSON；平台無 HTTP API。巡檢建議須人工覆核。"""


def allowed_chat_ids() -> set[str]:
    raw = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def is_authorized(chat_id: Any) -> bool:
    return str(chat_id) in allowed_chat_ids()


def clip(text: str) -> str:
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 20] + "\n…（已截斷）"



def load_backup() -> dict[str, Any]:
    data = json.loads(BACKUP_PATH.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"events": data, "rain": [], "plan": []}
    if not isinstance(data, dict):
        raise ValueError("backup JSON must be an object or event list")
    return {"events": data.get("events") or [],
            "rain": data.get("rain") or [],
            "plan": data.get("plan") or []}


def _event_text(e: dict[str, Any]) -> str:
    return " ".join(str(e.get(k) or "") for k in
                    ("district", "road", "pipeId", "cause", "type", "date"))


def format_event(e: dict[str, Any]) -> str:
    overflow = " ⚠️溢流" if e.get("overflow") == "是" else ""
    return (f"{e.get('date', '?')}｜{e.get('district', '')} {e.get('road', '')}"
            f"｜管段 {e.get('pipeId', '?')}｜{e.get('type', '其他')}{overflow}"
            + (f"\n  原因：{e['cause']}" if e.get("cause") else ""))


def dashboard_text(events: list[dict[str, Any]]) -> str:
    if not events:
        return "📊 堵塞事件彙總\n備份檔內尚無事件（平台預設空白，未載入示範資料）。"
    districts = Counter(str(e.get("district") or "未填") for e in events)
    types = Counter(str(e.get("type") or "其他") for e in events)
    overflow = sum(1 for e in events if e.get("overflow") == "是")
    latest = max(str(e.get("date") or "") for e in events)
    lines = [
        "📊 污水下水道堵塞事件彙總",
        f"總事件：{len(events)}｜溢流：{overflow}｜最新事件：{latest}",
        "行政區：" + "、".join(f"{k} {v}" for k, v in districts.most_common(6)),
        "樣態：" + "、".join(f"{k} {v}" for k, v in types.most_common()),
        "資料為本機備份快照；即時狀態以平台為準。",
    ]
    return clip("\n".join(lines))


def risk_text(events: list[dict[str, Any]], today: date | None = None,
              limit: int = 10) -> str:
    """Simplified recurrence summary (count + recency), not the platform model."""
    today = today or date.today()
    by_pipe: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in events:
        if e.get("pipeId"):
            by_pipe[str(e["pipeId"])].append(e)
    rows = []
    for pipe, group in by_pipe.items():
        dates = sorted(str(e.get("date") or "") for e in group if e.get("date"))
        if not dates:
            continue
        try:
            last = date.fromisoformat(dates[-1][:10])
        except ValueError:
            continue
        days_since = max(0, (today - last).days)
        score = min(100, len(group) * 15 + (30 if days_since <= 90 else
                                            15 if days_since <= 180 else 0)
                    + (10 if any(e.get("overflow") == "是" for e in group) else 0))
        sample = group[-1]
        rows.append((score, pipe, len(group), dates[-1], days_since,
                     sample.get("district", ""), sample.get("road", "")))
    if not rows:
        return "🎯 再發關注清單\n備份檔內尚無可分組事件。"
    rows.sort(reverse=True)
    lines = ["🎯 再發關注清單（簡化統計：次數＋近期＋溢流，非平台預測模型）"]
    for score, pipe, n, last, days_since, district, road in rows[:limit]:
        lines.append(f"關注度 {score}｜管段 {pipe}｜{district} {road}"
                     f"｜歷史 {n} 次｜最近 {last}（{days_since} 天前）")
    lines.append("正式預測與巡檢計畫請用平台模型並經人工覆核。")
    return clip("\n".join(lines))


def plan_text(plan: list[dict[str, Any]], limit: int = 10) -> str:
    if not plan:
        return "🗂️ 巡檢計畫\n備份檔內尚無巡檢計畫項目。"
    status = Counter(str(p.get("st") or "未填") for p in plan)
    lines = ["🗂️ 巡檢計畫：" + "、".join(f"{k} {v}" for k, v in status.items())]
    for p in plan[:limit]:
        lines.append(f"{p.get('date', '?')}｜管段 {p.get('pipeId', '?')}"
                     f"｜{p.get('road', '')}｜風險 {p.get('risk', '-')}"
                     f"｜{p.get('st', '')}")
    return clip("\n".join(lines))


def event_items(events: list[dict[str, Any]],
                keyword: str = "") -> list[dict[str, Any]]:
    items = []
    for e in events:
        if keyword and keyword not in _event_text(e):
            continue
        key = str(e.get("id") or hashlib.sha256(
            _event_text(e).encode("utf-8")).hexdigest()[:16])
        items.append({"id": key, "title": str(e.get("pipeId") or ""),
                      "body": format_event(e)})
    return items


def fetch_items(keyword: str = "") -> list[dict[str, Any]]:
    return event_items(load_backup()["events"], keyword)


def format_items(items: list[dict[str, Any]], heading: str, limit: int = 8) -> str:
    body = "\n".join(i["body"] for i in items[:limit])
    return clip(f"{heading}（{len(items)} 筆）\n{body}\n巡檢建議須人工覆核。")


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"subscriptions": {}}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"subscriptions": {}}
    if not isinstance(data.get("subscriptions"), dict):
        data["subscriptions"] = {}
    return data


def save_state(state: dict[str, Any]) -> None:
    tmp = STATE_PATH.with_suffix(STATE_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def subscribe(chat_id: Any, keyword: str, state: dict[str, Any]) -> str:
    items = fetch_items(keyword)
    state["subscriptions"][str(chat_id)] = {
        "keyword": keyword,
        "seen_ids": [str(i["id"]) for i in items],
    }
    save_state(state)
    return (f"已訂閱「{keyword or '全部'}」警戒推播"
            f"（目前 {len(items)} 項警戒作為基準，不補推；新出現警戒才推）。")


def new_push_messages(state: dict[str, Any]) -> list[tuple[str, str]]:
    """Return (chat_id, text) for newly appearing items; updates state."""
    messages: list[tuple[str, str]] = []
    changed = False
    for chat_id, sub in list(state.get("subscriptions", {}).items()):
        keyword = str(sub.get("keyword") or "")
        items = fetch_items(keyword)
        seen = set(sub.get("seen_ids") or [])
        fresh = [i for i in items if str(i["id"]) not in seen]
        if fresh:
            messages.append((chat_id, format_items(
                fresh, f"{PUSH_TITLE}（{keyword or '全部'}）")))
        sub["seen_ids"] = [str(i["id"]) for i in items]
        changed = True
    if changed:
        save_state(state)
    return messages


def handle_command(command: str, arg: str) -> str | None:
    if command == "/dashboard":
        return dashboard_text(load_backup()["events"])
    if command == "/records":
        events = load_backup()["events"]
        if arg:
            events = [e for e in events if arg in _event_text(e)]
        events = sorted(events, key=lambda e: str(e.get("date") or ""), reverse=True)
        if not events:
            return f"🔎 堵塞事件{('：' + arg) if arg else ''}\n查無符合事件。"
        lines = [f"🔎 堵塞事件（共 {len(events)} 筆，顯示 {min(8, len(events))}）"]
        lines += [format_event(e) for e in events[:8]]
        return clip("\n".join(lines))
    if command == "/risk":
        return risk_text(load_backup()["events"])
    if command == "/plan":
        return plan_text(load_backup()["plan"])
    return None


ALIASES = {"儀表板": "/dashboard", "風險": "/risk"}


def handle_text(chat_id: Any, text: str, state: dict[str, Any]) -> str:
    text = (text or "").strip()
    if text in {"/id", "id"}:
        return f"chat id: {chat_id}\n請將此值加入 TELEGRAM_ALLOWED_CHAT_IDS 後重新啟動。"
    if not is_authorized(chat_id):
        return "未授權的 chat。請先傳 /id，並由管理者加入白名單。"
    if text in ALIASES:
        text = ALIASES[text]
    parts = text.split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower() if parts else ""
    arg = parts[1].strip() if len(parts) > 1 else ""
    try:
        if command in {"/start", "/help"}:
            return HELP
        if command == "/subscribe":
            return subscribe(chat_id, arg, state)
        if command == "/unsubscribe":
            existed = state["subscriptions"].pop(str(chat_id), None) is not None
            save_state(state)
            return "已取消訂閱。" if existed else "目前沒有訂閱。"
        if command == "/subscriptions":
            sub = state["subscriptions"].get(str(chat_id))
            return f"目前訂閱：{sub.get('keyword') or '全部'}" if sub else "目前沒有訂閱。"
        result = handle_command(command, arg)
        if result is not None:
            return result
    except Exception as exc:  # keep bot alive; never echo token-bearing URLs
        return f"查詢失敗：{type(exc).__name__}。{ERROR_HINT}"
    return HELP


class Telegram:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send(self, chat_id: Any, text: str) -> None:
        self.call("sendMessage", {"chat_id": chat_id, "text": clip(text),
                                  "disable_web_page_preview": True})


def run_bot() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("TELEGRAM_BOT_TOKEN is required", file=sys.stderr)
        return 2
    if not allowed_chat_ids():
        print("TELEGRAM_ALLOWED_CHAT_IDS is empty; only /id will answer", file=sys.stderr)
    tg = Telegram(token)
    state = load_state()
    offset = 0
    next_push = time.monotonic() + PUSH_INTERVAL_SECS
    while True:
        try:
            data = tg.call("getUpdates", {"offset": offset, "timeout": 5})
            for update in data.get("result", []):
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                message = update.get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                if chat_id is not None and message.get("text"):
                    tg.send(chat_id, handle_text(chat_id, message["text"], state))
            if time.monotonic() >= next_push:
                for chat_id, text in new_push_messages(state):
                    if is_authorized(chat_id):
                        tg.send(chat_id, text)
                next_push = time.monotonic() + PUSH_INTERVAL_SECS
        except KeyboardInterrupt:
            return 0
        except Exception as exc:
            print(f"polling error: {type(exc).__name__}", file=sys.stderr)
            time.sleep(5)


def dry_run() -> int:
    backup = load_backup()
    print(dashboard_text(backup["events"]))
    print()
    print(risk_text(backup["events"]))
    return 0


def self_test() -> int:
    os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
    state: dict[str, Any] = {"subscriptions": {}}
    assert "未授權" in handle_text(999, "/dashboard", state)
    assert "123" in handle_text(123, "/id", state)
    events = [
        {"id": "e1", "date": "2026-12-01", "district": "桃園區", "road": "示範路",
         "pipeId": "P-001", "type": "油脂堵塞", "overflow": "是"},
        {"id": "e2", "date": "2026-12-20", "district": "桃園區", "road": "示範路",
         "pipeId": "P-001", "type": "油脂堵塞", "overflow": "否"},
    ]
    assert "總事件：2" in dashboard_text(events)
    assert "P-001" in risk_text(events, today=date(2026, 12, 25))
    items = event_items(events, "桃園區")
    assert [i["id"] for i in items] == ["e1", "e2"]
    print("self-test ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="offline logic test")
    parser.add_argument("--dry-run", action="store_true",
                        help="run the query path and print, no Telegram")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.dry_run:
        try:
            return dry_run()
        except Exception as exc:
            print(f"dry-run 失敗：{type(exc).__name__}。{ERROR_HINT}", file=sys.stderr)
            return 1
    return run_bot()


if __name__ == "__main__":
    raise SystemExit(main())
