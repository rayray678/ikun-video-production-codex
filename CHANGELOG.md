# Changelog

本文件记录 `ikun-video-production` 及其上游版本的变更。

## v2.3.2 · 开发分支，待原片验证

- 审片加入逐镜画质、可选本地美感评分、原尺寸关键帧和离线选片。分镜提交校验网页回贴和镜头区间。
- 默认只提亮，增加调色对照、成片亮度、逐帧黑边、动效透明度与实际跨轨重叠检查。
- HyperFrames 有序查找、重复提示。保留原有文案、访谈、全长底片、审批、工程和双封面要求。

## [2.3.1] - 2026-12-31

- Phase 0 在当前会话检查 12 个 ChatCut 工具。重新预检时旧结果立即失效，接续项目须使用本会话最新的通过记录。
- 四项风格仍须分别直接确认。仅拒绝纯推脱答复，当前问题是否已回答由 Codex 判断。
- 分镜提交前检查镜号、素材编号、时间区间、模板占位及文案逐字差异。保留原分镜审批硬停和版本核验。
- 首次执行先创建并绑定空白工程与时间线，再做工程操作。导入默认使用 `skipTranscription: true`，需要云端转写时逐文件先问用户。
- 核对原始回读、导入回执、稳定轨道和片段 ID、素材及起止帧。人工复核改为附有文件或回读字段证据的结构化记录。
- 根据真机回读适配 MCP 响应、短 ID、时间线文本、片段详情和字幕卡。

### 已验证

在 Windows 上使用 ChatCut Desktop 0.12.31 和 MCP 0.2.0，以本地合成素材完成真实排轨、字幕写入和回读验收。两轮故障测试均拦截了动效层级颠倒和底片缩短，恢复后重新验收通过。

### 未验证

剪映实际导出、ChatCut 内置曲库、多页时间线回读和其他 ChatCut 版本。

## [2.3.0] - 2026-12-31

- 将四大风格统一为每条视频分别提问、逐项确认，去掉预先说明风格即可跳过的例外。
- 增加工具预检、单店项目建档、顺序访谈、六帧抽取和审片清单。分镜批准与文案、简报及审片记录绑定，选用视频与文案复制后校验内容。
- 增加底片时长、显示比例、透明 Alpha、逐字比对和分阶段交付验收，记录待目视复核项。增加合成视频离线回归测试。
- 补充原作者致谢、独立二次开发声明及一句话安装方法。

## [2.2.0] - 2026-12-31

- Codex 二次开发版统一使用 `ikun-video-production` 名称，在客户端显示为「ikun 酒店短视频制作」，与原作者的技能区分。
- 统一从 `ikun-video-production/` 加载技能，删除根目录重复入口、旧参考文件及误命名的 `download` 文件。
- 增加 Codex 界面元数据、ChatCut Desktop MCP 依赖声明和工具预检。缺项停工，预检不接触草稿。
- 增加分阶段必读清单、内置逐题访谈、六帧拼图审片与逐条记录。用户明确批准本版分镜后才执行。
- 用项目 `AGENTS.md` 引导读取单店记忆，跨店通用规则独立存放，记忆修改后发送 diff 等待确认。

## [2.1.1] - 2026-12-28

### Added
- **Strict Video-Content Grounding Law (标题与封面 100% 符合当前视频内容，严禁货不对板)**:
  - Mandates that all 3 Douyin Blue-V video titles, `#hashtags`, pinned comment, and 9:16/16:9 cover titles MUST strictly reflect ONLY the narration and scenes actually shown in THIS video.
  - Explicitly bans pulling unshown facilities or perks from `*酒店详情介绍以及卖点*` into titles/covers just for clickbait, with a pre-output content-match self-check.

## [2.1.0] - 2026-12-28

### Changed
- **Restored ChatCut Desktop MCP (`chatcut_desktop`) as Primary Assembly Engine**: Eliminates JianYing UI window contention so users can edit other JianYing Pro drafts freely while agents assemble new projects in ChatCut Desktop.
- **Restored `NEVER list` Draft Isolation**: Explicitly bans listing, opening, cloning, or referencing other ChatCut drafts.

### Added
- **JianYing Pro Lossless Transition Handoff**: Strictly bans ChatCut-exclusive / incompatible built-in transitions; uses cross-track `0.4s-0.8s` overlap + opacity fade-in (`0%->100%`) OR clean hard cuts for 1-click JianYing `应用到全部`.
- **Retained All v2.0.0 Features**: Script-First Interview Branching, Douyin Blue-V Compliant Publishing Copy Pack, and Dual-Orientation Cover Production (cover interview with reference image).

## [2.0.0] - 2026-12-28

### Added
- Added Script-First Interview Branching, Douyin Blue-V Publishing Copy Pack, and Dual-Orientation Cover Production (cover interview with reference image).

## [1.2.0] - 2026-12-24

### Added
- **Silky Animated Cross-Orientation Multi-Panel Collages**: 3 portrait clips side-by-side in 16:9 / 3 landscape clips stacked vertically in 9:16 with staggered ease-out motion, slow Ken Burns drift, and decoupled V3 alpha hairline dividers.

## [1.1.0] - 2026-12-24

### Added
- **Zero Aspect-Ratio Stretching Law & True Rotated Orientation Detection**: Strictly bans stretching 16:9<->9:16; detects smartphone `rotation` side_data; enforces `setsar=1` and uniform `scaleX == scaleY`.

## [1.0.0] - 2026-12-24

### Added
- Four-Style Fresh Interview (`[ALWAYS ASK]`), Zero Physical Trimming (`Full-Length Always`), Strict Track Decoupling (`Zero Baked-In Overlays`), Long-Take Slow-Motion, 100% Verbatim Character Lock, Log/Flat ("灰片") Restoration, Gemini Web Lyria 3 Pro BGM Handoff, Anti-Offline Copy, and Scoped Single-Hotel Memory.
