# Changelog

All notable updates to the `video-production` Hotel Video Skill are documented in this file.

## [2.0.0] - 2026-12-28

### Changed (Breaking Architecture Upgrade)
- **Switched Completely to JianYing Pro Official MCP (`@capcut/jianying-mcp` + `jianying-create`)**:
  - Replaced ChatCut Desktop with native **JianYing Pro Desktop** as the primary multi-track timeline engine.
  - Eliminated cross-editor draft export transition/font loss by applying native JianYing Pro transitions and fonts directly inside brand-new empty JianYing Pro drafts.
  - Updated BGM exhaustion fallback to JianYing Pro built-in library and visual screening to native multimodal video + FFmpeg frame extraction.

### Added
- **Script-First Interview Branching (Phase 3 Q1)**: Always asks for the user's script first; if provided, derives video priorities directly from the script and skips asking for hero selling points. Asks for 1-3 selling points only on no-script visual videos.
- **Douyin Blue-V Publishing Copy Pack (Phase 5 Step 6 & `references/publish-and-cover-guide.md`)**: Automatically generates 3 distinct titles (Brand Atmosphere / Hero Conversion / Search SEO), 5-8 tiered `#hashtags`, and 1 pinned comment CTA audited strictly against Douyin Blue-V Advertising Law banned superlatives, saved to `05_work/publish-copy.md`.
- **Dual-Orientation Cover Production (Phase 6A & `references/publish-and-cover-guide.md`)**: Automatically triggers a dedicated `/grill-me` cover interview after video assembly (supporting user reference images to emulate layout/typography taste, and extracting real graded video frames or using real hotel photos), rendering both `1080x1920` portrait covers (locked inside centered 3:4 Douyin Blue-V grid safe zone) and independently composed `1920x1080` landscape covers to `05_work/covers/` with zero stretching and zero typos.

## [1.2.0] - 2026-12-24

### Added
- **Silky Animated Cross-Orientation Multi-Panel Collages**: 3 portrait clips side-by-side in 16:9 / 3 landscape clips stacked vertically in 9:16 with staggered ease-out motion, slow Ken Burns drift, and decoupled V3 alpha hairline dividers.

## [1.1.0] - 2026-12-24

### Added
- **Zero Aspect-Ratio Stretching Law & True Rotated Orientation Detection**: Strictly bans stretching 16:9<->9:16; detects smartphone `rotation` side_data; enforces `setsar=1` and uniform `scaleX == scaleY`.

## [1.0.0] - 2026-12-24

### Added
- Four-Style Fresh Interview (`[ALWAYS ASK]`), Zero Physical Trimming (`Full-Length Always`), Strict Track Decoupling (`Zero Baked-In Overlays`), Long-Take Slow-Motion, 100% Verbatim Character Lock, Log/Flat ("灰片") Restoration, Gemini Web Lyria 3 Pro BGM Handoff, Anti-Offline Copy, and Scoped Single-Hotel Memory.
