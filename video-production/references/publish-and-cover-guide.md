# Douyin Blue-V Publishing Copy & Dual-Orientation Cover Guide

Use Section 1 immediately after ChatCut Desktop assembly in **Phase 5 Step 6**, and Section 2 during the mandatory `/grill-me` cover workflow in **Phase 6A**.

---

## 1. Douyin Blue-V (抖音蓝V企业号) Publishing Copy Pack

Always generate a compliant, high-performing publishing pack, save it to `<project-folder>/05_work/publish-copy.md`, AND print a clean copy-paste section in chat.

### 0. STRICT VIDEO-CONTENT GROUNDING LAW (标题与标签必须 100% 符合当前视频内容，严禁货不对板)
- **ONLY Summarize What Actually Appears in THIS Video**: Every video title, `#hashtag`, and pinned comment MUST strictly match THIS video's actual narration (`01_script/`) and actually shown timeline visuals (`storyboard-plan.md`).
- **BAN Unshown Hotel-Doc Amenities (严禁跨片套用酒店资料里未出镜的卖点)**: `*酒店详情介绍以及卖点*` describes the entire property, NOT necessarily this single clip! If THIS video only shows the afternoon tea and courtyard, **NEVER** put unshown facilities like "infinity pool", "hot spring", or "ocean suite" into the title or tags just to chase clicks.
- **Role of Hotel Docs Here**: Use workspace hotel docs ONLY to verify exact official hotel names, location/landmark names, and accurate facts for the specific rooms/experiences **shown in THIS video**.
- **Pre-Output Self-Check**: Before printing the titles, verify every key noun/selling point in all 3 titles against `storyboard-plan.md`: *Is this exact room, view, dish, or experience visibly shown or narrated in THIS video?* If NO -> remove and rewrite immediately.

### A. Three Distinct Video Title Options (15-35 Chinese chars, mobile-first hook, 100% matched to THIS video)
1. **Option A - Brand Atmosphere / Editorial (品牌氛围高级版)**: Evocative, refined tone echoing THIS video's actual scenes & vibe; ideal for brand prestige and saves.
2. **Option B - Hero Selling-Point / Conversion (卖点种草转化版)**: Front-loads the strongest visual hook or perk **actually showcased in THIS video** within the first 15 characters; ideal for group-buy / POI / booking conversion.
3. **Option C - Search SEO / Destination Discovery (搜索同城精准版)**: Naturally weaves `[City / Scenic Area / Landmark] + [Hotel Type / Scene Shown in THIS Video] + [Featured Highlight Shown in THIS Video]` to capture Douyin search and local travel intent.

### B. Tiered `#Hashtag` Recommendations (5 to 8 Tags Total - Quality Over Spam)
- **Official Brand (1-2 tags)**: Exact official hotel name / hotel group (e.g., `#XX酒店`).
- **City / Landmark Local SEO (2 tags)**: Target destination + hotel category (e.g., `#三亚酒店`, `#莫干山民宿`).
- **THIS Video's Actual Content / Scene (2-3 tags)**: Strictly tied to what THIS video actually shows (e.g., `#海景套房` only if the sea-view suite is shown; `#酒店下午茶` if afternoon tea is shown).
- **Travel Intent Broad Tag (1 tag)**: High-volume discovery tag fitting this video's theme (e.g., `#发现宝藏酒店`, `#周末去哪儿`).

### C. Optional Pinned Comment Guide (1 Compliant 置顶评论引导话术)
- One natural, non-spammy pinned comment matching THIS video's topic, prompting viewers to check the bottom-left POI location, view room/package details, or leave dates/questions in the comments.

### D. MANDATORY Douyin Blue-V Compliance & Content-Match Audit (零违禁词 + 零货不对板红线)
Douyin Enterprise Blue-V accounts face strict Advertising Law & content-relevance enforcement. BEFORE outputting ANY title, hashtag, pinned comment, or cover copy, audit and **STRICTLY ELIMINATE**:
- **Content Mismatch / Clickbait (货不对板)**: Zero mention of any facility, view, room type, or promotion that does NOT appear in THIS video.
- **Absolute / Superlative Claims**: `最` (最好/最美/最大/最低/最新/最佳/最豪华), `第一`, `唯一`, `绝对`, `顶级`, `极致`, `顶配`, `天花板` (avoid risky absolute phrasing in official enterprise copy), `100%`, `国家级`, `世界级`, `全网最低`, `史无前例`, `绝无仅有`, `永久`, `首选`.
- **Unverified / Fake Claims**: Never fabricate room counts, distances, star ratings, prices, or policies not confirmed in `*酒店详情介绍以及卖点*` or workspace hotel docs.
- **Single-Hotel Taboos**: Strictly obey every client wording taboo logged in `.agents/rules/video-revision-memory.md`.
- **Safe Alternatives**: Replace banned superlatives with authentic sensory or factual wording (e.g., `高口碑`, `沉浸式`, `一线观景`, `人气之选`, `宝藏`, `质感之选`, `推窗见海`).

---

## 2. Dual-Orientation Cover Production (竖屏 9:16 + 横屏 16:9 双画幅封面)

Triggered in **Phase 6A** right after video assembly so color-unified frames from the finished footage are ready.

### Step 1: MANDATORY `/grill-me` Interactive Cover Interview (One Question at a Time)
ALWAYS call `ask_question` with 2-4 concrete choices when available (Antigravity). NEVER skip these questions or auto-render covers without user alignment:

1. **Q1 - Reference Image (封面参考图)**:
   - Ask: *"Do you have a cover reference image you want me to emulate? You can drop it directly into chat, or let me design fresh covers matched to this video's Motion Style."*
   - Options: (1) Drop a reference image into chat now; (2) No reference image - design fresh matching this video's Motion & Video Style (Recommended if no ref); (3) Describe a custom cover style in words.
   - **If Reference Image Dropped**: Visually inspect and break down its **visual hierarchy, typography weight/pairing (serif vs sans), title placement, gradient scrim/vignette depth, badge/pill treatment, border/hairline accents, color palette, and negative space**. Replicate that exact design taste & layout structure while keeping **100% original hotel wording** (NEVER copy text, brand names, or unrelated graphics from the reference image!).
2. **Q2 - Base Image Source (封面底图来源)**:
   - Options: (1) **Extract 2-3 hero frames from THIS video's already color-unified footage for me to choose (Recommended - 100% authentic & perfectly color-matched to the video)**; (2) Drop high-res real hotel photos directly into chat (agent copies them into `05_work/covers/_src/`); (3) Use different base images for portrait vs. landscape.
   - If Option 1 is chosen: extract 3 sharp, clutter-free, well-composed candidate PNG frames via `ffmpeg` from the graded V1 clips into `05_work/covers/_candidates/`, show them to the user, and wait for the user to pick!
3. **Q3 - Cover Copy (封面主标题与副标/角标 - 严禁货不对板)**:
   - Propose 2-3 punchy, Blue-V-compliant combinations (e.g., **6-10 char Main Title** + optional short eyebrow/badge/subtitle) that **100% match THIS video's actual content and the chosen cover base image** (ZERO unshown amenities, ZERO banned Advertising Law extreme words), plus Custom. Once user confirms, **lock 100% character-for-character verbatim (0 typos)**.
4. **Q4 - Brand Elements (品牌元素)**:
   - Ask whether to include the hotel logo (using workspace logo or chat-dropped logo), official hotel name, or city/location micro-tag.

### Step 2: Code-Rendered Authentic Photo Covers (ZERO Stretching, ZERO AI Distortion, ZERO Typos)

- **Why Code-Rendered HTML/CSS + Headless Browser / HyperFrames**:
  - Preserves **100% authentic hotel architecture and interior details** (unlike generative image AI that hallucinates or distorts buildings/rooms).
  - Guarantees **100% pixel-sharp Chinese typography with 0 typos and 0 garbled characters**.
  - Accurately replicates subtle editorial reference-image aesthetics (feathered gradient scrims, `1px` champagne hairlines, frosted badges, letter-spacing).
- **STRICT Dual-Canvas Specifications**:
  1. **Portrait Cover (`<project-folder>/05_work/covers/cover-portrait-9x16.png`)**:
     - Exact resolution: **`1080 x 1920` (9:16)**, PNG.
     - Base image scaling: `object-fit: cover` (**strictly uniform `scaleX == scaleY`, ZERO stretching**; focus crop on the hero architectural/scenic subject).
     - **Douyin Blue-V `3:4` Profile Grid Safe Zone (CRITICAL)**: Lock ALL main titles, subtitles, badges, and logos strictly inside the **centered `3:4` safe rectangle (`1080 x 1440` centered vertically, i.e., `y: 240px` to `1680px`, with `>= 64px` left/right padding)**. This guarantees the cover looks gorgeous full-screen in the Douyin feed AND zero characters get clipped on the Blue-V homepage 3:4 grid!
  2. **Landscape Cover (`<project-folder>/05_work/covers/cover-landscape-16x9.png`)**:
     - Exact resolution: **`1920 x 1080` (16:9)**, PNG.
     - **Independent Horizontal Composition**: NEVER stretch or lazily letterbox the portrait cover! Re-compose typography hierarchy, font scale, scrim direction, and visual balance specifically for widescreen `16:9` (e.g., rule-of-thirds left/bottom editorial lockup or balanced center frame) with `object-fit: cover` uniform scaling (`scaleX == scaleY`).
- **Mandatory Visual Cover QA**:
  - Visually inspect BOTH rendered PNGs yourself before presenting to the user:
    - [ ] **0 typos / 0 missing glyphs (`□`)** - 100% character-for-character match to confirmed cover copy.
    - [ ] **100% content-matched** - title & visual accurately reflect THIS video's actual scenes (0 clickbait).
    - [ ] **0 stretching / 0 architectural distortion** - straight lines, natural proportions.
    - [ ] **High legibility & reference fidelity** - crisp contrast over dark/bright areas via subtle feathered scrim, tasteful typography matching reference image or chosen Motion Style.
    - [ ] **Portrait `3:4` safe zone verified** - no title/logo intruding into top `240px` or bottom `240px` crop zones.
