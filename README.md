# lecture2notes

把講座錄影變成可讀的筆記、時間同步的 viewer 與課程首頁。本機 ASR 轉錄（Breeze-ASR-25 /
faster-whisper / whisper.cpp / Qwen3-ASR）、投影片換頁抓圖、OCR、一份可被機器檢查的筆記撰寫
規範；可當 Claude Code / Codex / OpenCode 的技能使用，也可只當純 CLI 用。

> 狀態：v0.1.0.dev0 骨架。子命令介面、進度輸出、相依檢查與語言旗標已就位；各階段的實作
> 依序補上，尚未實作的階段會印 `[<stage>] not implemented yet` 並以 exit code 4 結束。

## 它做什麼

一支講座錄影進去，出來的是：

| 產物 | 說明 |
|---|---|
| `<stem>.srt` | 本機 ASR 逐字稿；套過對照表時另有 `.raw.srt` 與 `.corrections.json` |
| `frames/` | 投影片換頁影格，附 manifest 與 OCR 快取 |
| `<stem>.json` | 正規 lecture 文件（schema v2）：分段、摘要、takeaways、影格、引用 |
| `<stem>.v4.md` | 骨架筆記，由 LLM 依撰寫規範擴寫，再由 `l2n check note` 驗收 |
| `<stem>.html` | 影片／逐字稿／筆記三層時間同步的單檔 viewer |
| `index.html` | 課程首頁與跨講座全文搜尋，搜尋結果可直接跳到 `?t=<秒數>` |

分段的語意內容（段落邊界、標題、摘要、四條 takeaways）與筆記擴寫由語言模型做；
其餘每一個機械階段都是一個可獨立重跑的 `l2n` 子命令。

## 安裝

需要 Python 3.10 以上，以及 PATH 上的 `ffmpeg` / `ffprobe`。

```bash
pip install lecture2notes
```

一般安裝（非 editable）就夠用：`skill/`、撰寫規範與 overlay 範例都打包在套件裡，所以
`l2n install-skill --all`、`l2n render --expand-prompt`、`l2n profile init` 不需要 clone
也能跑。v0.2.0 只有 `pip install -e .` 才有這三項，v0.2.1 修掉了。

從原始碼安裝（開發，或要用 `install.py` 部署 skill 時）：

```bash
git clone https://github.com/jieyu166/lecture2notes
cd lecture2notes
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
l2n --help
```

選用套件（extras）：

```bash
pip install "lecture2notes[breeze]"    # 預設引擎
pip install "lecture2notes[qwen]"      # Qwen3-ASR
pip install "lecture2notes[scene]"     # PySceneDetect 抓圖
pip install "lecture2notes[handout]"   # 讀講義 PDF 的簡報者備註（PyMuPDF）
```

| Extra | 用途 | 備註 |
|---|---|---|
| `breeze` | Breeze-ASR-25（預設引擎） | 需先跑 `l2n convert-model` 產生 CTranslate2 權重 |
| `qwen` | Qwen3-ASR 本機推論 | 開源權重；時間戳需另載 forced aligner，見引擎相容表 |
| `whispercpp` | whisper.cpp | 無 pip 相依，需自備編譯好的二進位並以 `--whisper-cpp-bin` 指定 |
| `scene` | PySceneDetect 場景偵測抓圖 | 未安裝時退回 ffmpeg scene filter |
| `handout` | PyMuPDF，讀講義 PDF 每頁的簡報者備註 | PyMuPDF 為 AGPL-3.0，不隨本套件散布；講義有 PDF 卻沒裝時 `check note` 與提示詞會警告，不會靜默略過 |
| `dev` | pytest / pytest-cov / Pillow / PyMuPDF | 開發與測試 |

## 快速開始

```bash
# 1. 轉錄（--lang 必填，沒有預設值）
l2n transcribe lecture.mp4 --lang zh

# 2. 抓投影片影格，再對影格做 OCR
l2n frames lecture.mp4 --mode scene
l2n ocr lecture.json

# 3. 產骨架筆記，交給 LLM 擴寫
l2n render lecture.json --expand-prompt

# 4. 產 viewer 與課程首頁
l2n viewer lecture.json
l2n hub ./course-folder --title "課程名稱"

# 5. 每個產物都要驗收，筆記再交給沒參與撰寫的人獨立驗收
l2n check note lecture.json --note lecture.v4.md
l2n review-prompt lecture.json
```

機械階段可以一次串起來：

```bash
l2n run lecture.mp4 --lang zh
```

`run` 不產生段落語意，也不擴寫筆記——那兩件事需要語言模型。

`--lang` 刻意沒有預設值。猜錯語言時 Whisper 家族不會報錯，而是把帶口音的英文
幻覺成一份通順的中文逐字稿，讀起來完全正常，一路污染到筆記才會被發現。

## 子命令

`transcribe`、`calibrate-subs`、`frames`、`ocr`、`condense`、`scaffold`、`lines`、`bilingual`、
`triage-prompt`、`render`、`viewer`、`pbf`、`hub`、`publish`、`check`、`review-prompt`、`migrate`、
`run`、`convert-model`、`profile`、`install-skill`（共 21 個）。

每個子命令可獨立重跑且冪等（已有產物即跳過，`--force` 重做）。共用旗標：`--quiet`、
`--json-progress`（每行一個 JSON 物件，給 agent 追蹤進度）、`--force`。

Exit code 約定：0 成功、1 有警告、2 合約或參數錯誤、3 缺外部相依、4 該階段尚未實作。

## 撰寫規範 1.4

筆記的撰寫規範在 [`docs/note-writing-guideline.md`](docs/note-writing-guideline.md)，目前是
`guideline_version: 1.4`；`l2n check note` 的報告第一行會印出它。1.4 把 L3 教科書筆記累積的
正確性規則改寫成講座用語移植進來（與 obsidian-v4-cleanup 的 task5 規則各自維護）：

- **讀者層級**：`outputs.toml` 的 `[note] reader = "self"`，可設 `self`（筆記主人）、`clerk`
  （專業入門者）、`student`（國高中生）、`public`（一般大眾）。層級決定縮寫與專有名詞怎麼寫、
  要不要名詞小辭典、題目長什麼樣子；`render --expand-prompt` 會印出生效那一級的指引，
  `l2n profile show` 看得到它來自哪一層。**任何層級都不放寬「不可編造」。**
- **名詞小辭典**：`reader` 不是 `self` 時，`render` 在 References 前產出
  `## 名詞小辭典（非講者內容）` 骨架；每條 1 到 2 句、不寫數值閾值、不附文獻、本文不得引用。
- **正確性清單**（規範 2.5）：說過頭、數量詞、夾帶因果、替講者排順序、單一示範當通則等 13 類，
  各附正反例。本文的推論只認 `[推論]` 與 `[本筆記整理]` 兩種記號。
- **新的機器規則**（皆為 warning）：
  - **R12** 禁用譯名：清單在 radiology profile 的 `outputs.toml`（`[check.forbidden_terms.always]`
    與 `.context`，以錯字為鍵、值為 `{correct, english, cue}`；context 層要有英文線索才報），
    overlay 可逐鍵加詞；`guideline.forbidden_terms = "error"` 可升級。generic 不帶清單。
    `check json` 對 `takeaways_zh`、`summary_zh`、`bullets_zh[].text` 跑同一份清單。
  - **R13** 影格說明（`# 閱片` 與每張嵌入影格下方那一段）裡出現「推測」「推斷」。
  - **R14** `student`／`public` 讀者缺名詞小辭典，或小辭典裡寫了數值閾值。
  - 另外 R5、R8 開始掃 `# 閱片`（R8 在那裡只接受一字不差的 `N/A（原文未涵蓋）`），
    R9 要求每一題都有自己的 `> [!answer]-`。
- **`l2n review-prompt <stem>.json [--note <v4.md>]`**：印出獨立驗收交辦書——機器抓不到的錯誤清單、
  抽查候選（本文數字與所屬段落時間區間、含 decade 的段落、至少 8 句附時間碼的「」引文、R12 context
  層命中）與回報格式。交給沒參與撰寫的人或 agent，唯讀、自己抽來源。
- **References 的兩個開關**（`outputs.toml` 的 `[references]`，預設皆為 `false`）：
  `verify_citations = true` 時 `render --expand-prompt` 多印「講者引用的文獻用 CrossRef／doi.org
  查證，查不到進 `unverified_terms`」；`record_handout = true` 時要求 References 記講義檔名與版本。
  `check note` 維持離線，不驗這兩件事。

## 隱私邊界 / Privacy boundary

**本機 ASR 不上傳任何東西。** 四個轉錄引擎都在你自己的電腦上跑；音訊與影片不會送到任何
伺服器（首次下載模型權重除外）。非本機引擎預設被拒絕，要加 `--allow-cloud` 才會放行；
本套件目前沒有內建任何 `local = false` 的引擎。

**LLM 擴寫在本機邊界之外。** 分段語意與筆記擴寫由語言模型完成，這一步會把逐字稿文字與
骨架筆記送給你所使用的 agent 背後的**模型供應商**。這是離開本機的那一步，請自行依課程、
院內或客戶的保密規定決定要不要啟用；只要骨架、不要擴寫也是完整可用的流程。

院內或病患相關素材一律本機轉錄，且「本機 ASR」不等於後續 LLM 步驟也獲准接收同一批內容。
`privacy.toml` 提供個資樣式比對作為機器兜底（`l2n check note` 會執行），但沒抓到不代表安全。

## 平台

**以 Windows 為主要支援平台**：主控台輸出相容 cp950，只使用 ASCII 標記，路徑處理以
Windows 為準，CI 與實測都在 Windows 上進行。

Linux 與 macOS 為**盡力支援**：純 Python 階段可跑，GPU 引擎與外部二進位（ffmpeg、
whisper.cpp）需自行確認。回報問題時請附上平台。

## 疑難排解

### `l2n --help` 在 cp950 主控台看起來像亂碼

**結論：在真實的 `cmd.exe` 下重現不出來。** `--help` 的中文在 cp950 主控台是完整正確的。

實測（2026-09-21，Windows 11、Python 3.14、`cmd.exe`）：

```bat
chcp 950
set PYTHONIOENCODING=
l2n --help > help.txt 2>&1
```

`help.txt` 以 cp950 解碼可完整還原：exit code 0、`U+FFFD` 取代字元 0 個、
被降級成 `?` 的字元 0 個，`sys.stdout.encoding` 回報 `cp950`。

會看起來像亂碼，通常是**讀取端**而不是產生端：

- 把 cp950 的輸出當成 UTF-8 解碼（多數 agent／CI 的輸出擷取、Git Bash、
  VS Code 終端機的預設值都可能這樣）。對策：`chcp 65001`，或設
  `PYTHONIOENCODING=utf-8` 再把擷取端也設成 UTF-8，兩邊要一致。
- 反過來把 UTF-8 的輸出當成 cp950 解碼。症狀是中文變成一串看得懂邊界的怪字，
  而不是問號。

判斷方法：把輸出導到檔案再檢查位元組，不要只看終端機畫面——

```bash
python -c "print(open('help.txt','rb').read().decode('cp950'))"
```

這一行跑得過，問題就在終端機或擷取端，不在 `l2n`。

套件這一側的保證沒有變：主控台標記只用 ASCII（`[ok] [warn] [error] [skip] ->`），
所有輸出都走 `_out` 的編碼安全寫入器（真的編不出來時退為 `errors="replace"`
而不是丟 `UnicodeEncodeError`），而且 CI 有一個專門在 `PYTHONIOENCODING=cp950`
下跑整套測試的 job。

## 轉錄引擎相容表

`l2n transcribe --list-engines` 會依本機現況印出同樣四行並標示相依是否滿足。

| 引擎 | local | needs_gpu | native_timestamps | 預設模型 | 相依 | 實測狀態 |
|---|---|---|---|---|---|---|
| `breeze_ct2`（預設） | yes | yes | yes | MediaTek-Research/Breeze-ASR-25 | `faster-whisper` + 自行轉檔的 CT2 權重 | 已在 Windows + RTX 4060 使用 |
| `faster_whisper` | yes | no | yes | large-v3 | `faster-whisper` | CPU 可跑，有 CUDA 更快 |
| `whisper_cpp` | yes | no | yes | ggml-large-v3-turbo.bin | 自備二進位與 ggml 模型 | 以 `--whisper-cpp-bin` / `--whisper-cpp-model` 或 `WHISPER_SRT_BIN` / `WHISPER_SRT_MODEL` 指定 |
| `qwen3_asr` | yes | yes | yes（需對齊器） | Qwen/Qwen3-ASR-0.6B | `pip install lecture2notes[qwen]` | 已於 Windows 11 + RTX 4060 Laptop 8 GB 實測（2026-09-21，見下） |

### Qwen3-ASR 的三個實作前提

程式碼依 2026-09-21 查證的上游原始碼撰寫，以下三點與一般預期不同：

1. **ASR 模型本身不輸出時間戳。** `Qwen3ASRModel.transcribe()` 只回 `language` 與
   `text`；cue 時間來自另一份第一方權重 `Qwen/Qwen3-ForcedAligner-0.6B`（以
   `forced_aligner=` 掛上，**不需要**外部 ctc-forced-aligner）。因此 `--model-dir`
   之外另有 `--aligner-dir`。
2. **對齊結果是逐 token 的**（中文為逐字），本套件在 `cues_from_alignment()` 依句末
   標點、靜默間隔、字數上限與時長上限重新組成 cue。時間戳單位是**秒**（上游型別標註
   寫 `int`，但回傳前已除以 1000）。
3. **對齊器文件標示上限約 5 分鐘語音**，所以本引擎宣告 `chunk_sec`，轉錄階段會
   自動切窗並把每窗的 cue 位移回整片的時間軸；`--chunk-sec` 可覆寫。預設值是
   **120 秒而非貼著文件上限的 240 秒**——實測 240 秒會漏字，見下節。

權重大小：0.6B 約 1.88 GB、1.7B 約 4.7 GB，對齊器另計 1.84 GB。`qwen-asr` 0.0.6 把
`transformers` 鎖在 `==4.57.6`，且**未宣告 torch**，torch 需自行依本機 CUDA 安裝；官方
文件所有範例皆假設 CUDA。vLLM 後端以 `pip install "qwen-asr[vllm]"` 安裝，並以
`--backend vllm` 選用（上游是換一個 constructor，不是加參數）。

Hugging Face 上另有 `-hf` 後綴的 repo（例如 `Qwen/Qwen3-ASR-0.6B-hf`），那是原生
transformers 路線、需要 `transformers>=5.13`，與 `qwen-asr` 套件路線**互斥**；`--model-dir`
指向哪一份權重決定能用哪一套 API。本套件走 `qwen-asr` 套件路線。

DashScope 的 `qwen3-asr-flash` 是**雲端付費 API**，與上述開源權重是不同東西；本套件不接它，
也不會有 local=false 的內建引擎。

來源（查證日 2026-09-21）：
[QwenLM/Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR)（README news：2026-01-29 發布、2026-06-26 原生 transformers 支援）、
[qwen_asr/inference/qwen3_asr.py](https://github.com/QwenLM/Qwen3-ASR/blob/main/qwen_asr/inference/qwen3_asr.py)、
[qwen_asr/inference/qwen3_forced_aligner.py](https://github.com/QwenLM/Qwen3-ASR/blob/main/qwen_asr/inference/qwen3_forced_aligner.py)、
[PyPI qwen-asr 0.0.6](https://pypi.org/project/qwen-asr/)（0.0.6 上傳於 2026-01-30）、
[HF Qwen/Qwen3-ASR-0.6B](https://huggingface.co/Qwen/Qwen3-ASR-0.6B)、
[HF Qwen/Qwen3-ASR-1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B)、
[HF Qwen/Qwen3-ForcedAligner-0.6B](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B)。

### 實測結果（2026-09-21，Windows 11 + RTX 4060 Laptop 8 GB）

驅動 591.91、Python 3.11.9、`torch 2.9.1+cu126` ＋ `torchaudio 2.9.1+cu126`
（`--index-url https://download.pytorch.org/whl/cu126`，`torch.cuda.is_available()` 為 True）、
`qwen-asr 0.0.6`、`transformers 4.57.6`（由 qwen-asr 鎖定）、`huggingface_hub 0.36.2`。
**未安裝 flash-attn**（Windows 上通常編不起來），transformers 預設的 sdpa 後備即可，
全程沒有出現 attention 相關錯誤。權重實際大小：ASR 0.6B 為 1,880,620,741 bytes（1.88 GB、21 檔），
對齊器為 1,840,073,522 bytes（1.84 GB、21 檔）。

| 素材 | 長度 | 窗長 | cue 數 | 轉錄階段耗時 | 實時倍率 | VRAM 峰值 | `check transcribe` |
|---|---|---|---|---|---|---|---|
| CC fixture（英文） | 25.0 s | 單窗 | 4 | 16 s | 0.64× | 3797 MiB | 0 errors / 0 warnings |
| 中文演講擷取 | 360.0 s | 120 s×3 | 61 | 82 s | 0.23× | 7831 MiB | 0 errors / 0 warnings |
| 同上 | 360.0 s | 240 s×2 | 56 | 48 s | 0.13× | 7217 MiB | 0 errors / 0 warnings |

實時倍率為轉錄階段時間 ÷ 音訊長度，不含約 10 s 的模型載入。SRT 結構三種情況都乾淨：
序號連續、時間單調、無零長度 cue、分塊接縫無倒退或重疊（119.840 接 120.240、239.920 接 240.000），
cue 長度中位數約 6 s、32 字，沒有出現逐字一 cue 或超長 cue。

**但 240 秒窗長會漏字**：同一段音訊在 240 秒窗長下，第一窗中間有連續 23.5 秒的語音完全沒有
輸出（1767 字），120 秒窗長則無（1902 字）；以同片的 Breeze-ASR-25 逐字稿（1883 字）對照，
確認該 23.5 秒確實有語音。這是把預設窗長定為 120 秒的原因。

**VRAM 很緊**：0.6B ＋ 對齊器在 8 GB 卡上峰值已達 7.2–7.9 GiB。1.7B 未實測，8 GB 卡上
幾乎確定放不下。

#### Windows 注意事項

- **不要用 Microsoft Store 版的 Python 建 venv。** Store 版帶 UWP 檔案系統虛擬化，行程對
  `%LOCALAPPDATA%` 的讀寫會被轉向到
  `%LOCALAPPDATA%\Packages\PythonSoftwareFoundation.Python.3.11_*\LocalCache\Local\`，
  而且**讀取不會回退**到真實路徑：權重明明下載好了，換一個非 Store 的 Python 就看不到，
  `--model-dir` 指到真實路徑反而會 `FileNotFoundError`。用 python.org 版或 winget 版。
- **路徑長度**：torch 的 `_inductor/codegen/cuda/cutlass_lib_extensions/cutlass_mock_imports/`
  很深，venv 放在深層目錄時 `pip install torch` 會 `OSError: [WinError 206] 檔名或副檔名太長`。
  把 venv 放淺一點，或開啟 Windows 長路徑支援。
- **簡轉繁**：Qwen3-ASR 輸出**簡體中文**（Breeze-ASR-25 輸出繁體）。轉錄階段預設會做簡轉繁，
  但需要 `pip install opencc-python-reimplemented`；沒裝時會印 `[warn]` 並在
  `<stem>.corrections.json` 記下 `skipped_reason: "opencc missing"`。跑中文素材前請先裝。
  預設只轉字形（OpenCC `s2tw`）；要連詞彙一起換成台灣用語（`s2twp`，例如「視頻」換成「影片」）
  加 `--s2t-phrases`。台灣講者的錄音不要加：`s2twp` 會把講者說的「腳本」「對象」「優化」
  改成「指令碼」「物件」「最佳化」。

**仍未實測**：`language="Japanese"` 是否為上游接受的字串（文件只逐字出現
Chinese / English / Cantonese）、1.7B 權重、vLLM 後端。

## Overlay 設定

<!-- overlay-howto -->

設定分兩層：**profile** 是套件內建的一整組設定（`generic` 預設，`radiology` 內建但不預設
啟用），**overlay** 是你自己的檔案，疊在 profile 之上。程式碼裡沒有「某位使用者專屬」的
分支，所有個人化都走 overlay。

解析順序由高到低，先命中的贏：

```
CLI 參數 > 專案內 .lecture2notes/ > 家目錄 ~/.lecture2notes/ > profiles/<name>/ > 套件內建
```

可覆寫的檔名固定五個，某一層沒有那個檔就跳過該層（不會把值重設回預設）：

| 檔名 | 管什麼 | 疊加方式 |
|---|---|---|
| `note.frontmatter.yaml` | 筆記 frontmatter 的欄位與順序 | 整檔覆寫 |
| `note.template.md` | 骨架筆記的章節模板 | 整檔覆寫 |
| `corrections.json` | ASR 錯字對照表 | 逐鍵合併，高層勝 |
| `outputs.toml` | pbf／hub／viewer 開關與 `note.style` 預設 | 逐鍵合併，高層勝 |
| `privacy.toml` | 個資比對樣式 | 逐鍵合併，高層勝 |

內建 profile 有兩個：`generic`（預設）與 `radiology`（閱片 callout 模板、放射術語表、
病患識別模式，不預設啟用；用 `--profile radiology`，或在 overlay 的 `outputs.toml` 寫
`profile = "radiology"` 才會生效）。

把自己的設定變成 overlay，最快的方式是叫套件把範例寫出去：

```bash
l2n profile init                      # 寫到 ~/.lecture2notes
l2n profile init --dest D:/somewhere  # 寫到別的目錄
```

`profile init` **不覆蓋既有檔**：目標已經有的檔名一律保留並印 `kept existing file`，
只補缺的那幾個，所以升級後再跑一次是安全的。範例檔打包在套件內，一般 `pip install`
也拿得到（v0.2.1 起）。

要手動複製也可以，範例同時留在 repo 的 `examples/overlay-minimal/`：

```bash
# macOS / Linux
mkdir -p ~/.lecture2notes
cp examples/overlay-minimal/*.yaml examples/overlay-minimal/*.md \
   examples/overlay-minimal/*.json examples/overlay-minimal/*.toml ~/.lecture2notes/
```

```powershell
# Windows PowerShell
New-Item -ItemType Directory -Force $HOME\.lecture2notes | Out-Null
Copy-Item examples\overlay-minimal\note.frontmatter.yaml, examples\overlay-minimal\note.template.md, examples\overlay-minimal\outputs.toml, examples\overlay-minimal\privacy.toml, examples\overlay-minimal\corrections.json $HOME\.lecture2notes\
```

`examples/overlay-minimal/` 是五個檔案各一份的合法佔位範例（含 `消化層級` 這種自訂
frontmatter 欄位，註解說明 0–3 各代表什麼）。寫出來之後跑：

```bash
l2n profile show          # 每個生效的鍵，值與來源層
l2n profile show --json   # 同樣內容，每鍵含 value 與 source
```

範例裡定義的每一個鍵，來源層都會顯示 `user`。只想套用在某一門課，就把同樣的檔案放進課程
資料夾的 `./.lecture2notes/`，那一層比家目錄更高。

也可以不複製範例、自己手寫最小 overlay——例如把筆記預設風格改成 `faithful` 並打開
PotPlayer 章節檔輸出：

```bash
mkdir .lecture2notes
```

`.lecture2notes/outputs.toml`：

```toml
[note]
style = "faithful"

[pbf]
enabled = true
```

`.lecture2notes/corrections.json`：

```json
[
  { "heard": "轉職式學習", "correct": "轉移式學習", "source": "my-overlay" }
]
```

設定檔壞掉時不會默默用預設值：會印出檔案路徑與 `line N`、以 exit code 2 結束，而且那個
檔案一個鍵都不套用。改完一定要確認有生效——檔名拼錯不會報錯，只會安靜地不作用：

```bash
l2n profile show
```

它會印出每一項的最終值與它來自哪一層（cli／project／user／profile／builtin）。

## 當成 agent skill 安裝

`skill/` 是一份路由式技能：`SKILL.md` 只有一張「本次工作 -> 讀哪一份 reference」的表、
六條 HARD RULES 與完成條件，細節在 `skill/references/` 的六份文件裡。

```bash
l2n install-skill --all                  # 三家一次
l2n install-skill --target claude        # 只裝一家
l2n install-skill --dest D:/somewhere    # 自訂目錄
l2n install-skill --check --all          # 比對內容 hash，有 drift 時 exit 2
```

`skill/` 打包在 wheel 裡，所以一般 `pip install lecture2notes` 之後就能直接部署，不需要
clone（v0.2.1 起；v0.2.0 只有 editable 安裝才行）。沒安裝套件時，從 repo 根目錄直接跑
`python install.py --all` 也可以。

| `--target` | 目標目錄 |
|---|---|
| `claude` | `~/.claude/skills/lecture2notes` |
| `codex` | `~/.agents/skills/lecture2notes` |
| `opencode` | `~/.config/opencode/skills/lecture2notes` |

安裝是**複製**不是 symlink，並且**不會覆蓋目標目錄裡既有的那五個 overlay 檔名**，
所以更新 skill 不會弄丟你的設定。每個目標會寫一份 `.installed.json`（`version`、
`source_sha256`、`installed_at`、`target`）；`--check` 會從目標的實際檔案重算 hash 比對，
不是讀這份紀錄，所以手改過的目標一定抓得到。

## 版本說明

版本號定義在 `pyproject.toml`，`l2n --version` 印的就是它。

### v0.1.0

第一條可用的管線，從影片做到可追溯的筆記：

- **轉錄**（`transcribe`）：Breeze-ASR-25、faster-whisper、whisper.cpp、Qwen3-ASR 四個引擎，
  錯字對照表、幻覺行偵測，以及官方字幕的時間偏移量測與校正（`calibrate-subs`）。
- **影格**（`frames`）：interval 與 scene 兩種抓圖模式、去重與策展；`ocr` 以 RapidOCR
  取文字並併回正規 JSON。
- **正規 JSON v2**：版本化 schema、驗證器、`migrate` 從舊格式升版。
- **筆記**（`render`）：確定性的骨架筆記，配一份撰寫規範與 `check note` 的機器檢查。
- **輸出**：時間同步 viewer、`pbf`、課程首頁 `hub`、`check --all` 四階段驗收。
- **上游標示**：`ATTRIBUTION.md` 與 `NOTICE`，逐檔列出衍生關係。

### v0.2.0

把 v0.1.0 的各個階段收成一個可以交付的東西：

- **`run`**：transcribe、frames、render、viewer 一次跑完。
- **`publish`**：交易式發佈，中途失敗不留半套產物。
- **profile／overlay 分層設定**：`profile show` 看得到每個值來自哪一層。
- **`install-skill`**：一鍵安裝成 Claude Code、Codex、OpenCode 三家共用的 agent skill；
  `--check` 從目標的實際檔案重算 hash。
- **CI**：ubuntu 與 windows，另有一個在 cp950 主控台下跑的 job。
- **端到端測試**：用 repo 內的短片 fixture 跑真實管線（`-m e2e`）。
- **檢查規則 R9 到 R11**：題目與 `[推論]`（R9）、骨架殘留比例（R10）、
  同一句跨章節重複（R11），外加 `unexpanded_segments` 與 `ai_draft_remaining` 兩個數字。
- **`condense`／`scaffold`**：逐字稿壓成一分鐘一行；產出待填的 JSON 骨架。
- **撰寫規範升到 1.3**（v0.3.1 已再升到 1.4，見「v0.3.1」）。

- **Qwen3-ASR 真機實測**：0.6B＋ForcedAligner 已在 RTX 4060 Laptop 8 GB（Windows 11）實跑，
  數據見上方引擎相容表；實跑修掉四個缺陷（尾端極短分塊使整場失敗、未給對照表時簡轉繁
  不執行、240 秒窗會漏掉一段語音故預設改 120 秒、gpu 測試恆 skip）。

**尚未實測**：Qwen3-ASR 1.7B（8 GB 顯示卡上 0.6B 峰值已達 7.2–7.9 GiB）、vLLM 後端、日文，
以及 Linux／macOS 上的任何真機轉錄（CI 只跑 tiny 模型的 CPU 路徑）。

**已知限制**：`l2n check transcribe` 只驗字幕的結構（序號、時間碼、幻覺迴圈），看不見
內容缺失——實測中漏掉 23.5 秒語音的字幕仍是 0 errors。重要場次請抽查逐字稿，或用第二個
引擎對照。

### v0.2.1

一個打包缺陷的修正。v0.2.0 的 wheel 不含 `skill/`、`docs/note-writing-guideline.md` 與
`examples/overlay-minimal/`，因為這三者住在 repo 根目錄而不在套件裡。結果是用
`pip install lecture2notes` 的人跑 `l2n install-skill` 只會拿到
`skill source directory not found`，`render --expand-prompt` 印得出規範檔路徑卻印不出
規範內容，overlay 範例則根本拿不到。

- **打包**：build backend 由 setuptools 換成 hatchling，用 `force-include` 在建置時把這
  三者映射進 `lecture2notes/_bundled/`。repo 內的原檔仍是唯一可編輯的來源，工作目錄不會
  多出第二份複本。
- **執行期**：新增 `lecture2notes.resources`，先找 repo 原檔、找不到才退回套件內的
  `_bundled`（`importlib.resources`），editable 與一般安裝都能用。
- **`l2n profile init`**：把 overlay 範例寫進 `~/.lecture2notes`（或 `--dest`），
  已存在的檔一律保留不覆蓋。
- **測試**：新增 `-m packaging` 的整合測試，真的建 wheel、裝進乾淨 venv，驗
  `install-skill --all`／`--check`／`render --expand-prompt`／`profile init` 四項；預設
  deselect（慢），CI 有獨立的 `packaging` job。

行為沒有其他改變：`render` 仍是確定性的，`install-skill --check` 的 drift hash 算法與
既有的 `.installed.json` 相容。

### v0.3.1

schema 2.1、雙語字幕、播放網頁改版、Obsidian 筆記的時間碼連結與分流，以及多輪實地使用的修正。
**舊版使用者請升級**：這一版寫出 `"schema_version": "2.1"`，舊版 `l2n check json` 會拒絕它（見下方說明）。
0.3.0 只以開發版號（0.3.0.devN）在分支上流通過，沒有獨立發版。


- **撰寫規範 1.4**：讀者層級、名詞小辭典、正確性清單、台灣譯名對照表（附錄 C），
  機器規則 R12 到 R14，R5／R8 擴到 `# 閱片`，R9 檢查每題的收合答案（見上方「撰寫規範 1.4」）。
- **`l2n review-prompt`**：獨立驗收交辦書，子命令由 17 個變成 18 個。
- **`check json`**：多兩條 warning——禁用譯名（`forbidden_term`）與 `frame_ocr` 裡的電子郵件
  樣式（`frame_ocr_email`）。
- **`l2n ocr --skip-frames <glob 或時間範圍>`**：參與者面板、聊天室的影格不做 OCR，
  快取裡舊的文字也不再併入。
- **`l2n frames` 重新併入時保留已挑好的 `frame`**：只填 `null` 的；要全部重設才加 `--force`。
- **schema**：頂層選填 `editorial_notes_zh`（四段弧寫這裡），`render` 印在 Summary 的摺疊 callout。
- **schema 2.1**：新增選填欄位 `lines`（逐句字幕，可帶 `zh`）、`segments[].question`
  （每段一題，`answer_sec` 標講解處）、`segments[].triage`（新知／已知／複習）、
  `triage_overall`（看之前的分流結論）。`check json` 同時接受 2.0 與 2.1；2.0 文件帶了這些欄位
  會報錯，用 `l2n migrate` 升級（只改版本號、留 `.bak`）。
- **`l2n lines`**、**`l2n triage-prompt`**：把字幕寫進 `lines`；用本機 vault 找每段可能已有的
  筆記，印出分流交辦書。子命令由 18 個變成 20 個。
- **字幕解析**：接受沒補零或沒有小時的時間碼、WebVTT 檔頭／cue 識別碼／NOTE 區塊／行內標籤；
  新增 `dedupe_cues` 合併重複與捲動式字幕。
- **雙語字幕 `l2n bilingual export|status|merge`**（與 `transcribe --bilingual`）：分批交給 LLM
  翻譯，合併時驗證每個 cue 剛好一句譯文、時間碼不變，產出 `.en.srt`／`.zh.srt`／`.bi.srt`
  （中上原下）並寫入 `lines[].zh`。術語用同名講義與錯字對照表校正；原文字幕不改。子命令變成 21 個。
- **viewer 改版**：章節時間軸（已知段淡色）、影片上的雙語字幕（`C` 切換）、題目模式、分流與
  「只播必看段」、續播位置、問 AI（`Q`，複製網址與前後逐字稿）、快捷鍵（`J/K`、`A/B`、`[ ]`、`S`、`?`），
  手機改為影片固定在上、下方分頁。所有路徑仍是相對路徑，絕對網址由頁面自己算出。投影片時間改用
  `frames.json` 的 `timestamp_sec`，`-0445b.png` 這類補抽檔名也讀得懂。
- **`triage-prompt`**：`--out`（失敗不留檔、錯誤只到 stderr）、`--scope`、`L2N_VAULT`；排除本講座
  自己產生的筆記；英文關鍵字改為整字比對。
- **`l2n render --media-base-url <網址>`**（或 `L2N_MEDIA_BASE_URL`、overlay `[note] media_base_url`）：
  骨架裡的時間變成 `[▶ mm:ss](網址/影片#t=秒)`；`## 題目` 直接用每段的 `question`（附講解處連結），
  不足 8 題用 `questions_zh` 補；新增 `## 分流`；`已知` 段只寫一行並連到既有筆記。課程首頁卡片顯示分流結論。
- **實地回報修正**：`l2n frames` 對串流起點偏移與可變影格率發出警告；`check note` R8 只認整格補位字串、
  R7 放過 PMID 與一般敘述；新增 R15（「」引文要找得到出處）與 `check json` 的 `frame_ocr_url_id`；
  `l2n render --refresh` 只更新 JSON 衍生區塊（Summary 重點、分流、References）並留 `.bak`；
  `l2n --where` 印出實際載入的安裝；課程首頁搜尋改用講題稱呼各場；擴寫交辦書把獨立驗收列為必做。
- **第六輪實地回報**：備份不再覆蓋舊的 `.bak`（改加時間戳）；`render --upgrade` 會替「就是 JSON 重點投影」的
  舊 Summary 加 fence（自己寫的不加，並說明）；新增 `render --embed-names`（嵌圖只寫檔名，筆記放進 vault 不破圖，
  R2 也照檔名找）；`number_unsupported` 略過題號（第 N 題、Q10、N 號），沒有投影片 OCR 時改說「無 OCR 可比對」。
- **影像串流晚於容器起點**（實檔：影像 3.8 秒、音訊與容器 0）：PySceneDetect 從第一個影像畫面起算，
  換頁時間因此早了 3.8 秒、抽到的是換頁前的畫面；現在改用容器時間軸。之前產生的 `frames.json` 要用
  `l2n frames --force` 重抓。`number_unsupported` 對整條標明「投影片」的條列不再逐數字報。
- **`l2n render --upgrade`**：早期 v4.md 補上缺的必要章節、錯字對照表、分流與風格標記，既有內容不動、留 `.bak`。
- **影片起點偏移**：實測 Chromium 對 start_time 3.8 秒的檔案從 3.8 秒起算，而 l2n 的時間都從第一個畫面起算；
  viewer 與 `render --media-base-url` 現在用 ffprobe 量出偏移並自動補上，`l2n frames` 的警告也改為說明這件事。
  `number_unsupported` 不再把時間碼、年份與標明「投影片」的數字當成問題，字幕裡的中文與英文數字會先正規化。
- **早期資料升級（2024TSIR 實地回報）**：`migrate` 用 ffprobe 校正截斷的 `duration_sec` 並對齊最後一段、
  把早期的 `kind: "speaker"` 轉成 synthesis；`check json` 新增 `number_unsupported`（摘要數字本段沒說、
  只在投影片、或在別段）並略過附屬 JSON；R2 也到 JSON 所在資料夾找影格；`triage-prompt --exclude`。
- **`l2n migrate` 拒絕非講座 JSON**：沒有 `segments` 的檔案（例如其他工具的 `*.timing-fixes.json`）
  不再被包成空的講座骨架，回報後原檔不動（exit 2）。

> **舊版使用者請升級。** 這一版寫出的 JSON 是 `"schema_version": "2.1"`，舊版 `l2n check json`
> 只認 `"2.0"`，會回報 `schema_version must be '2.0', got '2.1'`（exit 2）。這代表程式該升級，
> **不要**把檔案的版本號改回 2.0 或刪掉新欄位：`pip install -U lecture2notes`
> （或在 clone 裡 `git pull` 後 `pip install -e .`），再跑 `l2n install-skill` 更新 skill。

### v0.3.2

補上三個在 0.3.1 發版前就寫好、卻沒有合併進 main 的修正。

- **`l2n ocr --skip-frames` 一併清掉快取**：被略過的影格在 `<stem>.frames_ocr.json` 裡的舊文字也刪除，
  下次 `scaffold` 不會再把參與者面板、聊天室的文字併回 JSON。
- **`l2n scaffold` 的 `source.video` 用字幕旁實際存在的影片**（.mkv、.webm、.mov、.ts 等），
  不再一律寫成 `<stem>.mp4`。
- **R7 病歷號樣式要求至少一個數字**：「假病歷號與生日」「病歷號或是生日」這類敘述不再誤報。

### v0.3.3

處理 3 小時以上長講座與台灣講者素材時發現的問題。

- **faster-whisper 家族（含 `breeze_ct2`）超過 1 小時自動切 30 分鐘一窗**：這兩個引擎會把整段
  音訊的特徵一次算進記憶體，3.4 小時要 3.42 GiB，記憶體不夠就 `MemoryError`。沒切窗時
  記憶體不足會提示 `--chunk-sec 1800`。`l2n run` 也接受 `--chunk-sec`。
- **切窗接縫不再斷句、重複**：相鄰兩窗重疊（最多 30 秒、窗長的一成），每窗只保留起點在
  重疊中點自己這一側的 cue，窗首窗尾被切斷的句子、重複短句與零碎字幕都落在被丟掉的那側。
  同一場轉錄的各窗共用一次載入的模型。
- **簡轉繁預設只轉字形（`s2tw`）**：轉錄與 OCR 原本用 `s2twp`，會把台灣講者說的
  「腳本」「對象」「優化」改成「指令碼」「物件」「最佳化」。詞彙轉換改成 `--s2t-phrases` 選配。
- **`check note` R15 不再掃 `## 分流` 與 References 區塊**：分流理由引用的是 vault 其他筆記，
  References 引用的是論文，都不是講者的話，也無法在筆記端修。段落標題裡的「」也不再判讀。
- **`l2n run` 停在 scaffold（JSON 還沒寫）時回 exit 1**：機械階段都成功、等語言模型接手，
  不算失敗；exit 2 只留給產物有錯。

### v0.3.4

課程資料夾裡有一部分講座放在子資料夾（`<日期>/<日期>.json`、`<日期>/<日期>.viewer.html`、
`<日期>/frames/…`）時，首頁也能收錄。

```bash
l2n hub ./course-folder --subdirs --output index.html --preflight   # 先看會寫什麼、收哪些講座
l2n hub ./course-folder --subdirs --output index.html
```

- **`l2n hub --subdirs`**：除了課程資料夾本身，也掃描下一層子資料夾（只一層；`frames`
  與 `_`、`.` 開頭的資料夾略過）。子資料夾講座的 viewer、縮圖連結，以及跨講座搜尋結果的
  深連結（`<子資料夾>/<stem>.viewer.html?t=秒`）都加上 `<子資料夾>/` 前綴，空白與全形字元
  照舊以百分比編碼。寫完後的連結檢查同樣涵蓋子資料夾，viewer 還沒建好的講座會被點名、回 exit 2。
- **`l2n hub --output NAME`**：首頁檔名（預設 `課程首頁.html`），例如 `index.html`。只接受檔名，
  不接受路徑，因為頁面上的連結都相對於課程資料夾。原本沒有設定檔名的 profile／overlay 鍵，
  所以用旗標。
- **`_titles.json` 的 key**：仍放在課程資料夾根目錄。子資料夾講座用 `"<子資料夾>/<stem>"`
  （一律正斜線，例如 `"20250315/20250315"`）；找不到時退回只用 `"<stem>"`。兩者都有時以
  含子資料夾的 key 為準。
- **排序**：子資料夾講座與根目錄講座混在一起，沿用同一個排序：先比 `no`、再比 stem，都以
  字串比較；沒有 `no` 的排在所有有編號的之後。日期當 stem 的講座因此依日期先後排列；
  想穿插在編號講座之間，就在 `_titles.json` 給它 `no`（位數要對齊，`"10"` 會排在 `"2"` 前面）。
- **只有 `segments` 是非空清單的 JSON 才算講座**：旁邊的報告檔（例如
  `<stem>.lecture_v4_report.json`，`segments` 是數字）不再讓 hub 當掉。
- **`--preflight` 也列出將收錄的講座**：每場一行
  `hub lecture <viewer 相對路徑> (ok | viewer missing)`，只讀檔，不寫任何東西。

### v0.3.5

- **影片中途改變解析度時 `l2n frames` 不再整段抓不到圖**：webm 轉 mp4 的直播錄影，
  前兩格 2468x1280、之後都是 2468x1186。PySceneDetect 以第一格的尺寸為準，之後每格都
  報 incorrect size 並略過，最後一個換頁也沒找到，而且沒有錯誤可以讓 `l2n run` 停下。
  現在 scene 模式先用 ffprobe 抽查開頭 30 格與串流宣告的寬高，不一致就印出 `[warn]`，
  用 ffmpeg 轉出一份固定尺寸（寬 640）、固定 10 fps、無聲的暫存副本，再用同一套
  PySceneDetect 偵測器與門檻掃它；變化發生在更後面時，PySceneDetect 一回報 incorrect size
  也改掃副本。副本的時間從第一個影像畫面起算，和直接掃原檔相同，容器起點的位移照舊補上；
  固定影格率也讓 VFR 檔的時間不再隨影格數漂移。副本建不出來時才退回 ffmpeg scene filter
  （實測它在同一支片只找到 PySceneDetect 76 個換頁裡的 40 個）。不需要再先手動重新編碼。

### v0.3.6

- **影格率不固定（VFR）的影片也改掃固定 10 fps 的副本**：實檔（r_frame_rate 60、
  avg_frame_rate 29.8 的 Zoom 錄影）直接掃描時，部分 PySceneDetect 版本用「格數 ÷ 名目 fps」
  換算時間，講座中段的換頁比瀏覽器早 7–11 秒，抽出的投影片也跟著錯。副本是固定影格率，
  格數換算出的時間就是播放器的時間。`l2n frames` 的 VFR 警告改為說明這件事：0.3.5 以前
  在這類檔案上產生的 frames.json 可能偏早，請 `l2n frames --force` 重抓。
- 實測確認：副本掃出的 8 個換頁時間，在 Chromium 播原檔時都在 T+0～2 秒內出現；
  抽圖用的 `ffmpeg -ss <秒> -i 原檔`（-ss 在 -i 前）取到的也是瀏覽器在該時間的畫面。
- 新增回歸測試：影像中斷 30 秒（音訊連續）時，三條偵測路徑都保留空隙後的正確時間。

### v0.3.7

- **`l2n hub` 改用自然排序**：講座仍是先比 `no`、再比 stem，沒有 `no` 的排在所有有編號的
  之後；但兩者裡的連續數字改當整數比較，`2016-2` 排在 `2016-10` 之前，`no` 的 `"2"` 也排在
  `"10"` 之前，不必再補零對齊位數。日期當 stem 的講座照樣依日期先後排列。實例：
  stem 為 `2016-1 …` 到 `2016-11 …` 的 11 場，舊版首頁排成 1、10、11、2、…、9。
- 更正 v0.3.6 說明：直接掃描 VFR 影片時，換頁時間是比瀏覽器「早」7–11 秒，不是「晚」。

### v0.3.8

- **`l2n frames --range START-END`：只補抓指定時段**（可重複，例如 `--range 56:00-58:30`）。
  既有影格與 manifest 全部保留，同名檔案不覆寫也不刪除，JSON 已挑好的 `frame` 不動，
  新影格併入各段的 `frames`。之前補抓只能整場 `--force` 重跑：manifest 被改寫，
  interval 去重時還會刪掉剛好同名、審稿人已挑好的影格。範圍內沒有新影格時回 exit 1。
- **`l2n frames --rehash`**：塗黑影格上的個資之後，重算 manifest 的 sha256，不重新抓圖。
- **網路路徑警告**：影片在 `\\server\share` 這類 UNC 路徑時，`l2n frames`（含 `run`）
  提醒先複製到本機；經 SMB 解碼大檔曾在隨機位置出現 ffmpeg `partial file` 而中斷。
- **scene 抓圖過少時建議改用 interval**：20 分鐘以上的講座平均每 10 分鐘不到 1 張時，
  印出 `[warn]` 建議 `--mode interval --every 30`（低對比投影片常被漏抓）。

### v0.3.9（本版）

- **讀出講義 PDF 的簡報者備註**：PowerPoint 匯出 PDF 時，講者備註存成每頁的 text annotation
  （標題「簡報者備註」），pdftotext 讀不到，筆記因此整批漏收。實例：一門 8 講的課有 5 份講義
  帶備註，其中一則修正了投影片的說法（4% 對 24% 是最後被診斷為 Stage II–III 的比例，
  不是進展成 Stage II–III）。講義預設是同名 `<stem>.pdf`，`--handout` 可另指。
  - `l2n render --expand-prompt` 與 `l2n review-prompt` 寫出講義路徑，並逐頁全文列出備註
    （`p.N〔簡報者備註〕…`），要求用到時標出處「講義備註 p.N」。
  - `l2n review-prompt` 另列「筆記沒標出處、用詞也看不出用過」的備註頁，給驗收者逐頁判斷。
  - `l2n check note`（含 `check --all`）：講義有備註、筆記卻完全沒引用時發 `warn handout_notes`；
    另印 `handout_note_pages`／`handout_note_pages_cited` 兩個計數。只是警告，不擋交付：
    重述投影片的備註本來就不必寫進筆記；全部都不必補時，在 References 寫一行
    「講義備註已讀（p.1–N），無需補充」即可消掉警告（超過 5 頁的範圍不算逐頁引用）。
  - `l2n bilingual` 的術語表也收備註裡的術語。
  - 需要 PyMuPDF（`pip install "lecture2notes[handout]"`）。講義是 PDF 卻沒裝時，check 與提示詞
    都會明說「備註沒讀到」，不當作沒有備註。

## 開發與測試

```bash
.venv\Scripts\python -m pytest
```

測試不需要網路，也不需要模型權重；需要 CUDA 的測試以 `@pytest.mark.gpu` 標記，
沒有 GPU 時自動跳過。

打包測試另外標記，預設不跑（它會真的建一顆 wheel 再裝進臨時 venv，要好幾十秒）：

```bash
.venv\Scripts\python -m pytest -m packaging
```

## 授權

MIT，見 [LICENSE](LICENSE)。上游與第三方的授權聲明收錄於 [`NOTICE`](NOTICE)，
逐檔的衍生關係列於 [`ATTRIBUTION.md`](ATTRIBUTION.md)。

## 致謝

部分設計修改自（Adapted from）<https://github.com/drpwchen/lecture-to-notes>（MIT）。
經逐檔比對，本專案 `src/lecture2notes/` 下沒有任何檔案直接複製上游程式碼；上述措辭指的是
部分模組的流程階段設計參考自上游對應腳本（例如投影片抓圖後 OCR、逐字稿轉錄、筆記/JSON
機器審核、課程首頁），實作（函式名稱、資料流、範圍）皆為獨立撰寫。逐檔的衍生關係、對應
上游路徑與上游 commit hash 完整列於 [`ATTRIBUTION.md`](ATTRIBUTION.md)，上游 MIT LICENSE
全文收錄於 [`NOTICE`](NOTICE)。

兩者的主要差異：

- **profile／overlay 分層**：上游是單一整包腳本；本專案把設定拆成套件內建 `generic` 詞庫
  profile 與可疊加的 `radiology` overlay，兩者互不污染。
- **schema v2**：本專案的正規 lecture JSON 有版本化 schema（`schema_version`、`source`、
  `quotes_zh` 等欄位與驗證器），上游沒有對應的正規 schema 模組。
- **官方字幕偏移校正**：本專案有獨立的字幕/逐字稿時間偏移量測與線性校正流程
  （`engines/calibrate.py`），上游沒有這個階段。
- **撰寫規範與機器檢查**：本專案的筆記撰寫規則（`notes/rules.py`）與四階段機器檢查
  （`acceptance/check.py`、`acceptance/audit.py`）自成一套合約，檢查項目與上游的
  frontmatter／wikilink／citation 審核完全不同。
- **三家 skill 安裝器**：本專案可一鍵安裝為 Claude Code、Codex、OpenCode 三家 AI 代理共用的
  skill（`install-skill` 子命令），上游沒有這個發佈形式。
