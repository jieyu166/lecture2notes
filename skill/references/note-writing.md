<!-- Encoding: UTF-8 (no BOM). Windows PowerShell 5.1: Get-Content -Encoding UTF8 <file> -->

# 參考：擴寫筆記

任務是「把骨架筆記擴寫成完整筆記」時，讀這一份。

## 規範在哪裡

唯一的規範文件是 **[`docs/note-writing-guideline.md`](../../docs/note-writing-guideline.md)**，目前版本 **`guideline_version: 1.4`**。

這份參考不重寫規則。規則只有一份，重寫兩份就會分岔。下面只寫流程。

## 流程

1. **拿指令包**

   ```bash
   l2n render --expand-prompt <stem>.json
   ```

   它會印出規範版本、規範全文（或路徑）、要讀的三個檔案（`<stem>.v4.md`、`<stem>.srt`、`<stem>.json`）、生效的 style 與讀者層級（`note.reader`），最後印出完成後要跑的驗收指令。profile 開了 `references.verify_citations`／`record_handout` 時，還會多印文獻查證與講義記錄的步驟。
   有同名講義 `<stem>.pdf`（或 `--handout <pdf>`）時，指令包寫出講義路徑，並逐頁全文列出**簡報者備註**（`p.N〔簡報者備註〕…`）。

2. **先做 Step 0 分流**（規範 §0.1）

   填得出「問題／方法／差異」三格才做完整擴寫；填不出來就停在骨架加一段檢索摘要。不是每一場講座都值得一份完整筆記。

3. **讀齊素材**

   官方講義 > 用眼睛看過的影格 > 逐字稿 > OCR。OCR 只拿來決定要打開哪一張影格，**不可以抄進筆記**（規範 §1）。

   **講義的簡報者備註也是講義來源。** PowerPoint 匯出 PDF 時，講者備註存成每頁的 text annotation（標題「簡報者備註」），
   `pdftotext` 與一般 PDF 轉文字都讀不到，只看頁面文字就會整批漏掉。指令包已逐頁列出；沒列出時用 PyMuPDF
   讀 `page.annots()` 的 `info['content']`（`pip install "lecture2notes[handout]"`）。
   - 備註與投影片同級、優先於逐字稿；頁碼用 PDF 頁。
   - 用到備註時標出處「講義備註 p.N」（例：`（講義備註 p.11）`）。`check note` 與 `review-prompt` 認這個寫法。
   - 備註改變或補足筆記說法（修正、前提、數字、研究名）才寫進去；只重述投影片或口述的不必寫。
   - 備註與投影片或口述不同：數字以講義（含備註）為準；說法並列並標出處。
   - 寫著「未查證」「待確認」的備註是講義製作時的查核附註，不寫成事實。
   - 備註全都只重述投影片、沒有要補的，在 References 寫一行「講義備註已讀（p.1–N），無需補充」，`check note` 就不再警告；
     超過 5 頁的範圍不算逐頁引用，`handout_note_pages_cited` 不會因此虛增。

4. **就地擴寫 `<stem>.v4.md`**

   章節順序與 frontmatter 不得更動。原話包「」附時間碼；不可原句直貼；講者說「我沒有經驗」就照錄，不可代答；ASR 錯字本文改對、References 列表（規範 §2）。姓名處理見規範 §3。

   **先寫 Evergreen：一句話總結本課程內容**，指得回時間碼（規範 §4.1）。逐條對一次規範 §2.5 的正確性清單——說過頭、夾帶因果、替講者排順序是最常見的三類。本文自己的推論只認 `[推論]`、`[本筆記整理]` 兩種記號，沒標就是編造。讀者層級不是 `self` 時，名詞小辭典也要寫（規範 §0.11）。

5. **驗收（必做）**

   ```bash
   l2n check note <stem>.json --note <stem>.v4.md --style faithful
   ```

   `--style` 要與當初 `l2n render` 用的一致。不給時，`check note` 會讀筆記
   frontmatter 之後那一行 `<!-- l2n:style=... guideline=... -->`——那是 `render`
   寫下的單一真相；兩者不一致會印 `warn style mismatch`。
   **不要刪掉那一行**：刪了之後 `check note` 會退回 profile 預設（concise），
   faithful 才檢查的 R6 就整個不跑。

   報告第一行會印規範版本。**有任何 error 就回頭修，不要交出去。** exit code：0 全過、1 只有 warning、2 有 error。

   結尾還會多兩行數字（不影響 exit code，但它們是「有沒有人真的動過」的唯一證據）：
   `note: ai_draft_remaining=N` 是還沒換掉的 `<!-- ai-draft -->` 佔位；
   `note: unexpanded_segments=K/N` 是本文仍有 60% 以上字元來自 `l2n render` 骨架的段落數。
   **兩個都要是 0，才算擴寫完成。**

   講義 PDF 有簡報者備註時再多兩行：`note: handout_note_pages=N`（有備註的頁數）與
   `note: handout_note_pages_cited=M`（筆記以「講義備註 p.N」標出處的頁數）。筆記完全沒引用備註時印
   `warn handout_notes`：回頭讀備註再補。講義是 PDF 但沒裝 PyMuPDF 時也印這個警告，意思是「備註沒檢查」，不是「沒有備註」。

6. **獨立驗收（必做，交出去之前）**

   先自己對一次 `render --expand-prompt` 結尾的 11 類錯誤；實際驗收每場都抓到 6 到 30 條，
   最常見的是夾帶因果、語氣改硬、投影片與講者說法不一致卻沒並列、「」不是原話、
   影格說明與畫面不符、漏遮頁面個資（側欄、下載面板、試算表 email 欄、網址列 ID）。

   ```bash
   l2n review-prompt <stem>.json --note <stem>.v4.md
   ```

   `check note` 抓不到「說過頭」「夾帶因果」這一類錯。把這份交辦書交給**沒參與撰寫**的人或 agent：

   - 驗收者**唯讀**，自己回逐字稿與講義抽來源，自己寫檢查方法，不沿用撰寫者的草稿或腳本。
     撰寫者自己派的 read-back 不能取代這一步。
   - 交辦書已列好抽查候選：本文的數字與所屬段落時間區間、含 decade 的段落、至少 8 句「」引文、R12 context 層命中；
     講義有簡報者備註時，另附全部備註與「筆記沒標出處、用詞也看不出用過」的備註頁，逐頁判斷該不該補。
   - 回報 `PASS` 或 `需修正`；修正清單依嚴重度排序，每條附行號、原字串、建議改法、時間碼。
   - 修正清單**交回原撰寫者**改，逐條回報狀態。
   - 改完由主對話用 grep 抽查每一個原字串確實消失，再跑一次 `l2n check note`。

   環境不能派 agent 時，就由使用者本人或另一個模型的新對話擔任驗收者——重點是「沒參與撰寫」。

## 做完了沒有：R10 與兩個數字

`l2n render` 剛產出的骨架，R1 到 R9 全部都會過——**它們檢查的是形狀，而骨架的形狀本來就是對的。**
所以還有 R10：把筆記每一段的本文，和「用同一份 JSON、同一個 style 重新 render 出來的骨架」
比對，算出本文有多少比例的字元仍然逐字來自骨架，**達到 60% 就報**（門檻可由 profile 的
`check.r10_ratio` 改；只在骨架前面加一句、原文一字沒刪，照樣會報）

```
warn R10 segment 3: unexpanded skeleton (82% of the body is render output)
```

Evergreen 還是骨架那一句時同樣會報。**骨架直接拿去 check 會每一段都報 R10，那是預期行為。**

判斷「擴寫完成了沒有」只看結尾那兩行：

```
note: unexpanded_segments=0/6
note: ai_draft_remaining=0
```

**兩個都是 0 才算做完。** 只填講者骨架與題目答案、其餘原封不動，是實測出現過的失敗樣態。

## 最容易犯的三個錯

| 錯 | 機器會不會抓到 |
| ---- | ---- |
| 把逐字稿句子原封不動搬成條列 | 會（R5，40 字以上且未標示為引用） |
| 沒素材的章節填 `N/A` 或補教科書套語湊字數 | 只抓得到字面的補位字串（R8）；套語抓不到，靠自己 |
| 講者說「我不確定」，模型自己查資料補上答案 | **抓不到**。這是最嚴重的一種污染，只能靠規範 §2.3 |
| 講者說「通常」，筆記寫「一定」；相鄰兩句被接成因果 | **抓不到**。規範 §2.5，交給 `l2n review-prompt` 的獨立驗收 |
| 「」裡放了改寫或捏造的句子 | 會（R15，8 字以上的引文在逐字稿、`lines` 中文、投影片 OCR 都找不到就警告） |
| 影格的網址列露出病歷系統 ID | 部分（`check json` 的 `frame_ocr_url_id`，只看得到 OCR 讀出的網址） |
| 譯名不是台灣用法（蛛網膜、頜、thrombosis 譯成栓塞） | radiology profile 會抓（R12，清單在 `outputs.toml`）；generic 不帶清單 |

schema 2.1 的骨架：`## 分流` 照抄不改寫；`已知` 段只留那一行與連結，不擴寫；`## 題目`
裡已附答案的題目來自 JSON 的 `segments[].question`，答案不改，只補草稿題的答案；
`[▶ mm:ss](...)` 時間碼連結保留原樣（細節見 frames-and-notes.md「schema 2.1 文件的骨架」）。

1.4 新增的三條機器規則：R12 禁用譯名、R13 影格說明裡的「推測／推斷」、R14 名詞小辭典
（`student`／`public` 讀者缺這一節，或小辭典裡寫了數值閾值）。R5、R8 也開始掃 `# 閱片`；
R9 要求每一題都有自己的 `> [!answer]-`。細節見規範「機器可檢查」。

## 不歸這裡管

- 骨架章節怎麼來的 -> `l2n render`，見規範開頭。
- 影格怎麼抓、JSON 怎麼長 -> 各自的階段參考。
- 讀者自己該做的消化步驟（保留／刪除／改寫「我應該記住的 3 件事」）-> 規範 §0.6，模型不代勞。
