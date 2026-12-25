# API 與介面盤點 / Interface inventory

> 依實際程式碼盤點（`site/index.html`、`package.json`、`tests/platform.test.mjs`、`templates/`、`.github/workflows/pages.yml`）。未列出的介面即不存在，請勿假設。

## 總覽 / Summary

| 介面類型 | 是否提供 | 說明 |
|---|---|---|
| HTTP API（本專案提供） | **否** | 無後端伺服器、無 endpoint、無 webhook |
| CLI | 僅 `npm test` | Node 20+ 執行 `node --test tests/platform.test.mjs`；無其他指令、無參數 |
| 可 import 函式庫 | **否** | 邏輯全在 `site/index.html` 內嵌 `<script>`，未 export；測試以字串擷取方式取用內部函式，屬測試手法非公開 API |
| 瀏覽器 UI | 是 | 六頁 hash 路由，見下 |
| 檔案匯入／匯出 | 是 | 備份 JSON、雨量 CSV 匯入；JSON／CSV／稽核 JSON 匯出 |
| 外部網路請求 | 僅地圖頁 | Leaflet 1.9.4 CDN（cdnjs）、國土測繪中心 WMTS 圖磚、OpenStreetMap 圖磚；無 API key |

## 瀏覽器 UI / Browser UI

| Hash | 頁面 | 功能 |
|---|---|---|
| `#dashboard` | 儀表板 | 總事件／本月／溢流／高風險（≥50）KPI、樣態與行政區分布、近 12 月趨勢、AI 風險 Top 5（90 天） |
| `#records` | 歷史堵塞事件建檔 | 事件新增／編輯／刪除、搜尋（道路／識別碼／原因／行政區）與樣態篩選（清單顯示最新 60 筆）、雨量手動新增／CSV 匯入／清除 |
| `#map` | GIS 歷史點位地圖 | 事件點位、空間熱區（≥3 個座標點才計算）、高風險 Top 10 紅圈、底圖切換；Leaflet 載入失敗退回內建 SVG 向量圖 |
| `#prediction` | 再發預測 | 未來 30/60/90/180 天 Top 15 排行、單點詳情、巡檢計畫（待覆核→已核可／退回→已完成）、模型回溯驗證 |
| `#audit` | 稽核紀錄 | 本機最近 500 筆操作紀錄，可匯出 `audit.json` |
| `#backup` | 資料備份與還原 | 匯出 JSON／CSV、載入虛構示範資料、清除全部、匯入 JSON 備份（取代現有資料） |

預設空白資料，不自動載入示範資料（測試有斷言保護）。

## 資料格式 / Data formats

### 事件（event）

| 欄位 | 型別 | 必填 | 驗證／正規化（`clean()`） |
|---|---|---|---|
| `date` | string `YYYY-MM-DD` | 是 | 格式與日期有效性檢查，否則整筆丟棄 |
| `district` | string | 是 | 截斷 10 字；UI 為桃園 13 區下拉 |
| `pipeId` | string | 是 | 截斷 40 字並 trim；同一 `pipeId` 視為同一管段分組預測 |
| `road` / `cause` | string | 否 | 截斷 100 字 |
| `lat` / `lng` | number | 否 | 僅接受 21.5–25.5 / 119–122.5，超出清空為 `null` |
| `type` | enum | 否 | `油脂堵塞`、`樹根入侵`、`異物堵塞`、`管線破損`、`淤泥累積`、`其他`；非法值改 `其他` |
| `method` / `result` | string | 否 | 截斷 20 字；UI 結果選項：已恢復通水／部分改善／待後續處理／需追蹤處理 |
| `age` | number | 否 | 0 < age ≤ 150（年），否則 `null` |
| `dia` | number | 否 | 管徑 mm，上限 5000；UI 選項 150–800 |
| `overflow` | `是`／`否`／`""` | 否 | 其他值改 `""` |
| `note` | string | 否 | 截斷 300 字 |
| `id` | string | 否 | 符合 `[\w-]{1,40}` 才保留，否則自動產生 |

表單儲存前以 `hasPII()` 檢查 road/cause/note/method 是否含疑似身分證字號或手機號碼，命中拒絕儲存（匯入路徑不做此檢查，匯入前請自行確認無個資）。

### 雨量（rain）

`{ "date": "YYYY-MM-DD", "district": "桃園區", "mm": 12.5 }`；`mm` 須 0–1500，保留最後 5000 筆（`cleanRain()`）。CSV 匯入欄序固定為 `日期,行政區,雨量mm`，以第一欄是否為日期開頭判別資料列（表頭自動略過），範本見 `templates/rain_template.csv`。近 3 日同行政區雨量合計最高使再發機率上調 20%（80mm 封頂比例）。

### 備份 JSON（匯入／匯出）

```json
{ "version": 2, "events": [ /* event[] */ ], "rain": [ /* rain[] */ ], "plan": [ /* 巡檢計畫 */ ] }
```

匯入也接受純 event 陣列。匯入前顯示有效筆數並要求確認，確認後**取代**現有事件（有 rain/plan 才一併取代，plan 截斷 500 筆）。範本：`templates/backup_blank.json`（0 筆）、`templates/backup_example.json`（1 筆虛構範例）。

巡檢計畫項目：`{ id, pipeId, road, date（建議日）, risk, st（待覆核／已核可／退回／已完成）, by（覆核代號） }`。

### 匯出檔案

| 檔名 | 內容 |
|---|---|
| `sewer_backup_YYYY-MM-DD.json` | `{version:2, events, rain, plan}` |
| `events_YYYY-MM-DD.csv` | 欄位：日期,行政區,道路,識別碼,緯度,經度,樣態,原因,處理方式,結果,管齡,管徑,溢流,備註；UTF-8 BOM；以 `csvSafe()` 防公式注入 |
| `audit.json` | `[{t, a, d}]` 最近 500 筆 |

### localStorage 鍵

`sw2_ev`（events）、`sw2_rain`（rain）、`sw2_aud`（audit）、`sw2_plan`（plan）。僅存於該瀏覽器／該來源，無跨裝置同步。

## 內部函式（非公開 API，僅供理解）/ Internal functions

以下函式定義於 `site/index.html` 內嵌 script，未 export、無版本保證，改版可能更名。測試檔以擷取 script 前段的方式驗證其行為：

- `clean(events)` / `cleanRain(rain)`：上述驗證正規化。
- `analyze(events, nowMs, horizonDays)`：依 `pipeId` 分組，回傳依 `risk` 降冪排序的陣列，每筆含 `pipeId, district, road, lat, lng, n（樣本數）, p（再發機率 0–0.99）, risk（0–100）, med/p10/p90（間隔天數中位數與 80% 區間）, next/d10/d90/insp（日期字串）, over, types（前二可能樣態含百分比）, top, cause, grade（充足度）, age, dia, ovf, r3`。空資料回傳 `[]`。
- `heat()`：座標點 <3 回傳 `null`；否則回傳 36×36 正規化熱區格 `{cells:[{i,j,d,n}], N, a0, b0, sp}`。
- 模型概要：管段歷史間隔取 log 後以近期加權、與全體先驗（間隔 log 平均／標準差；資料不足時先驗為 log 180 天、sd 0.8）收縮估計；機率經季節因子與近 3 日雨量調整並封頂 0.99；`risk = round(100 × (0.45p + 0.18頻率 + 0.12嚴重度 + 0.12逾期 + 0.08管齡 + 0.05溢流))`。

## 部署介面 / Deployment

`.github/workflows/pages.yml`：PR 與 push `main` 跑 `npm test`（Node 20）；非 PR 的 `main` 另部署 `site/` 至 GitHub Pages。無環境變數、無 secrets 需求。

## 限制 / Limits

無帳號／權限、無伺服端稽核、無即時資料串接；預測品質取決於歷史事件筆數，<3 筆的管段充足度為「極低（資料不足）」。詳見 [../SKILL.md](../SKILL.md) 限制與安全。
