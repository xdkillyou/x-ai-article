# X 熱門 AI 應用文章 Top 10

每期統計 X 上最熱門的 AI 應用相關貼文（簡中、英文、日文），由 X 內容助理自動整理。

- 2026-11：整月一份
- 2026-12-16 起：每 3 天一期（每月 1、4、7、10、13、16、19、22、25、28 號）

檔案都在 `top10/`，檔名是被統計的起訖日。

## 網頁版

互動網頁可以把各期整理放在一起瀏覽：選期別（含全部期別）、全文搜尋、依語言和作者篩選、依曝光、讚、書籤、名次或日期排序，每張卡片可以展開「為什麼會紅」和「可以怎麼借」，也會顯示每期總結。篩選條件會記在網址上，可以直接分享。

- 網址：https://xdkillyou.github.io/x-ai-article/ （開啟 GitHub Pages 後生效：Settings → Pages → Deploy from a branch → `main` / `/ (root)`）
- 網頁讀的是 `data/top10.json`，這份資料由 `top10/*.md` 產生。

## 重新產生資料

新增或修改 `top10/` 裡的 Markdown 後執行：

```bash
python3 scripts/build_data.py
```

然後把新的 Markdown 和 `data/top10.json` 一起 commit。腳本只用 Python 3 標準庫，重複執行結果相同；Markdown 裡寫「拿不到」或缺少的數字會存成 `null`。
