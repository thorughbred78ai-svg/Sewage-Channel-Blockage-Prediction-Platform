---
name: sewage-channel-blockage-prediction
description: Use when the user asks to operate, test, deploy, or interpret this Taoyuan sewage-channel blockage prediction platform — e.g. recording historical blockage events, importing rain CSV or backup JSON, ranking pipes by recurrence risk over 30/60/90/180 days, drafting an inspection plan, or exporting events/audit data. Not a real-time sensor system and not a substitute for professional human judgement.
---

# Sewage Channel Blockage Prediction Platform（桃園市污水下水道堵塞預測平台）

## 用途 / Purpose

純前端單頁應用（`site/index.html`，無後端、無資料庫、無第三方 JS 套件相依；地圖頁才動態載入 Leaflet CDN 與底圖圖磚）。使用者在瀏覽器建檔歷史堵塞事件與日雨量，程式以本機統計模型（對數常態間隔分布＋季節、近 3 日雨量、頻率、嚴重度、管齡、溢流等因子）估計各管段再發機率與 0–100 風險分數，產出巡檢建議排行。資料僅存該瀏覽器 `localStorage`，不外送。

A static, browser-only single-page app. Historical blockage events and daily rainfall are stored in `localStorage`; a local statistical model estimates recurrence probability and a 0–100 risk score per pipe segment and ranks inspection candidates. No backend, no database, no data leaves the browser (except map tiles/CDN on the map page).

## 觸發情境 / When to use

- 「幫我跑／測試／部署堵塞預測平台」「匯入雨量 CSV／備份 JSON 格式是什麼」
- 「哪個管段未來 90 天再發風險最高」「幫我看匯出的備份／事件 CSV 並摘要」
- 修改 `site/index.html`、`tests/platform.test.mjs` 或 `templates/` 後需驗證。

不適用：即時水位／感測器監測、自動派工、未經人工覆核的正式行政決策。

## 安裝與啟動 / Install & run

無需安裝套件。任一靜態方式開啟即可：

```bash
# 直接以瀏覽器開啟
site/index.html

# 或用任意靜態伺服器（範例）
python3 -m http.server 8000 --directory site
# 開啟 http://127.0.0.1:8000/
```

測試（Node 20+，無相依套件）：

```bash
npm test   # node --test tests/platform.test.mjs
```

部署：推送 `main` 後 GitHub Actions（`.github/workflows/pages.yml`）先跑 `npm test`，通過才部署 `site/` 至 GitHub Pages。**Pages 為公開網站**，切勿提交真實事件、備份 JSON 或雨量檔（`.gitignore` 已擋 `*backup*.json`、`*events*.csv`，範本除外）。

## 介面說明 / Interface

**本專案不提供 HTTP API、CLI（除 `npm test`）或可 import 的函式庫。** 唯一介面是瀏覽器 UI 與檔案匯入／匯出，詳見 [docs/API.md](docs/API.md)。六個頁面（hash 路由）：`#dashboard` 儀表板、`#records` 事件建檔、`#map` GIS 點位地圖、`#prediction` 再發預測、`#audit` 稽核紀錄、`#backup` 備份與還原。

### 輸入範例 / Input example

備份 JSON（`templates/backup_example.json`，匯入會取代現有資料）：

```json
{ "version": 2,
  "events": [ { "date": "2026-01-15", "district": "桃園區", "road": "範例路一段",
    "pipeId": "EXAMPLE-001", "lat": 24.99, "lng": 121.30, "type": "油脂堵塞",
    "cause": "範例原因", "method": "高壓沖洗", "result": "已恢復通水",
    "age": 20, "dia": 300, "overflow": "否", "note": "" } ],
  "rain": [ { "date": "2026-01-14", "district": "桃園區", "mm": 12.5 } ],
  "plan": [] }
```

雨量 CSV（`templates/rain_template.csv`，表頭列會被略過，欄序固定）：

```csv
日期,行政區,雨量mm
2026-01-14,桃園區,12.5
```

### 輸出 / Outputs

- 預測頁：未來 30/60/90/180 天 Top 15 排行（風險、再發機率、80% 預測日期區間、可能樣態、資料充足度），可加入巡檢計畫（狀態：待覆核 → 已核可／退回 → 已完成，須人工覆核）。
- 匯出：`sewer_backup_YYYY-MM-DD.json`（version 2）、`events_YYYY-MM-DD.csv`（UTF-8 BOM、含 CSV 公式注入防護）、`audit.json`（最近 500 筆本機稽核）。
- 模型回溯驗證：對 ≥3 筆事件的管段以留一法估平均誤差與 80% 區間涵蓋率，僅供模型健檢。

## Agent 操作守則 / Agent guidance

1. 先確認資料來源與範圍；真實事件資料不要寫入 repo、不要上傳公開 Pages。
2. 解讀預測時一併報告樣本數與充足度（`grade`：≥6 高、4–5 中、3 低、<3 極低／資料不足）；單筆資料的估計主要來自全體先驗，不可當成精確預測。
3. 巡檢建議必須經人工覆核才生效；不要代為核可。
4. 修改程式後跑 `npm test`；介面行為（地圖、匯入對話框）需在瀏覽器實際確認，後端式檢查不能取代畫面驗證。
5. MCP：本專案**未內建 MCP server**，見 [mcp/README.md](mcp/README.md) 的建議映射（未隨專案發布／測試）。

## 限制與安全 / Limits & safety

- 資料只存在單一瀏覽器 `localStorage`（鍵：`sw2_ev`、`sw2_rain`、`sw2_aud`、`sw2_plan`）；清瀏覽器資料即遺失，請定期匯出備份。無帳號、無權限控管、稽核紀錄可被本機使用者竄改，不具不可竄改性。
- 表單會偵測疑似身分證字號／手機號碼並拒絕儲存，但這只是基本防呆；備註、原因欄仍勿填個資。覆核人員只填代號／職稱。
- 座標僅接受緯度 21.5–25.5、經度 119–122.5，超出者座標被清空（事件仍保留）；行政區為桃園 13 區下拉選單，匯入時行政區字串截斷至 10 字、不強制比對清單。
- 預測為統計估計，非感測器即時監測；雨量需人工匯入，系統不自動連網抓雨量。地圖底圖（國土測繪中心／OpenStreetMap）與 Leaflet CDN 需連網，失敗時退回內建向量圖。
- 正式機關使用應改內網／私有主機並導入登入與角色權限（見 README 治理提醒）。

## 雙語摘要 / Bilingual summary

- 中文：瀏覽器本機運算的桃園污水管段堵塞再發風險排行工具；輸入歷史事件與雨量，輸出風險分數、機率與巡檢建議，人工覆核後才生效。無 HTTP API、無 MCP server。
- English: A browser-local tool that ranks Taoyuan sewer segments by blockage-recurrence risk from historical events and rainfall, producing risk scores, probabilities, and inspection suggestions that require human approval. No HTTP API and no built-in MCP server.
