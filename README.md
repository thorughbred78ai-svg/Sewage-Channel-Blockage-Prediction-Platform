# Taiwan Sewage Blockage Prediction — See blockage risk before flooding

<a id="english"></a>

> **Pain point:** Sewer blockages surface only when streets flood. This platform predicts blockage risk for Taiwan's sewage channels from open data.

[English](#english) | [繁體中文](#zh-tw)

**One-line install:** `git clone https://github.com/thorughbred78ai-svg/Sewage-Channel-Blockage-Prediction-Platform && cd Sewage-Channel-Blockage-Prediction-Platform && npm install && npm test`

![Screenshot](docs/screenshot.png)

**Ecosystem:** [Taiwan GIS AI](https://github.com/thorughbred78ai-svg/taiwan-gis-ai) · [Gov Data MCP](https://github.com/thorughbred78ai-svg/taiwan-gov-data-mcp) · [Showcase](https://thorughbred78ai-svg.github.io/)

---

<a id="zh-tw"></a>

# Sewage-Channel-Blockage-Prediction-Platform
 台灣污水下水道堵塞預測平台

純前端單頁應用（`site/index.html`），資料僅存瀏覽器 localStorage，AI 預測於本機以統計模型計算，不外送資料。

## 啟用 GitHub Actions 部署
1. 建立 GitHub 儲存庫並推送本專案到 `main`。
2. Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
3. 推送後 `.github/workflows/pages.yml` 會先跑 `npm test`，通過才部署。

## 本機驗證
```bash
npm test      # 需 Node 20+
```

## 治理提醒（務必閱讀）
- **GitHub Pages 預設為公開網站**。請勿提交真實事件資料、備份 JSON 或雨量檔；內建僅為虛構示範資料。機關正式使用請改用內網／私有 Pages（Enterprise）或機關核准主機，並導入單一登入與角色權限。
- 建議在 main 分支啟用 branch protection，要求 PR 通過 `test` 才可合併。
- 稽核紀錄目前存於瀏覽器本機，不具不可竄改性。
]()


## AI Agent / Skill / MCP

- **Skill**：[SKILL.md](SKILL.md) 提供 AI agent 操作本平台的觸發情境、啟動方式、輸入輸出與安全守則。
- **API**：本專案為純前端應用，**不提供 HTTP API**；介面（UI 頁面、備份 JSON／雨量 CSV 格式、匯出檔、內部模型函式）盤點見 [docs/API.md](docs/API.md)。
- **MCP**：**未內建 MCP server**；建議 tool 映射與 wrapper 範例（未隨專案發布／測試）見 [mcp/README.md](mcp/README.md)。資料存於瀏覽器 localStorage，agent 僅能處理使用者匯出的備份檔，巡檢建議須人工覆核。

- **Skill**: [SKILL.md](SKILL.md) describes when an AI agent should use this platform, how to run it, its inputs/outputs, and safety rules.
- **API**: This is a browser-only app with **no HTTP API**; see [docs/API.md](docs/API.md) for the UI, backup-JSON / rain-CSV formats, exports, and internal model functions.
- **MCP**: **No MCP server is built in**; see [mcp/README.md](mcp/README.md) for a suggested (not shipped/tested) tool mapping and wrapper example. Data stays in browser localStorage, so agents can only work on user-exported backups, and inspection suggestions require human approval.


## Telegram 查詢與推播範例

[`telegram/`](telegram/) 提供標準函式庫 Python Bot 範例：`/dashboard`、`/records`、`/risk`、`/plan` 指令查詢本機匯出的備份 JSON 與新事件訂閱推播（平台無 HTTP API；真實資料勿提交公開 repo）。token 只走環境變數、chat id 白名單，詳見 [telegram/README.md](telegram/README.md)。

### Telegram query & push example

[`telegram/`](telegram/) contains a standard-library Python bot example: `/dashboard`, `/records`, `/risk`, `/plan` queries against a locally exported backup JSON plus new-event subscription pushes (no HTTP API; never commit real data to a public repo). Token via environment only, chat-ID allow-list; see [telegram/README.md](telegram/README.md).
## 授權 / License

本專案採用 MIT License，詳見 [LICENSE](LICENSE)。創作者：HHHuang。

This project is licensed under the MIT License. See [LICENSE](LICENSE). Creator: HHHuang.

---

## Offline behaviour / 離線行為

- 繁體中文：本機服務可離線啟動，但前端 CDN 資源與地圖圖磚需連網，離線時地圖可能空白、部分前端功能不可用；上游即時資料亦需連線至官方來源，斷網或來源失敗時資料無法更新、可能缺漏或過期，不得視為即時狀態或安全結論（無法判讀不等於安全）。本套未提供 service worker 離線快取。
- English: The local service starts offline, but CDN assets and map tiles need connectivity, so offline the map may be blank and some front-end features unavailable; upstream realtime data also requires reaching the official sources, and when the network or a source fails the data cannot update and may be missing or stale — never treat it as live state or a safety conclusion (cannot-judge is not safe). No service-worker offline cache is provided.


Dual-licensed under MIT OR Apache-2.0; see `LICENSE` and `LICENSE-APACHE`. 本專案採 MIT OR Apache-2.0 雙授權。
