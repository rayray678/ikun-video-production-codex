---
name: video-production
description: Global interactive hotel video orchestrator for Antigravity, Codex, and WorkBuddy powered by ChatCut Desktop MCP, HyperFrames, and FFmpeg (with lossless JianYing Pro draft handoff). Scaffolds folders and single-hotel memory, discovers hotel docs, runs a script-first /grill-me interview (uses script directly when provided; asks selling points only for no-script videos; ALWAYS asks fresh for video/motion/HF-END/music styles, color look, slow-motion long takes, and Gemini Web AI music quota), checks rotated orientation and NEVER stretches aspect ratios (designs animated 2/3-panel collages), NEVER physically trims footage (100% full clip preserved), keeps HyperFrames overlays decoupled on alpha V3 tracks, restores Log/flat ("灰片") clips, enforces 100% verbatim zero-typo copy, builds a brand-new ChatCut project ready for JianYing Pro export, outputs a content-matched Douyin Blue-V copy pack, runs a /grill-me cover workflow (with reference image) for 9:16 + 16:9 covers, and guides /learn.
---

# Video Production Orchestrator (ChatCut Desktop + JianYing Pro Handoff Edition)

Hotel video workflow for **ChatCut Desktop MCP** (with lossless **JianYing Pro** handoff): folder setup, hotel doc discovery, script-first `/grill-me` (4 fresh styles), visual & orientation screening, `/plan`, anti-offline copy, full-length native-aspect processing (animated multi-panel collages), Lyria 3 Pro BGM handoff, decoupled alpha HyperFrames, brand-new **ChatCut** assembly (JianYing-safe transitions), **content-matched Douyin Blue-V copy pack**, **9:16 + 16:9 covers**, and `/learn`.

## Core Rules

- **Interactive First (Force Question Card)**: Ask **one question at a time**, putting `(Recommended)` first. Whenever `ask_question` is available (Antigravity), MUST call `ask_question` with 2-4 choices (even for folder naming/open questions; user can use Other) instead of plain chat text.
- **Script-First Branching (有文案直接看文案，无文案才问卖点)**: In Phase 3, ALWAYS ask for the script FIRST. If provided, derive focus directly from it (cross-checking hotel docs without silent edits) and **SKIP asking selling points**. Ask for 1-3 hero selling points ONLY for no-script visual videos.
- **Ask Every Style Directly (四大风格每条直问，绝不写死)**: NEVER hardcode a fixed aesthetic. In Phase 3, **ALWAYS ask directly for EVERY video** (NEVER skip even if memory exists, unless already stated in this chat): (1) **Video Style**, (2) **Motion & Caption Style**, (3) **Unique Bespoke Ending (`HF-END`, different every video)**, (4) **Music Style & Soundscape**. Use `references/luxury-aesthetic-guide.md` as a multi-style playbook (apply Ultra-Luxury bar ONLY when chosen).
- **ZERO Stretching + Animated Cross-Orientation Multi-Panel (严禁拉伸 + 跨方向分屏动效)**:
  - **BAN**: NEVER stretch 16:9<->9:16, NEVER use `scaleX != scaleY` / "Stretch to Fill" / bare `ffmpeg -vf scale=1080:1920` or `scale=1920:1080`. Detect real orientation via `ffprobe` (`width`/`height`/`SAR`/`DAR` + `rotation` side_data) and preserve native aspect (`setsar=1`) in `ffmpeg`.
  - **Cross-Orientation** (`references/luxury-aesthetic-guide.md` Sec 2B): (1) **Animated 2/3-Panel Collage (Recommended)** - 3 portrait clips side-by-side in 16:9, OR 3 landscape clips stacked vertically in 9:16 (or 2-panel split), with staggered ease-out slide/fade, gentle Ken Burns drift, and decoupled alpha V3 `1px` hairline dividers; stack clips independently on ChatCut (`V1a/V1b/V1c`) with `scaleX == scaleY`; (2) **Uniform Scale-to-Fill Crop**; (3) **Blurred-BG Fit** or **Missing-Shot Gate**.
- **ZERO Physical Clip Trimming (无论多长一律全片不裁)**: NEVER use `-ss`, `-t`, `-to`, `trim`, or `atrim` in `05_work/processed-footage/`, regardless of clip length or shaky head/tail! Export **100% full original duration**. ALL cutting & steady-window selection MUST happen **non-destructively on ChatCut V1** so handles drag out freely in BOTH ChatCut and exported JianYing Pro drafts.
- **Strict Track Decoupling (动效与底片绝对分离)**: NEVER embed V1 footage in HyperFrames (`<video>` baked in) and NEVER burn overlays onto V1 via `ffmpeg overlay`/`drawtext`! Export every overlay (openers, titles, badges, multi-panel hairline dividers, transparent `HF-END`) as **standalone transparent-alpha ProRes 4444 `.mov` (`yuva444p10le`)** on **Track V3** (exports free to JianYing Pro with 0 AI-motion paywall!). Pure opaque full-frame cards go on **Track V2**. Editing/replacing ANY V1 clip MUST leave V3/V2 intact.
- **JianYing Pro Lossless Handoff (防导出剪映丢转场)**: **BAN incompatible ChatCut-exclusive transitions**! For dissolves, use **Cross-Track `0.4s-0.8s` Overlap + Opacity Fade-In (`0%->100%`)** (100% lossless in JianYing), OR **Clean Hard Cuts** on V1 for 1-click JianYing `应用到全部`.
- **Strict Verbatim Text Lock (一字不差、零错别字)**: EVERY ChatCut subtitle, HyperFrames string, AND Cover text MUST match `01_script/` (or user-confirmed copy) **100% character-for-character**. **NEVER trust raw ASR** - overwrite every caption directly from `01_script/` verbatim (line breaks only). Flag script vs. hotel-doc conflicts in `/plan`; NEVER silently edit wording. Character-diff all strings before delivery until **0 typos / 0 deviations** remain.
- **Fresh Design Mandate & Scoped Memory**: NEVER **list**, open, clone, or reference other ChatCut drafts or prior HyperFrames code. Always create a **brand-new empty local ChatCut project**. Honor factual rules in `.agents/rules/video-revision-memory.md` (and `~/.gemini/config/rules/hotel-video-common.md`), NEVER inheriting old drafts or fixed style defaults.
- **Hotel Knowledge & Visual-First Screening**: Discover `*视频类型分类*`, `*酒店详情介绍以及卖点*`, and all other workspace hotel docs alongside `01_script/`. Visually inspect frames across the FULL clip (`chatcut-visual-analysis` / multimodal video / `ffmpeg` frames) + `ffprobe` metadata before mapping shots.
- **Slow-Motion Long Takes + 3-Tier Shake Salvage**: Prefer **1 steady slow-motion shot per 1-2 matching sentences (6s-12s+)** without choppy cuts, keeping smooth slow camera movement across V1 (unless user approves an exception like talking-head). (1) `Partial Stable`: keep 100% full clip, soft-trim on ChatCut V1; (2) fixable shake: full-clip stabilize (ChatCut native or `ffmpeg` `vidstab`) + QA; (3) reject ONLY unsalvageable or still-shaky/warped clips.
- **Strict Script-to-Visual Match & Missing-Shot Gate**: Every beat must match narration visually (span 2 sentences ONLY when BOTH fit). If any line lacks usable clips, **pause and ask the user** to drop missing clips into chat.
- **Unified Color Grading & Zero "灰片"**: Ask color look in `/grill-me`. Detect ALL Log/flat/HLG ("灰片") clips; restore Rec.709 first (full clip, native aspect), then unify exposure/WB/tone across V1 (tightly matching paired multi-panel clips) with contact-sheet QA.
- **Anti-Offline Workspace Copy**: Inspect chat-dropped clips read-only during planning, then **COPY (never move) ONLY USED assets** into `<project-folder>/03_footage/` (`02_voiceover/`, `04_audio_bgm/`, `01_script/`). Import workspace paths inside `<project-folder>/` ONLY so ChatCut and exported JianYing drafts never go offline.
- **BGM via Gemini Web Lyria 3 Pro Handoff (Zero `gemini-api` CLI)**: **NEVER check/ask about `gemini-api` CLI**. Ask Gemini Pro web quota & estimated usage -> after `/plan` approval, output a **ready-to-paste Lyria 3 Pro prompt** -> user drops `.mp3`/`.wav` in chat -> COPY into `04_audio_bgm/` -> import to ChatCut A2. Fallback: **ChatCut Desktop built-in BGM** matching chosen Music Style or user BGM.
- **No Premature Execution & Zero Surprise Credits**: Never copy bulk media, process video, render HyperFrames, or touch ChatCut before `/plan` approval. Use **ChatCut Desktop MCP (`chatcut_desktop`)** + HyperFrames only (no Remotion; 0 ChatCut cloud credits by default). Never modify/move originals outside `<project-folder>/`.

## Phase 1: Project Folder Naming & Workspace Memory Auto-Init

1. Ask project folder name (via `ask_question` when available, offering 2-3 `YYYYMMDD-topic-name` options + Other).
2. Sanitize illegal path characters and create:

```text
<project-folder>/
├── 01_script/
├── 02_voiceover/
├── 03_footage/
├── 04_audio_bgm/
└── 05_work/
    ├── hyperframes-assets/
    ├── processed-footage/
    └── covers/
```

3. **Auto-Init Memory**: Create `.agents/rules/video-revision-memory.md` from `references/workspace-memory-template.md` if absent. Verify dirs and report paths.

## Phase 2: Workspace Memory & Full Hotel Knowledge Discovery

1. Read `.agents/rules/video-revision-memory.md` and note active global craft rules.
2. Scan workspace recursively, **EXCLUDING**: `.agents/`, `.agent/`, `.git/`, `node_modules/`, lock files (`~$*`), folders containing `05_work/`, and standalone video drafts. Bucket into `*视频类型分类*`, `*酒店详情介绍以及卖点*`, and all other hotel docs (brand manuals, room tables, menus, guides, FAQs, logos).
3. Resolution: 1 match -> auto-read; multiple -> newest first `(Recommended)`, ask user; 0 matches -> ask path or fallback types (also check files containing both `酒店` and `卖点`). Read text directly; parse `.docx`/`.xlsx`/`.pdf` via tools/Python.
4. List loaded docs + memory status, present exact video types from `*视频类型分类*` as numbered options (plus `Custom`), and ask which type to produce.

## Phase 3: Script-First `/grill-me` Interview (Ask Every Style Fresh)

Read `references/interview-checklist.md` and `references/luxury-aesthetic-guide.md`.

1. **Inherit Facts First**: Summarize standing rules from `*视频类型分类*`, verified hotel facts, and `.agents/rules/video-revision-memory.md`.
2. **Ask One Question at a Time** (`ask_question` when available). **Script FIRST, then 4 `[ALWAYS ASK]` items**:
   - **Q1. Script Intake First (文案优先)**: Ask if user has a script (paste or drop file) OR if this is a no-script visual video.
     - *If script provided*: Lock focus directly from the script, cross-check hotel facts (flag discrepancies in `/plan`), and **SKIP selling-point selection**.
     - *If NO script*: **Q1b** - Present verified highlights from `*酒店详情介绍以及卖点*` and ask which 1-3 hero selling points to prioritize.
   - **`[ALWAYS ASK]` Video Style & Pacing**: Vibe, long-take pacing (1-2 sentences/shot), and JianYing-safe transition style (clean hard cuts for 1-click JianYing `应用到全部`, OR lossless cross-track opacity dissolves; 3-4 options + Custom).
   - **`[ALWAYS ASK]` Motion & Caption Style**: HyperFrames motion style, energy, density, and subtitle look (3-4 options + Custom; 100% verbatim; decoupled alpha V3).
   - **`[ALWAYS ASK]` Unique Bespoke Ending (`HF-END`)**: THIS video's unique closing motion (3 fresh rotated concepts + Custom; verbatim copy, logo, V3 alpha vs. V2 card, duration). NEVER repeat past endings.
   - **`[ALWAYS ASK]` Music Style, Ambient & Gemini Web BGM Handoff**: Genre/mood/tempo (3-4 options + Custom), ambient policy, and BGM source (**Default: Gemini Web Lyria 3 Pro prompt handoff; NEVER ask about `gemini-api` CLI** vs. user BGM vs. ChatCut built-in BGM). Ask Gemini Pro quota, estimated usage, and ChatCut fallback.
   - **Color Grading & Log ("灰片") Check**: 4 unified looks (+ Custom / `.cube` LUT) and Log/HLG/flat check.
   - **Slow-Motion, Long-Take & Shake Handling**: Confirm smooth slow-mo + long-take pacing + 3-tier shake salvage (100% full-length clips preserved).
   - **Specs, Cross-Orientation Multi-Panel & Intake**: Aspect ratio (`9:16` vs `16:9`), platform (default Douyin Blue-V), fps, cross-orientation (**Animated 2/3-Panel Collage (Recommended)** vs. Uniform Crop vs. Blurred-BG Fit vs. Same-Orientation Only), VO type, silence trimming, and missing-shot pause policy.
3. Save confirmed brief to `<project-folder>/05_work/project-brief.md`.

## Phase 4: Visual Audit, Missing-Shot Gate & Fresh `/plan` Storyboard

Read `references/footage-and-color-guide.md`, `references/luxury-aesthetic-guide.md`, and `references/storyboard-template.md`.

1. **Media Intake**: Prompt user to drop VO, candidate clips, optional BGM/logo (and script if not yet supplied) in chat or project folders. Wait for confirmation.
2. **Deep Visual & Technical Inspection (Read-Only)**:
   - Record path, resolution, **true rotated orientation (`9:16` vs `16:9`, checking `rotation` side_data + `SAR`/`DAR`)**, fps, duration, color metadata (`ffprobe`).
   - **Inspect frames across the FULL clip** (`chatcut-visual-analysis` / multimodal video / `ffmpeg` frames). Log visual content, composition (`A/B/C`, horizon tilt), orientation & 2/3-panel potential, stability (`Smooth Slow`, `Smooth Fast`, `Partial Stable` with ChatCut soft-trim window, `Shaky - Try Stabilize`, `Unsalvageable Shake`), slow-mo usable duration (**6s-12s+ long takes**), and color/`灰片` status.
   - Cross-check script vs. hotel docs: flag typos/mismatches for user decision; NEVER silently edit wording. Verify `chatcut_desktop` MCP, `/hyperframes`, and `ffmpeg`/`ffprobe` (do NOT check `gemini-api` CLI).
3. **Script-to-Visual Mapping & Missing-Shot Gate**: Align VO to `01_script/` verbatim (or visual beats for no-script). Prefer same-orientation clips; group 2-3 cohesive cross-orientation clips into animated multi-panel layouts with decoupled V3 hairline dividers, OR Uniform Crop / Blurred-BG Fit; NEVER stretch. Map 1 shot/collage per 1-2 matching sentences; reserve tail room for `HF-END`. If ANY beat lacks usable clips: **STOP**, output a **Missing Shots Request Table**, and ask user to drop replacement clips.
4. **Build Fresh `/plan` Storyboard**: Save `<project-folder>/05_work/storyboard-plan.md` covering Style Anchor, `HF-END`, Verbatim Copy, Zero-Stretch & Multi-Panel Plan, Full-Length & Alpha Plan, JianYing-Safe Transition Plan, Missing-Shot Summary, BGM Plan, Media Copy Manifest, and Storyboard. Present via `/plan` and **HARD STOP** before execution.

## Phase 5: Fresh Execution in ChatCut Desktop & Douyin Blue-V Copy Pack

### Step 1: Selective Copy & Path Lock (Anti-Offline)

1. For every `USED` item outside `<project-folder>/`, **COPY (never move)** into `03_footage/`, `02_voiceover/`, `04_audio_bgm/`, or `01_script/` (save inline script UTF-8 as `01_script/script.md`). Copy approved logo if used.
2. Skip identical byte-size collisions; append `_02` if different size; verify sizes match. Skip unused clips. Lock all downstream paths inside `<project-folder>/`.

### Step 2: Full-Length, Native-Aspect Non-Destructive Processing (ZERO Trimming, ZERO Stretching!)

Follow `references/footage-and-color-guide.md`:

1. **NEVER Hard-Trim (`-ss`/`-t`/`-to`/`trim` BANNED) & NEVER Stretch**: Export **100% full original duration** at native display aspect ratio (`setsar=1`, rotation normalized) into `05_work/processed-footage/`. NEVER bake overlays or subtitles into footage.
2. **Stabilize & QA (`Shaky - Try Stabilize`)**: Prefer ChatCut native stabilization; else full-clip two-pass `ffmpeg` `vidstab` into `05_work/processed-footage/`. **QA Gate**: KEEP if steady/sharp; **REJECT** if still shaky/warped (swap backup or Missing-Shot Gate).
3. **Full-Clip Slow-Mo & Two-Stage Grading**: Apply slow-mo (or ChatCut native speed) + two-stage grading across the **entire clip**: (1) restore ALL **灰片 (Log/HLG/Flat)** clips to Rec.709; (2) unify exposure/WB/tone across V1 (tightly matching paired multi-panel clips). Verify via `ffprobe`: `duration == original / speed_factor`, `SAR=1:1`, unchanged native `DAR`.
4. **Visual Grading & Proportion QA**: Inspect Before/After for restored 灰片 + contact sheet: ZERO grey clips, unified tone, ZERO stretched geometry.

### Step 3: Acquire BGM via Gemini Web Lyria 3 Pro Handoff (Zero CLI -> ChatCut Fallback)

Follow `references/luxury-aesthetic-guide.md` Sec 3:

1. **User BGM**: Use workspace copy in `04_audio_bgm/`.
2. **Gemini Web Lyria 3 Pro Handoff (Default, 0 API Cost)**: NEVER invoke/check `gemini-api` CLI. Output one copy-paste-ready **Lyria 3 Pro English prompt** tailored to chosen Music Style & runtime (`VO + HF-END + 2s`). User drops `.mp3`/`.wav` in chat -> **COPY** into `04_audio_bgm/ai-bgm.<ext>` and verify non-zero size.
3. **Exhausted Quota Fallback**: Switch immediately to **ChatCut Desktop built-in BGM** matching chosen Music Style (free library first; disclose cloud credits) or user source.

### Step 4: Render Standalone Decoupled HyperFrames Motion Graphics (Transparent Alpha ONLY + Unique `HF-END`)

Follow `references/luxury-aesthetic-guide.md` Sec 1 & 2B:

1. **Strict Alpha Separation (ZERO Baked Footage)**: Author ALL overlays at exact project canvas (`1080x1920` or `1920x1080`) with `background: transparent` and **ZERO `<video>` / V1 footage embedded** (incl. animated `1px` hairline split-screen dividers/borders). Render ProRes 4444 `.mov` (`yuva444p10le`) to `05_work/hyperframes-assets/` and run **`ffprobe` Alpha Audit** BEFORE importing into ChatCut.
2. **Unique `HF-END`**: Build `hf-end.*` from scratch per THIS video's confirmed design (alpha V3 or standalone opaque V2). Never reuse prior code.
3. **100% Verbatim Copy & Visual QA**: Copy strings character-for-character (0 diff). Composite temporary preview frames ONLY inside `05_work/_inspect/` to verify legibility, `0 □` glyphs, and zero clipping.

### Step 5: Brand-New Project in ChatCut Desktop (JianYing-Safe Transitions + Uniform Scale + Soft Trim + Verbatim Subtitles)

1. NEVER **list**, open, clone, or reference other ChatCut drafts. Create a **brand-new empty local ChatCut project** named `<project-folder>` with confirmed canvas (`1080x1920` or `1920x1080`) and fps.
2. Import ONLY workspace paths inside `<project-folder>/`. Assemble strictly separated tracks (NEVER flatten V3 into V1, NEVER group overlays into compound clips with V1):
   - **A1 (Voiceover)**
   - **V1 (Footage + Multi-Panel `V1a/V1b/V1c`)**: Place **full-length native-aspect clips**, soft-trim on timeline (1-2 sentence slow-motion long takes), lock **uniform scaling (`scaleX == scaleY`)**. For 2/3-panel collages, stack clips with mask/crop + silky staggered ease-out entrance, 2%-4% slow drift, and smooth exit keyframes. **JianYing-Safe Transitions**: NEVER add incompatible ChatCut-exclusive transitions! Use **clean hard cuts** (for 1-click JianYing `应用到全部`) OR **cross-track `0.4s-0.8s` overlap + opacity fade-in (`0%->100%`)** for lossless dissolves.
   - **V2 (Standalone Full-Frame Cards)**: Pure full-frame cards (e.g., opaque `HF-END`), separate from V1.
   - **V3 (Standalone Transparent Alpha Overlays)**: Independent HyperFrames `.mov` overlays aligned above V1 - editing/replacing ANY V1 clip NEVER breaks V3 overlays.
   - **A2 (BGM + Optional Ambient)**: BGM from `04_audio_bgm/` or ChatCut fallback ducked under VO with intro/pause/`HF-END` swells & fade-out.
3. **100% Verbatim Captions**: Sync to A1, then **overwrite EVERY caption segment character-for-character against `01_script/`** (0 ASR typos). Style per chosen Motion Style, clear of safe zones, V3, and `HF-END`.

### Step 6: Delivery QA, JianYing Pro Export Note & Douyin Blue-V Publishing Pack

1. Verify QA Checklist:
   - [ ] Brand-new ChatCut project (0 listing/reuse of other drafts) with JianYing-safe transitions.
   - [ ] **ZERO Stretching & Multi-Panel Passed**: Native `DAR`, `SAR=1:1`, `scaleX == scaleY`, 0 stretched frames.
   - [ ] **Full-Length Handles & Decoupled Alpha Passed**: ZERO `ffmpeg` physical trimming; ZERO baked overlays (all V3 verified alpha `.mov`).
   - [ ] **Styles, Verbatim Copy, Color/灰片, Long-Take Slow-Mo, BGM & Anti-Offline Passed**: 0 typos/ASR errors; all paths inside `<project-folder>/`.
2. **JianYing Pro Handoff Tip**: Remind user to export via **Export -> Project -> JianYing Pro** (review any unsupported notice, restart JianYing Pro, use `应用到全部` if clean cuts were chosen, NEVER move/rename `<project-folder>/` files).
3. **Douyin Blue-V Publishing Pack** (`references/publish-and-cover-guide.md` Sec 1): Immediately output **3 video titles** (Brand Atmosphere / Hero Conversion / Search SEO), **5-8 tiered `#hashtags`**, and **1 pinned comment CTA** - **STRICTLY grounded in THIS video's actual script & shown footage ONLY (NEVER pull unshown hotel amenities / zero clickbait)** and audited for **0 Advertising Law banned words**. Save to `<project-folder>/05_work/publish-copy.md` + copy-paste block in chat.

## Phase 6: Dual-Orientation Covers (`/grill-me` with Reference Image) -> Revisions -> Scoped `/learn`

### Phase 6A: Portrait (9:16) & Landscape (16:9) Covers (MANDATORY `/grill-me` After Video Assembly)

Read `references/publish-and-cover-guide.md` Section 2. Right after Phase 5 delivery, **ALWAYS run a dedicated `/grill-me` one-question-at-a-time** (`ask_question` when available) to create BOTH covers:
1. **Reference Image**: Ask if user wants to drop a cover reference image in chat (analyze layout, typography, scrim, badges & spacing to replicate taste without copying text; else match THIS video's Motion Style).
2. **Base Image Source**: (a) AI extracts 2-3 sharpest, best-composed frames from THIS video's graded footage for user to pick (Recommended, 100% real & tone-matched), OR (b) user drops real hotel photos (copied to `05_work/covers/_src/`).
3. **Cover Copy**: Propose 2-3 Blue-V-compliant main title (6-10 chars) + subtitle/tag pairs **strictly matching THIS video's actual content & base image** (0 unshown clickbait, 0 banned words, 100% verbatim lock after confirmation).
4. **Brand Elements**: Confirm hotel logo, official name, or location tag.
5. **Render & Visually QA Both Covers (ZERO Stretching, ZERO AI Hallucination)**: Render via local HTML/CSS + headless browser / HyperFrames onto real base images (`scaleX == scaleY`, 0 typos, 0 `□` glyphs). **Portrait (`05_work/covers/cover-portrait-9x16.png`, `1080x1920`)** locks ALL core text/logo inside centered **`3:4` safe zone (`y: 240px-1680px`)** for Douyin Blue-V grids. **Landscape (`05_work/covers/cover-landscape-16x9.png`, `1920x1080`)** is independently composed (NEVER stretched from portrait). Visually QA both PNGs before presenting.

### Phase 6B: Revisions & Scoped `/learn` Memory Loop

1. **Apply Revisions**: Inspect newly dropped clips (incl. true orientation), COPY to `03_footage/`, process **full-length at native aspect ratio**, refine V3 motion / multi-panel / covers / publish copy / ChatCut project (re-running verbatim diff on text edits).
2. **Provide Ready-to-Run `/learn` Commands** (do NOT silently edit rule files; NEVER lock fixed Video/Motion/`HF-END`/Music styles):
   - **This hotel only (`.agents/rules/video-revision-memory.md`)**:
     `/learn 将本次针对当前酒店的专属修改偏好（如调色偏好、话术禁忌、封面品牌规范等，但不要固化本条视频风格、动效风格、片尾样式或音乐风格），仅保存到当前工作区的 .agents/rules/video-revision-memory.md（严禁写入全局 ~/.gemini/，避免影响其他酒店；若有冲突则覆盖旧条目）`
   - **All hotels (Optional -> `~/.gemini/config/rules/hotel-video-common.md`)**:
     `/learn 将本次跨酒店通用的剪辑、防抖、灰片调色、防拉伸分屏动效、剪映无损交接、蓝V发布与封面规范，保存到全局规则 ~/.gemini/config/rules/hotel-video-common.md（确保不包含任何单店名称、房型、特定甲方偏好或固定风格模板；若有冲突则覆盖旧条目）`

## Tool Setup Fallback

- **HyperFrames**: `npx hyperframes skills update` (or `npx skills add heygen-com/hyperframes`), start a new chat.
- **ChatCut Desktop MCP**: Send `Read ChatCut.io/antigravity to install ChatCut`, sign in inside ChatCut Desktop, start a new chat.
