# MCP 說明 / MCP notes

## 現況（誠實標示）/ Current status

**本專案未內建 MCP server**，repo 內沒有 MCP 相關程式碼、設定或相依套件，也沒有 HTTP API 可供 MCP 直接呼叫。原因是本專案為純前端應用，資料存在使用者瀏覽器的 `localStorage`，外部程序（包含 MCP server）無法直接讀取；任何 MCP 整合都必須由使用者先在 UI 匯出備份 JSON，再把檔案交給 agent／wrapper 處理。

This project ships **no MCP server** and no HTTP API. Data lives in the browser's `localStorage`, so an MCP integration can only work on a backup JSON the user explicitly exports and hands over.

## 建議 tool 映射（未隨專案發布／未測試）/ Suggested tool mapping (not shipped, not tested)

| 建議 tool | 輸入 | 輸出 | 對應現有介面 |
|---|---|---|---|
| `sewage_validate_backup` | 備份 JSON 路徑或內容 | 有效事件／雨量筆數、被丟棄筆數與原因摘要 | `clean()` / `cleanRain()` 驗證規則（見 [../docs/API.md](../docs/API.md)） |
| `sewage_predict_risk` | 備份 JSON、`horizon_days`（30/60/90/180） | 依 risk 排序的管段清單（p、risk、d10–d90、grade、n） | 內部 `analyze(events, now, H)`；需將模型邏輯移植或抽出為模組後才可呼叫 |
| `sewage_summarize_events` | 備份 JSON 或事件 CSV | 依行政區／樣態／月份彙總、溢流筆數 | 對匯出檔做唯讀彙總，不需模型 |
| `sewage_parse_rain_csv` | 雨量 CSV 路徑 | 正規化 rain 陣列與無效列數 | 雨量 CSV 欄序與 `cleanRain()` 規則 |

不建議提供寫入型 tool（如直接改巡檢計畫狀態）：巡檢核可屬人工覆核，agent 只能提出建議。

## Wrapper 範例（示意，未隨專案發布／未測試）/ Illustrative wrapper (not shipped, not tested)

以下僅示範唯讀彙總的 handler 形狀；預測 tool 需先把 `site/index.html` 內的模型函式抽成可 import 模組（目前未做），不可假裝已可呼叫：

```js
// 示意：Node.js，讀使用者匯出的備份 JSON，做唯讀彙總
import { readFileSync } from 'node:fs';

export function summarizeEvents({ backupPath }) {
  const d = JSON.parse(readFileSync(backupPath, 'utf8'));
  const events = Array.isArray(d) ? d : (d.events ?? []);
  const by = (key) => events.reduce((m, e) => ((m[e[key] ?? ''] = (m[e[key] ?? ''] ?? 0) + 1), m), {});
  return {
    total: events.length,
    byDistrict: by('district'),
    byType: by('type'),
    overflow: events.filter((e) => e.overflow === '是').length,
    note: '唯讀彙總；預測需移植 analyze() 模型並標示樣本充足度，巡檢建議須人工覆核。',
  };
}
```

若要正式支援 MCP，建議步驟：(1) 將 `clean/cleanRain/analyze/heat` 抽至獨立模組並補測試；(2) 以官方 MCP SDK 包裝上述唯讀 tools；(3) 明確限制輸入為使用者提供的匯出檔，禁止讀取瀏覽器 profile 或把真實資料寫回 repo。

## 安全提醒 / Safety

- 真實事件／備份檔勿提交至公開 repo 或公開 Pages；wrapper 應在本機處理並避免外送。
- 輸出預測時必須附樣本數與充足度，不得把低樣本估計呈現為確定結論。
