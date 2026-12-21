# X 熱門 AI 應用文章 Top 10

給**真心想學 AI、要把 AI 用在真實工作與生活的開發人員**。每期從 X（簡中、繁中、英文、日文）精選真的好用的文章，由 X 內容助理依「入選規格書」整理。

聚焦兩件事：

- **A．如何更好地用 AI**：工具、技巧、工作流
- **B．AI 還能怎麼應用**：行銷、遊戲、設計

## 入選規格書

[docs/selection-spec.md](docs/selection-spec.md) 是判斷一則貼文會不會入選的唯一依據，內容包含：

- 目標讀者與 A、B 兩大類別（含子類）
- 12 條硬門檻（G1～G12，每條都能答是或否）與排除清單
- 7 項評分準則（C1～C7，各有 0／1／2 分的標準與權重），入選門檻 60 分
- 多樣性規則（同作者最多 2 則、同工具最多 3 則、A／B 平衡、不重複）
- 互動數字的角色：只用來決定先讀哪些候選，不排名、不算分、不顯示
- 實質在圖片或連結裡的貼文怎麼處理
- 每篇必須輸出的欄位，以及報告 Markdown 範本

## 網頁版

每篇文章顯示：**簡單總結**、**為什麼入選**、**可以學到什麼**，加上類別、作者、語言和原文連結。網頁不顯示任何曝光、讚、轉推、書籤等數字。

可以選期別、全文搜尋、依類別（A 用法／B 應用）、語言和作者篩選，篩選條件會記在網址上，可以直接分享。

- 網址：https://xdkillyou.github.io/x-ai-article/
- 網頁讀的是 `data/top10.json`，這份資料由 `top10/*.md` 產生，裡面沒有任何互動數字。

## 更新方式

每期一份 Markdown，放在 `top10/`，檔名是被統計的起訖日（`YYYY-MM-DD_to_YYYY-MM-DD-ai-apps-top10.md`），格式見規格書第 9 節。完成後執行：

```bash
python3 scripts/build_data.py
```

然後把 Markdown 和 `data/top10.json` 一起 commit。腳本只用 Python 3 標準庫，重複執行結果相同；格式不對或疑似含互動數字時會印出警告。

## 排程

每 3 天一期（每月 1、4、7、10、13、16、19、22、25、28 號），每期涵蓋上次到昨天。2026-11 是整月一份。

2026-12-14 起改用規格書 v1。11 月與 12-10～12-12 兩期是舊期別，名次沿用當時順序，沒有替換入選；依 v1 重新檢視後內容不完整的貼文，在「內容限制」註明。

## AI 研究員分頁

2026-12-21 新增。網站上方可以在「Top 10」和「AI 研究員」之間切換，AI 研究員分頁在 [researchers.html](https://xdkillyou.github.io/x-ai-article/researchers.html)。

這個分頁記錄主名單 35 位 AI 研究員在 X 上發表的 AI 相關建議或研究文章，每篇顯示作者、單位、語言、發文時間、類型（建議／研究）、簡單總結、為什麼記錄、可以學到什麼。不評分、不排名，也不顯示任何互動數字。可以選期別、全文搜尋，並依單位、類型、作者和語言篩選。

- 收錄規則：[docs/researcher-spec.md](docs/researcher-spec.md)
- 追蹤名單：[researchers/accounts.json](researchers/accounts.json)
- 每期 Markdown：`researchers/YYYY-MM-DD_to_YYYY-MM-DD-ai-researchers.md`
- 網站資料：`data/researchers.json`，由 `python3 scripts/build_researchers.py` 產生
