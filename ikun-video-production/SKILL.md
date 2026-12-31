---
name: ikun-video-production
description: "酒店短视频制作、ChatCut 排轨、剪映交接、抖音蓝V发布包、双画幅封面（竖屏和横屏）。适用于用酒店实拍素材制作新片，或继续本期酒店视频的审片、交付与修改。不用于非酒店视频、纯软件答疑、通用转码或与本期视频无关的文案和海报。"
---

# ikun 酒店短视频制作 · Codex v2.3.2

## 各阶段必读文件

Python 3.10+ 可用时，先运行 `python -B scripts/read_phase.py 阶段编号 --log 临时目录/phase-reads.jsonl`（脚本路径相对于技能目录，编号例如 `6A`），逐一阅读输出。它按下表打开原文，并追加路径、文件摘要值和读取时间。日志只证明文件已读出。输出被截断时必须按文件分段补读。Python 不可用时手动通读 Phase 0 对应文件并报告依赖缺失。

每个 Phase 开始前，按下表从本技能目录**完整读取**该行所有文件，随后在回复里逐个列明「Phase 编号、已读文件路径」，再做本阶段工作。Phase 6 分 6A、6B 两次执行。跨阶段重复出现的文件也要重读。换会话、上下文压缩、文件更新或返工回到某阶段时，重新读取并汇报。禁止凭摘要、旧对话、记忆或只读局部章节执行。文件缺失、无法打开或输出截断时，补读至完整再继续，无法补齐就停下说明。

| Phase | 开始前完整读取的文件 |
| --- | --- |
| 0 工具预检 | `references/tool-preflight.md`、`references/automation.md` |
| 1 建档 | `references/workspace-memory-template.md`、`references/automation.md` |
| 2 单店记忆与资料 | `references/workspace-memory-template.md`、`references/interview-checklist.md`、`references/automation.md` |
| 3 内置访谈 | `references/interview-checklist.md`、`references/luxury-aesthetic-guide.md`、`references/automation.md` |
| 4 审片与分镜审批 | `references/tool-preflight.md`、`references/footage-and-color-guide.md`、`references/luxury-aesthetic-guide.md`、`references/storyboard-template.md`、`references/automation.md` |
| 5 执行与发布包 | `references/storyboard-template.md`、`references/footage-and-color-guide.md`、`references/luxury-aesthetic-guide.md`、`references/publish-and-cover-guide.md`、`references/automation.md` |
| 6A 内置封面访谈与双封面 | `references/publish-and-cover-guide.md`、`references/luxury-aesthetic-guide.md`、`references/automation.md` |
| 6B 返修与记忆 | `references/workspace-memory-template.md`、`references/footage-and-color-guide.md`、`references/luxury-aesthetic-guide.md`、`references/storyboard-template.md`、`references/publish-and-cover-guide.md`、`references/automation.md` |

## 程序执行要求

以本技能目录为基准，按 `references/automation.md` 运行随附脚本。只在本期酒店项目和指定临时目录写运行记录，禁止向技能仓库写入素材、工程或单店记忆。

- Phase 0 执行 `scripts/preflight.py`。Phase 1 必须通过 `scripts/init_project.py` 建档或接续，Phase 2 仍亲自读记忆。每条新视频用独立项目状态。每次重新预检立即撤销旧结果，复检通过后也要用最新报告接续。
- Phase 3 用 `scripts/project_state.py` 记录文案分支和四次独立问答。Phase 4 用 `scripts/inspect_footage.py` 抽帧，逐图查看后填写记录。必须先用 `scripts/selection.py build` 生成网页，收到用户粘贴的结果并用 `accept` 验证后才写分镜。提交分镜前锁定字幕和动效文字。先执行 `submit`，发完整表并硬停。只在用户批准后执行 `approve`。
- Phase 5 和返修执行前先运行 `gate`。`copy` 只复制已核准素材和文案。处理时用 `scripts/check_orientation.py`、`scripts/check_duration.py`、`scripts/check_alpha.py`、`scripts/check_copy.py` 检查。ChatCut 真实回读后运行 `scripts/delivery_qa.py`，排轨、发布、双封面依次验收 `edit`、`publish`、`final`。返修更新清单再验收。
- 命令失败、证据缺失、仍有未复核项就停止对应操作。禁止伪造问答、审批、回读或通过状态，禁止用脚本代替目视审片。脚本无法从聊天外独立鉴定用户答复，必须对照本轮原话。

## 逐题交互

- 全流程有结构化提问工具就用，每次调用只传一道题。没有工具就用纯文本。两种方式都给选项编号，将推荐项排第一并标记 `1. (Recommended)`，允许用户自填。按参考文件选取适合本期的候选项，工具自带自由输入时无需重复添加自定义按钮。
- **问完立即停下，等用户实际回答后才能继续。** 即使工具异步返回也必须等待。禁止合并提问、连续发题、边等边做、把超时或预选项当成答案。一个条目包含多个决定时拆开问。参考文件中的列表是候选库，不整表发给用户。
- Phase 3 和 Phase 6A 的访谈均由本技能直接主持，无需外部访谈技能。四大风格必须每条视频逐一直接确认。只有在本次对话中已直问并得到本条视频的明确答复时才记为已答。用户预先给出的风格放在对应题中逐项确认。只说「按上次」「你定」或只给参考图时，仍要逐项提出具体选择并等确认，禁止推断。脚本只过滤纯推脱答复。Codex 须判断原答是否解决当前问题，例如「默认竖屏不变」只确认画幅，不能确认音乐。未解决就留在本题，不写入已确认状态。

## Core Rules

- **Script-First Branching (有文案直接看文案，无文案才问卖点)**: In Phase 3, ALWAYS ask for the script FIRST. If provided, derive focus directly from it (cross-checking hotel docs without silent edits) and **SKIP asking selling points**. Ask for 1-3 hero selling points ONLY for no-script visual videos.
- **Ask Every Style Directly (四大风格每条直问，绝不写死)**: NEVER hardcode a fixed aesthetic. In Phase 3, **ALWAYS ask directly for EVERY video** (NEVER skip any of the four direct questions, even if the user described preferences earlier or a memory exists): (1) **Video Style**, (2) **Motion & Caption Style**, (3) **Unique Bespoke Ending (`HF-END`, different every video)**, (4) **Music Style & Soundscape**. Use `references/luxury-aesthetic-guide.md` as a multi-style playbook (apply Ultra-Luxury bar ONLY when chosen).
- **ZERO Stretching + Animated Cross-Orientation Multi-Panel (严禁拉伸 + 跨方向分屏动效)**:
  - **BAN**: NEVER stretch 16:9<->9:16, NEVER use `scaleX != scaleY` / "Stretch to Fill" / bare `ffmpeg -vf scale=1080:1920` or `scale=1920:1080`. Detect real orientation via `ffprobe` (`width`/`height`/`SAR`/`DAR` + `rotation` side_data) and preserve native aspect (`setsar=1`) in `ffmpeg`.
  - **Cross-Orientation** (`references/luxury-aesthetic-guide.md` Sec 2B): (1) **Animated 2/3-Panel Collage (Recommended)** - 3 portrait clips side-by-side in 16:9, OR 3 landscape clips stacked vertically in 9:16 (or 2-panel split), with staggered ease-out slide/fade, gentle Ken Burns drift, and decoupled alpha V3 `1px` hairline dividers; stack clips independently on ChatCut (`V1a/V1b/V1c`) with `scaleX == scaleY`; (2) **Uniform Scale-to-Fill Crop**; (3) **Blurred-BG Fit** or **Missing-Shot Gate**.
- **ZERO Physical Clip Trimming (无论多长一律全片不裁)**: NEVER use `-ss`, `-t`, `-to`, `trim`, or `atrim` in `05_work/processed-footage/`, regardless of clip length or shaky head/tail! Export **100% full original duration**. ALL cutting & steady-window selection MUST happen **non-destructively on ChatCut V1** so handles drag out freely in BOTH ChatCut and exported JianYing Pro drafts.
- **Strict Track Decoupling (动效与底片绝对分离)**: NEVER embed V1 footage in HyperFrames (`<video>` baked in) and NEVER burn overlays onto V1 via `ffmpeg overlay`/`drawtext`! Export every overlay (openers, titles, badges, multi-panel hairline dividers, transparent `HF-END`) as **standalone transparent-alpha ProRes 4444 `.mov` (`yuva444p10le`)** on **Track V3** (exports free to JianYing Pro with 0 AI-motion paywall!). Pure opaque full-frame cards go on **Track V2**. Editing/replacing ANY V1 clip MUST leave V3/V2 intact.
- **JianYing Pro Lossless Handoff (防导出剪映丢转场)**: **BAN incompatible ChatCut-exclusive transitions**! For dissolves, use **Cross-Track `0.4s-0.5s` Overlap + Opacity Fade-In (`0%->100%`)** (100% lossless in JianYing), OR **Clean Hard Cuts** on V1 for 1-click JianYing `应用到全部`.
- **Strict Verbatim Text Lock (一字不差、零错别字)**: EVERY ChatCut subtitle, HyperFrames string, AND Cover text MUST match `01_script/` (or user-confirmed copy) **100% character-for-character**. **NEVER trust raw ASR** - overwrite every caption directly from `01_script/` verbatim (line breaks only). Flag script vs. hotel-doc conflicts in `storyboard-plan.md`; NEVER silently edit wording. Character-diff all strings before delivery until **0 typos / 0 deviations** remain.
- **Fresh Design Mandate & Scoped Memory**: NEVER **list**, open, clone, or reference other ChatCut drafts or prior HyperFrames code. Always create a **brand-new empty local ChatCut project**. Honor factual rules in `.agents/rules/video-revision-memory.md` (and `~/.codex/AGENTS.md`), NEVER inheriting old drafts or fixed style defaults.
- **Hotel Knowledge & Visual-First Screening**: Discover `*视频类型分类*`, `*酒店详情介绍以及卖点*`, and all other workspace hotel docs alongside `01_script/`. Visually inspect frames across the FULL clip (`ffmpeg` contact sheet + individual frames) + `ffprobe` metadata before mapping shots.
- **Slow-Motion Long Takes + 3-Tier Shake Salvage**: Prefer **1 steady slow-motion shot per 1-2 matching sentences (6s-12s+)** without choppy cuts, keeping smooth slow camera movement across V1 (unless user approves an exception like talking-head). (1) `Partial Stable`: keep 100% full clip, soft-trim on ChatCut V1; (2) fixable shake: full-clip stabilize (ChatCut native or `ffmpeg` `vidstab`) + QA; (3) reject ONLY unsalvageable or still-shaky/warped clips.
- **Strict Script-to-Visual Match & Missing-Shot Gate**: Every beat must match narration visually (span 2 sentences ONLY when BOTH fit). If any line lacks usable clips, **pause and ask the user** to drop missing clips into chat.
- **Unified Color Grading & Zero "灰片"**: Ask color look in the Phase 3 interview. Detect ALL Log/flat/HLG ("灰片") clips; restore Rec.709 first (full clip, native aspect), then unify exposure/WB/tone across V1 (tightly matching paired multi-panel clips) with contact-sheet QA.
- **Anti-Offline Workspace Copy**: Inspect chat-dropped clips read-only during planning, then **COPY (never move) ONLY USED assets** into `<project-folder>/03_footage/` (`02_voiceover/`, `04_audio_bgm/`, `01_script/`). Import workspace paths inside `<project-folder>/` ONLY so ChatCut and exported JianYing drafts never go offline.
- **BGM via Gemini Web Lyria 3 Pro Handoff (Zero `gemini-api` CLI)**: **NEVER check/ask about `gemini-api` CLI**. Ask Gemini Pro web quota & estimated usage -> after explicit user approval of `storyboard-plan.md`, output a **ready-to-paste Lyria 3 Pro prompt** -> user drops `.mp3`/`.wav` in chat -> COPY into `04_audio_bgm/` -> import to ChatCut A2. Fallback: **ChatCut Desktop built-in BGM** matching chosen Music Style or user BGM.
- **No Premature Execution & Zero Surprise Credits**: Never copy bulk media, process video, render HyperFrames, or interact with any ChatCut project before explicit user approval of `storyboard-plan.md`. Use **ChatCut Desktop MCP (`chatcut_desktop`)** + HyperFrames only (no Remotion; 0 ChatCut cloud credits by default). Never modify/move originals outside `<project-folder>/`.

## Phase 0 工具预检（必须先通过）

开工或接续先按 `references/tool-preflight.md` 实测 `chatcut_desktop` MCP、`ffmpeg` / `ffprobe`（libvidstab 两个滤镜）、Node.js 和 HyperFrames（按预检路径顺序查找，报告实际路径与重复警告，美感模型只提示）。只检查工具可用性，绝不触碰任何 ChatCut 草稿。任一项缺失或无法验证，列明缺什么、怎么安装或修复，**立即停止**。不得建项目、手写替代、降级开工或假装已排轨。修复后全部复检通过才可继续。

## Phase 1: Project Folder Naming & Workspace Memory Auto-Init

1. Ask project folder name (offer 2-3 `YYYYMMDD-topic-name` options + Other).
2. Sanitize illegal path characters and create:

```text
<project-folder>/
├── AGENTS.md
├── .agents/rules/video-revision-memory.md
├── 01_script/
├── 02_voiceover/
├── 03_footage/
├── 04_audio_bgm/
└── 05_work/
    ├── _inspect/
    ├── hyperframes-assets/
    ├── processed-footage/
    └── covers/
```

3. 先定位当前酒店项目工作区的单店记忆（默认 `<project-folder>/.agents/rules/video-revision-memory.md`）。若用户已为同一酒店指定共享工作区，复用该工作区已有的单店记忆。无法确认归属时先问用户。确认该店尚无记忆文件时，按 `references/workspace-memory-template.md` 创建。已存在就保留原文。这里的项目根目录是当前酒店视频的工作目录，禁止把单店记录写进技能安装目录、其他酒店目录或全局文件。
4. 同步创建或更新 `<project-folder>/AGENTS.md`。用以下标记定位，只追加一次或原位更新标记内的内容，保留其他指令。下方示例使用默认路径，复用同店记忆时改为指向该文件的实际相对路径，后续读写均使用同一文件。核实目录和两个文件，回复实际路径。

```markdown
<!-- ikun-video-production:begin -->
制作或接续本项目的酒店视频前，必须先完整读取项目入口指定的 `.agents/rules/video-revision-memory.md`，向用户汇报生效要点。文件缺失或不可读时先报告并修复。不得把单店偏好用于其他酒店，每条视频都要逐一询问四大风格。
<!-- ikun-video-production:end -->
```

Codex 在会话启动时发现指令。后续从本项目根目录打开新会话。若同级 `AGENTS.override.md` 覆盖了入口，提醒用户。本次新写入的入口可能尚未自动生效，必须执行 Phase 2。接续项目时，预检后先显式读项目入口和单店文件并汇报，再恢复已核实的进度和待答问题。

## Phase 2: Workspace Memory & Full Hotel Knowledge Discovery

1. **首先显式打开并通读** `<project-folder>/AGENTS.md` 和它指向的 `.agents/rules/video-revision-memory.md`。即使已自动加载也必须读实际文件，禁止拿模板代替。先向用户汇报路径、品牌与封面规范、话术禁忌、调色和混音等生效要点，新模板明确报「暂无单店记录」。区分单店与全局规则，后者放在 `~/.codex/AGENTS.md` 的酒店视频通用段（定制 `CODEX_HOME` 时以其为准）。缺失或无法读取单店文件时停止，回到 Phase 1 修复。
2. Scan workspace recursively, **EXCLUDING**: `.agents/`, `.agent/`, `.git/`, `node_modules/`, lock files (`~$*`), other project folders containing `05_work/`, the current `05_work/` output tree (keep the current project’s source docs in scope), and standalone video drafts. Bucket into `*视频类型分类*`, `*酒店详情介绍以及卖点*`, and all other hotel docs (brand manuals, room tables, menus, guides, FAQs, logos).
3. Resolution: 1 match -> auto-read; multiple -> newest first `(Recommended)`, ask user; 0 matches -> ask path or fallback types (also check files containing both `酒店` and `卖点`). Read text directly; parse `.docx`/`.xlsx`/`.pdf` via tools/Python.
4. List loaded docs + memory status, present exact video types from `*视频类型分类*` as numbered options (plus `Custom`), and ask which type to produce.

## Phase 3: Script-First Interview (内置访谈，每条直问四大风格)

Read `references/interview-checklist.md` and `references/luxury-aesthetic-guide.md`.

1. **Inherit Facts First**: Summarize standing rules from `*视频类型分类*`, verified hotel facts, and `.agents/rules/video-revision-memory.md`.
2. **Ask One Question at a Time**. 文案优先，依次问四大风格。每个子问题单独问，得到答复后才能进入下一题。
   - **Q1. Script Intake First (文案优先)**: Ask if user has a script (paste or drop file) OR if this is a no-script visual video.
     - *If script provided*: Lock focus directly from the script, cross-check hotel facts (flag discrepancies in `storyboard-plan.md`), and **SKIP selling-point selection**.
     - *If NO script*: **Q1b** - Present verified highlights from `*酒店详情介绍以及卖点*` and ask which 1-3 hero selling points to prioritize.
   - **`[ALWAYS ASK]` Video Style & Pacing**: Vibe, long-take pacing (1-2 sentences/shot), and JianYing-safe transition style (clean hard cuts for 1-click JianYing `应用到全部`, OR lossless cross-track opacity dissolves; 3-4 options + Custom).
   - **`[ALWAYS ASK]` Motion & Caption Style**: HyperFrames motion style, energy, density, and subtitle look (3-4 options + Custom; 100% verbatim; decoupled alpha V3).
   - **`[ALWAYS ASK]` Unique Bespoke Ending (`HF-END`)**: THIS video's unique closing motion (3 fresh rotated concepts + Custom; verbatim copy, logo, V3 alpha vs. V2 card, duration). NEVER repeat past endings.
   - **`[ALWAYS ASK]` Music Style, Ambient & Gemini Web BGM Handoff**: Genre/mood/tempo (3-4 options + Custom), ambient policy, and BGM source (**Default: Gemini Web Lyria 3 Pro prompt handoff; NEVER ask about `gemini-api` CLI** vs. user BGM vs. ChatCut built-in BGM). Ask Gemini Pro quota, estimated usage, and ChatCut fallback.
   - **Color Grading & Log ("灰片") Check**: 4 unified looks (+ Custom / `.cube` LUT) and Log/HLG/flat check.
   - **Slow-Motion, Long-Take & Shake Handling**: Confirm smooth slow-mo + long-take pacing + 3-tier shake salvage (100% full-length clips preserved).
   - **Specs, Cross-Orientation Multi-Panel & Intake**: Aspect ratio (`9:16` vs `16:9`), platform (default Douyin Blue-V), fps, cross-orientation (**Animated 2/3-Panel Collage (Recommended)** vs. Uniform Crop vs. Blurred-BG Fit vs. Same-Orientation Only), VO type, silence trimming, and missing-shot pause policy.
3. Save confirmed brief to `<project-folder>/05_work/project-brief.md`. 四项风格分别记录用户本期的明确答复，任何一项未确认都停在访谈，不准进入审片和制作。

## Phase 4: Visual Audit, Missing-Shot Gate & Storyboard Approval

Read `references/footage-and-color-guide.md`, `references/luxury-aesthetic-guide.md`, and `references/storyboard-template.md`.

1. **Media Intake**: Prompt user to drop VO, candidate clips, optional BGM/logo (and script if not yet supplied) in chat or project folders. Wait for confirmation.
2. **Deep Visual & Technical Inspection (Read-Only)**:
   - Record path, resolution, **true rotated orientation (`9:16` vs `16:9`, checking `rotation` side_data + `SAR`/`DAR`)**, fps, duration, color metadata (`ffprobe`).
   - **全片抽帧审片**。按 `references/footage-and-color-guide.md` 对每条候选片用 `ffmpeg` 在 **10% / 25% / 45% / 65% / 85% / 95%** 抽帧拼 contact sheet，打开拼图并逐张看原帧。逐条写入 `05_work/_inspect/footage-audit.md`，在聊天中输出每条记录（内容、真实方向、构图、抖动等级、灰片与否、可用时长）。看不清或无法核实就标「不确定」，停下逐题问用户，禁止按文件名猜画面。
   - Log visual content, composition (`A/B/C`, horizon tilt), orientation & 2/3-panel potential, stability (`Smooth Slow`, `Smooth Fast`, `Partial Stable` with ChatCut soft-trim window, `Shaky - Try Stabilize`, `Unsalvageable Shake`), slow-mo usable duration (**6s-12s+ long takes**), and color/`灰片` status.
   - Cross-check script vs. hotel docs: flag typos/mismatches for user decision; NEVER silently edit wording. Recheck tool availability per `references/tool-preflight.md` (do NOT check `gemini-api` CLI).
3. **Script-to-Visual Mapping & Missing-Shot Gate**: Align VO to `01_script/` verbatim (or visual beats for no-script). Prefer same-orientation clips; group 2-3 cohesive cross-orientation clips into animated multi-panel layouts with decoupled V3 hairline dividers, OR Uniform Crop / Blurred-BG Fit; NEVER stretch. Map 1 shot/collage per 1-2 matching sentences; reserve tail room for `HF-END`. If ANY beat lacks usable clips: **STOP**, output a **Missing Shots Request Table**, and ask user to drop replacement clips.
4. **离线选片，停等用户回贴**。按 automation.md 读取逐镜画质，查看每格宽 540 的拼图及入围镜头原尺寸帧。每位提供 2–3 个编号候选和一句理由，文案决定分镜需求，画质先筛再排序。偏暗、发虚、过曝、C 级只能备选。无合格候选时补片或等用户明确指定。给出本地页面后停下。用户明确选择优先，不能代填结果。只允许在 _inspect 生成静音短预览，禁止导入短预览。
5. **Build Fresh Storyboard**: Save `<project-folder>/05_work/storyboard-plan.md` covering Style Anchor, `HF-END`, Verbatim Copy, Zero-Stretch & Multi-Panel Plan, Full-Length & Alpha Plan, JianYing-Safe Transition Plan, Missing-Shot Summary, BGM Plan, Media Copy Manifest, and Storyboard. 按 `references/automation.md` 为第 9 节每镜写实际审片编号和起止时间，替换示例与占位符，提交前完成确认正文与锁定字幕的逐字校验。

**分镜审批必须硬停。** 保存后在当前回复中发出完整分镜表（模板第 9 节），附文件路径、文案差异和待确认事项。若仍有分歧，先逐题解决并重新提交。审批时只问是否批准此版，随后结束本轮。收到用户明确批准当前版本（如「批准这版分镜，开始执行」）才可进入 Phase 5。修改后重新发完整表并再次等待。收到文件、沉默、含糊回复或 Codex 的 Plan 模式、任务计划、工具批准都不能代替用户审批。审批前只允许建档、读取资料、访谈、只读审片及输出审片图、选片短预览、离线页面和规划文档，禁止复制素材、处理底片、交付音乐提示词、渲染动效或操作 ChatCut 工程。

## Phase 5: Fresh Execution in ChatCut Desktop & Douyin Blue-V Copy Pack

进入执行前核对当前 `05_work/storyboard-plan.md` 与用户明确批准的版本一致，找不到批准证据就回到 Phase 4。渲染前完整读取已核验的 HyperFrames skill 并遵循其实际工具说明。

### Step 1: Selective Copy & Path Lock (Anti-Offline)

1. For every `USED` item outside `<project-folder>/`, **COPY (never move)** into `03_footage/`, `02_voiceover/`, `04_audio_bgm/`, or `01_script/` (save inline script UTF-8 as `01_script/script.md`). Copy approved logo if used.
2. Only reuse a same-size file after verifying identical contents. Append `_02` on any different content and verify copied bytes. Skip unused clips. Lock all downstream paths inside `<project-folder>/`.

### Step 1B: 新建并固定本期工程

首次执行先按 `references/automation.md` 核对 `gate`，在任何 ChatCut 原生处理、导入或排轨前，用 `create_project` 新建以项目文件夹命名的本地空白工程，使用已确认画布和帧率。只读回本次返回的工程及时间线，确认空轨并用 `scripts/chatcut.py` 绑定。禁止列举、打开、克隆、引用其他草稿。接续或返修只核对并使用已绑定 ID。身份缺失、回读失败或不符时停下，禁止猜测、切换或重复创建。

每个 `push_asset` 请求默认显式设置 `skipTranscription: true`。需要云端转写时必须先说明具体文件、将上传音频和用途，单独询问并等用户明确同意。分镜、工具权限或其他文件的批准均不能代替。按执行指南登记每份真实导入回执。

### Step 2: Full-Length, Native-Aspect Non-Destructive Processing (ZERO Trimming, ZERO Stretching!)

Follow `references/footage-and-color-guide.md`:

1. **NEVER Hard-Trim (`-ss`/`-t`/`-to`/`trim` BANNED) & NEVER Stretch**: Export **100% full original duration** at native display aspect ratio (`setsar=1`, rotation normalized) into `05_work/processed-footage/`. NEVER bake overlays or subtitles into footage.
2. **Stabilize & QA (`Shaky - Try Stabilize`)**: Prefer ChatCut native stabilization; else full-clip two-pass `ffmpeg` `vidstab` into `05_work/processed-footage/`. **QA Gate**: KEEP if steady/sharp; **REJECT** if still shaky/warped (swap backup or Missing-Shot Gate).
3. **曝光保护**。仅当访谈明确选择「电影感暗调」才可整体压暗，仍须达到亮度下限。其他情况只向亮处统一，按 automation.md 执行全长提亮、逐镜复测与对照。
4. **Full-Clip Slow-Mo & Two-Stage Grading**: Apply slow-mo (or ChatCut native speed) + two-stage grading across the **entire clip**: (1) restore ALL **灰片 (Log/HLG/Flat)** clips to Rec.709; (2) unify exposure/WB/tone across V1 (tightly matching paired multi-panel clips). Verify via `ffprobe`: `duration == original / speed_factor`, `SAR=1:1`, unchanged native `DAR`.
5. **Visual Grading & Proportion QA**: Inspect Before/After for restored 灰片 + contact sheet: ZERO grey clips, unified tone, ZERO stretched geometry.

### Step 3: Acquire BGM via Gemini Web Lyria 3 Pro Handoff (Zero CLI -> ChatCut Fallback)

Follow `references/luxury-aesthetic-guide.md` Sec 3:

1. **User BGM**: Use workspace copy in `04_audio_bgm/`.
2. **Gemini Web Lyria 3 Pro Handoff (Default, 0 API Cost)**: NEVER invoke/check `gemini-api` CLI. Output one copy-paste-ready **Lyria 3 Pro English prompt** tailored to chosen Music Style & runtime (`VO + HF-END + 2s`). User drops `.mp3`/`.wav` in chat -> **COPY** into `04_audio_bgm/ai-bgm.<ext>` and verify non-zero size.
3. **Exhausted Quota Fallback**: Switch immediately to **ChatCut Desktop built-in BGM** matching chosen Music Style (free library first; disclose cloud credits) or user source.

**动效检查**。除非用户要求，不启动 HyperFrames Studio。一律将关键帧渲染到 `05_work/_inspect/` 并检查 Alpha。默认只用透明 V3。整屏卡例外须单列 V2、明确批准，不能与实拍重叠，单段 ≤2 秒。转场保持全幅底图，禁止收窄成条或露底。用本期完整合成预览验收每一帧及每个实拍镜头。

### Step 4: Render Standalone Decoupled HyperFrames Motion Graphics (Transparent Alpha ONLY + Unique `HF-END`)

Follow `references/luxury-aesthetic-guide.md` Sec 1 & 2B:

1. **Strict Alpha Separation (ZERO Baked Footage)**: Author ALL overlays at exact project canvas (`1080x1920` or `1920x1080`) with `background: transparent` and **ZERO `<video>` / V1 footage embedded** (incl. animated `1px` hairline split-screen dividers/borders). Render ProRes 4444 `.mov` (`yuva444p10le`) to `05_work/hyperframes-assets/` and run **`ffprobe` Alpha Audit** BEFORE importing into ChatCut.
2. **Unique `HF-END`**: Build `hf-end.*` from scratch per THIS video's confirmed design (alpha V3 or standalone opaque V2). Never reuse prior code.
3. **100% Verbatim Copy & Visual QA**: Copy strings character-for-character (0 diff). Composite temporary preview frames ONLY inside `05_work/_inspect/` to verify legibility, `0 □` glyphs, and zero clipping.

### Step 5: Assemble the Newly Bound ChatCut Desktop Project (JianYing-Safe Transitions + Uniform Scale + Soft Trim + Verbatim Subtitles)

1. NEVER **list**, open, clone, or reference other ChatCut drafts. Use only the **brand-new empty local ChatCut project** created in Step 1B. Recheck project and timeline IDs, canvas (`1080x1920` or `1920x1080`) and fps.
2. Import ONLY workspace paths inside `<project-folder>/`. Assemble strictly separated tracks (NEVER flatten V3 into V1, NEVER group overlays into compound clips with V1):
   - **A1 (Voiceover)**
   - **V1 (Footage + Multi-Panel `V1a/V1b/V1c`)**: Place **full-length native-aspect clips**, soft-trim on timeline (1-2 sentence slow-motion long takes), lock **uniform scaling (`scaleX == scaleY`)**. For 2/3-panel collages, stack clips with mask/crop + silky staggered ease-out entrance, 2%-4% slow drift, and smooth exit keyframes. **JianYing-Safe Transitions**: NEVER add incompatible ChatCut-exclusive transitions! Use **clean hard cuts** (for 1-click JianYing `应用到全部`) OR **cross-track `0.4s-0.5s` overlap + opacity fade-in (`0%->100%`)** for lossless dissolves.
   - **V2 (Standalone Full-Frame Cards)**: Only individually approved cards ≤2s, disjoint from V1.
   - **V3 (Standalone Transparent Alpha Overlays)**: Independent HyperFrames `.mov` overlays aligned above V1 - editing/replacing ANY V1 clip NEVER breaks V3 overlays.
   - **A2 (BGM + Optional Ambient)**: BGM from `04_audio_bgm/` or ChatCut fallback ducked under VO with intro/pause/`HF-END` swells & fade-out.
3. **100% Verbatim Captions**: Sync to A1, then **overwrite EVERY caption segment character-for-character against `01_script/`** (0 ASR typos). Style per chosen Motion Style, clear of safe zones, V3, and `HF-END`.

### Step 6: Delivery QA, JianYing Pro Export Note & Douyin Blue-V Publishing Pack

1. 用 `chatcut_desktop` 针对本次新建工程回读时间轴，核对工程和时间线标识、轨道、片段、导入素材及起止帧后才能报告已排轨。本机 Desktop 回读格式与需留存的证据见 `references/automation.md`。人工复核必须附具体对象、结论和可定位的实际证据。错误、超时或无法回读时停下说明，不得把计划、脚本或导入素材当作排轨成功。通过后核对下列验收项。
   - [ ] Brand-new ChatCut project (0 listing/reuse of other drafts) with JianYing-safe transitions.
   - [ ] **ZERO Stretching & Multi-Panel Passed**: Native `DAR`, `SAR=1:1`, `scaleX == scaleY`, 0 stretched frames.
   - [ ] **Full-Length Handles & Decoupled Alpha Passed**: ZERO `ffmpeg` physical trimming; ZERO baked overlays (all V3 verified alpha `.mov`).
   - [ ] **Styles, Verbatim Copy, Color/灰片, Long-Take Slow-Mo, BGM & Anti-Offline Passed**: 0 typos/ASR errors; all paths inside `<project-folder>/`.
2. **JianYing Pro Handoff Tip**: Remind user to export via **Export -> Project -> JianYing Pro** (review any unsupported notice, restart JianYing Pro, use `应用到全部` if clean cuts were chosen, NEVER move/rename `<project-folder>/` files).
3. **Douyin Blue-V Publishing Pack** (`references/publish-and-cover-guide.md` Sec 1): Immediately output **3 video titles** (Brand Atmosphere / Hero Conversion / Search SEO), **5-8 tiered `#hashtags`**, and **1 pinned comment CTA** - **STRICTLY grounded in THIS video's actual script & shown footage ONLY (NEVER pull unshown hotel amenities / zero clickbait)** and audited for **0 Advertising Law banned words**. Save to `<project-folder>/05_work/publish-copy.md` + copy-paste block in chat.

## Phase 6: Dual-Orientation Covers, Revisions & Scoped Memory

### Phase 6A: Portrait (9:16) & Landscape (16:9) Covers (排轨后必须进行独立的内置访谈)

Phase 5 交付后，完整读完本阶段文件并汇报，再按 `references/publish-and-cover-guide.md` 第 2 节逐题访谈。参考图、底图、文案、品牌元素分开问，每次停下等回答。需选帧时先展示候选图并等用户选定，确认后才渲染两张封面。
1. **Reference Image**: Ask if user wants to drop a cover reference image in chat (analyze layout, typography, scrim, badges & spacing to replicate taste without copying text; else match THIS video's Motion Style).
2. **Base Image Source**: (a) AI extracts 2-3 sharpest, best-composed frames from THIS video's graded footage for user to pick (Recommended, 100% real & tone-matched), OR (b) user drops real hotel photos (copied to `05_work/covers/_src/`).
3. **Cover Copy**: Propose 2-3 Blue-V-compliant main title (6-10 chars) + subtitle/tag pairs **strictly matching THIS video's actual content & base image** (0 unshown clickbait, 0 banned words, 100% verbatim lock after confirmation).
4. **Brand Elements**: Confirm hotel logo, official name, or location tag.
5. **Render & Visually QA Both Covers (ZERO Stretching, ZERO AI Hallucination)**: Render via local HTML/CSS + headless browser / HyperFrames onto real base images (`scaleX == scaleY`, 0 typos, 0 `□` glyphs). **Portrait (`05_work/covers/cover-portrait-9x16.png`, `1080x1920`)** locks ALL core text/logo inside centered **`3:4` safe zone (`y: 240px-1680px`)** for Douyin Blue-V grids. **Landscape (`05_work/covers/cover-landscape-16x9.png`, `1920x1080`)** is independently composed (NEVER stretched from portrait). Visually QA both PNGs before presenting.

### Phase 6B: Revisions & Scoped Memory

1. **Apply Revisions**: Repeat the Phase 4 visual audit and uncertainty gate for new clips (incl. true orientation), resubmit any changed storyboard for explicit approval, COPY to `03_footage/`, process **full-length at native aspect ratio**, refine V3 motion / multi-panel / covers / publish copy / ChatCut project (re-running verbatim diff on text edits).
2. **直接编辑记忆文件**。只记录可复用的修改意见，合并冲突条目，保留无关内容。禁止固化视频风格、动效字幕、`HF-END` 和音乐风格。没有新增偏好就说明无变更。
   - 单店事项只写 Phase 2 核实的 `.agents/rules/video-revision-memory.md`，包括调色偏好、品牌和封面规范、话术禁忌。
   - 仅在用户要求跨酒店复用时，将通用剪辑、防抖、灰片调色、分屏防拉伸、剪映交接、蓝V发布与封面规范写入 `~/.codex/AGENTS.md` 的酒店视频通用段。不得含酒店名称、房型、特定甲方信息或固定风格模板。
3. 编辑前保留原文，编辑后逐文件向用户展示路径和本次实际的 unified diff（含新增文件，无 Git 时按前后文本生成）。按逐题规则请用户确认并停下。用户要求调整时修订后重发 diff，拒绝时只撤回本次改动。权限不足就报告未写入，不能声称记忆已保存。
