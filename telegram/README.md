# Telegram 查詢與推播範例 / Telegram query & push example

以 Python 標準函式庫（免安裝套件）讀取操作者本機由平台匯出的備份 JSON，提供 Telegram 指令查詢與新事件訂閱推播。本平台為純前端應用（資料存瀏覽器 localStorage、無 HTTP API），bot 只能處理匯出檔；真實事件資料與備份 JSON 切勿提交公開 repo。`/risk` 為簡化再發統計，非平台預測模型，巡檢建議須人工覆核。

A standard-library-only Python example that reads a backup JSON exported from the platform on the operator's own machine, for Telegram queries and new-event subscription pushes. The platform is browser-only (localStorage, no HTTP API); never commit real event data or backups to a public repo. `/risk` is a simplified recurrence summary, not the platform model; inspection suggestions require human review.

## 安全 / Security

- Bot token 只從環境變數 `TELEGRAM_BOT_TOKEN` 讀取，**不要寫入 repo、不要貼到公開聊天室**。
- 只有 `TELEGRAM_ALLOWED_CHAT_IDS` 白名單內的 chat 可查詢與訂閱；未授權者僅能用 `/id` 取得自己的 chat id。
- 訂閱狀態存於本機 `telegram_subscriptions.json`（已列入 `telegram/.gitignore`），不含 token。

The token is read only from `TELEGRAM_BOT_TOKEN`; never commit it. Only allow-listed chat IDs can query or subscribe; others can only use `/id`.

## 啟動 / Run

向 BotFather 建立自己的 bot，然後：

```bash
export TELEGRAM_BOT_TOKEN='（向 BotFather 取得，勿寫入 repo）'
export TELEGRAM_ALLOWED_CHAT_IDS='（你的 chat id，多個以逗號分隔）'
python3 telegram/bot.py
```

不知道 chat id 時，先只設 token 啟動，對 bot 傳 `/id`，再把回覆值加入白名單並重新啟動。

可選環境變數：`SEWER_BACKUP_PATH`（備份 JSON 路徑，預設執行目錄 `sewer_backup.json`，已列入 `telegram/.gitignore`）、`TELEGRAM_PUSH_INTERVAL_SECS`（預設 3600 秒）、`TELEGRAM_STATE_PATH`。

## 指令 / Commands

| 指令 | 說明 |
|---|---|
| `/dashboard` | 事件彙總 |
| `/records [關鍵字]` | 搜尋事件 |
| `/risk` | 再發關注清單（簡化統計） |
| `/plan` | 巡檢計畫狀態 |
| `/subscribe [行政區或關鍵字]` | 訂閱新事件推播（以目前事件為基準，不補推） |
| `/unsubscribe、/subscriptions` | 取消／查看訂閱 |
| `/id` | 顯示 chat id |

也可直接輸入「儀表板」「風險」。

## 測試 / Test

```bash
python3 telegram/bot.py --self-test          # 離線邏輯測試
python3 -m unittest discover -s telegram -v  # 單元測試（含 mock 推播去重）
python3 telegram/bot.py --dry-run            # 執行查詢路徑並印出，不連 Telegram
```

## 限制 / Limitations

- 範例採 long polling、單機 JSON 狀態，適合個人／小規模使用；多人正式服務請改 webhook、資料庫與權限控管。
- 推播依事件 id 去重；備份檔未更新就不會有新事件推播。正式預測、熱區與巡檢計畫請用平台介面並經人工覆核；機關正式使用請改內網／私有部署與權限控管。
- Pushes de-duplicate by event ID; nothing new is pushed until the backup file is refreshed. Use the platform UI for official prediction and inspection planning, with human review.
