# Changelog

All notable updates to the `video-production` Hotel Video Skill are documented in this file.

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
- **Retained All v2.0.0 Features**: Script-First Interview Branching, Douyin Blue-V Compliant Publishing Copy Pack, and Dual-Orientation Cover Production (`/grill-me` with reference image).

## [2.0.0] - 2026-12-28

### Added
- Added Script-First Interview Branching, Douyin Blue-V Publishing Copy Pack, and Dual-Orientation Cover Production (`/grill-me` with reference image).

## [1.2.0] - 2026-12-24

### Added
- **Silky Animated Cross-Orientation Multi-Panel Collages**: 3 portrait clips side-by-side in 16:9 / 3 landscape clips stacked vertically in 9:16 with staggered ease-out motion, slow Ken Burns drift, and decoupled V3 alpha hairline dividers.

## [1.1.0] - 2026-12-24

### Added
- **Zero Aspect-Ratio Stretching Law & True Rotated Orientation Detection**: Strictly bans stretching 16:9<->9:16; detects smartphone `rotation` side_data; enforces `setsar=1` and uniform `scaleX == scaleY`.

## [1.0.0] - 2026-12-24

### Added
- Four-Style Fresh Interview (`[ALWAYS ASK]`), Zero Physical Trimming (`Full-Length Always`), Strict Track Decoupling (`Zero Baked-In Overlays`), Long-Take Slow-Motion, 100% Verbatim Character Lock, Log/Flat ("灰片") Restoration, Gemini Web Lyria 3 Pro BGM Handoff, Anti-Offline Copy, and Scoped Single-Hotel Memory.
