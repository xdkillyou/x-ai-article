# AI 研究員分頁：收錄規則

版本：v1（2026-12-21）
適用頁面：https://xdkillyou.github.io/x-ai-article/researchers.html

這個分頁記錄 AI 研究員個人 X 帳號發表的 **AI 相關建議** 或 **研究文章**。它和 Top 10 分開，**不評分、不排名**，也不設每期篇數上限。

## 1. 追蹤名單

只用主名單 35 個帳號，名單存在 [researchers/accounts.json](../researchers/accounts.json)，網頁上的「追蹤名單」也從這裡產生。所屬單位以名單為準。

| 單位 | 帳號 |
| --- | --- |
| Anthropic（Claude） | @alexalbert__、@bcherny、@ch402、@AmandaAskell、@janleike、@_sholtodouglas、@mlpowered |
| OpenAI | @polynoamial、@markchen90、@SebastienBubeck、@aidan_mclau、@HamelHusain、@tszzl |
| Google DeepMind（Gemini） | @OfficialLoganK、@_philschmid、@YiTayML、@pushmeet、@davisblalock、@mycharmspace |
| xAI（Grok） | @billyuchenlin、@jw2yang4ai、@aman_madaan、@zeliu_、@AlvinLiu27、@sivil_taram |
| Meta AI | @giffmana、@denny_zhou |
| Mistral | @GuillaumeLample |
| 其他研究者 | @karpathy、@lilianweng、@johnschulman2、@ylecun、@DrJimFan、@rasbt、@AndrewYNg |

## 2. 期別與更新

- 和 Top 10 同一天更新，每 3 天一期（每月 1、4、7、10、13、16、19、22、25、28 號），每期涵蓋上次更新後到前一天，時間以台北時間 00:00 到 23:59 計算。
- 期別不完整時（例如月底或補資料），在標題註明統計到哪一天。

## 3. 收錄哪些貼文

形式：

- 只收名單內帳號**自己發的**原創貼文、串文或 X Article 長文。
- 轉推別人的不收。
- 引用轉發只有在本人寫了實質內容（解說、分析、建議）時才收；只寫一句感想或只有連結的不收。
- 純回覆別人的一般不收，除非是本人的長串說明。
- 本人串文的後續貼文併入第一則一起記錄，連結用第一則。
- 同一內容重複發或編輯後重發，只記一則。

內容必須是下列其中一種：

- **建議**：怎麼用 AI、工具、提示、工作流、研究或學習方法。
- **研究**：論文、技術報告、研究發現、研究解說，包括對新模型架構或研究結果的實質解說與分析。

不收：

- 純個人生活、迷因、吵架。
- 只有一句感想、沒有內容。
- 單純轉述新聞或產品宣傳，而沒有建議或研究內容。
- 政策、人事、產業八卦等和 AI 使用或研究內容無關的討論。

數量：

- 不設每期 10 篇上限，也不硬湊。
- 某期沒有符合的貼文，就在該期 Markdown 寫「本期沒有符合的貼文」。

## 4. 內容要求

- 不編造內容。長文要讀完整內容（note_tweet 全文或 Article 內文）。
- 讀不到完整內容（例如重點在影片、附圖或外部連結）時，在該篇的「內容限制」註明。
- 全部用繁體中文寫。
- **不寫入、不顯示任何曝光、讚、轉推、書籤、回覆數等互動數字**，Markdown 和網站都一樣。

## 5. 每篇欄位

| 欄位 | 說明 |
| --- | --- |
| 作者 | 標題寫「序號. @handle｜姓名」 |
| 所屬單位 | 依名單 |
| 語言 | 原文語言 |
| 原文連結 | https://x.com/<handle>/status/<id> |
| 發文時間 | 台北時間，YYYY-MM-DD HH:MM |
| 類型 | 建議 或 研究 |
| 形式 | 選填：X Article 長文、串文、引用轉發 |
| 簡單總結 | 貼文實際說了什麼 |
| 為什麼記錄 | 為什麼值得記下來 |
| 可以學到什麼 | 條列可以帶走的做法或知識 |
| 內容限制 | 選填：讀不到完整內容或其他限制 |

## 6. Markdown 範本

每期一份，放在 `researchers/`，檔名 `YYYY-MM-DD_to_YYYY-MM-DD-ai-researchers.md`。

```markdown
# AI 研究員貼文：2026-12-01 至 2026-12-03

- 統計期間：2026-12-01 00:00 至 2026-12-03 23:59（台北時間）
- 收錄規則：[docs/researcher-spec.md](../docs/researcher-spec.md)
- 收錄篇數：N

## 本期說明

本期從主名單 35 位 AI 研究員的貼文中，記錄 N 篇……依發文時間排序，不排名。

## 收錄貼文

### 1. @handle｜姓名

- 所屬單位：OpenAI
- 語言：英文
- 原文連結：https://x.com/handle/status/123
- 發文時間：2026-12-01 04:24（台北時間）
- 類型：建議
- 形式：X Article 長文
- 簡單總結：……
- 為什麼記錄：……
- 可以學到什麼：
  - ……
  - ……
- 內容限制：……
```

## 7. 產生網站資料

```bash
python3 scripts/build_researchers.py
```

產生 `data/researchers.json`（含名單和各期貼文）。欄位缺少、作者不在名單、姓名或單位和名單不同、疑似含互動數字時會印出警告。Top 10 的資料仍由 `scripts/build_data.py` 產生，兩者互不影響。
