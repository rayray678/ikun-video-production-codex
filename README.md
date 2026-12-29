# Hotel Video Production Skill (`video-production` v2.1.1 — ChatCut 排轨 + 剪映无损交接全功能版)

面向 **Google Antigravity**、**OpenAI Codex** 与 **WorkBuddy 桌面端** 的酒店短视频全流程交互式编排 Skill。采用 **ChatCut Desktop MCP** 后台独立排轨（不抢占剪映窗口、支持在剪映手动精修其他草稿），结合本地 **HyperFrames** 与 **FFmpeg**，实现从项目建档、文案优先访谈、看片选镜、防抖调色、透明动效渲染、剪映无损转场排轨，到 **紧扣本期内容的抖音蓝V合规发布包** 与 **竖屏+横屏双画幅封面制作** 的完整闭环。

## v2.1.1 核心能力与硬性规范

- **ChatCut 排轨 + 剪映专业版无损交接（不抢剪映窗口、导出 0 丢转场）**：
  - 由本地 `chatcut_desktop` MCP 新建全新空白工程（严禁列举、打开、克隆或参考任何其他草稿），方便你同时在剪映里手动修改其他草稿互不冲突。
  - **防导出剪映丢转场机制**：严禁使用剪映不兼容的 ChatCut 独占转场；需要柔和叠化时改用**跨轨 0.4s–0.8s 重叠 + 不透明度淡入关键帧**（导进剪映自由层级 100% 保留），或留**纯硬切**进剪映 3 秒「应用到全部」。
- **文案优先智能访谈**：Phase 3 第一题优先要文案——有文案直接参考文案定重点、跳过卖点追问；仅无文案的纯画面视频才从酒店资料中问卖点。
- **四大风格每条直问（绝不写死）**：每条视频逐项确认「视频风格与节奏」「动效与字幕风格」「每次全新的专属片尾动效 `HF-END`」「音乐风格与氛围」。
- **严禁横竖屏拉伸 + 丝滑跨方向分屏拼贴动效**：审片强制识别含手机旋转元数据在内的真实方向；`ffmpeg` 严禁强行拉伸（保持原始 `DAR` 与 `SAR=1:1`），ChatCut 中锁死等比缩放（`scaleX == scaleY`）。支持横屏三竖格、竖屏三横格（或双格）拼贴，配交错丝滑入场、微幅慢推漂移与独立 V3 透明细线边框。
- **全片非破坏性处理（无论多长一律不裁）**：严禁 `ffmpeg` 物理截断（禁用 `-ss`/`-t`/`-to`），100% 完整导出原片时长，仅在 ChatCut 时间轴做软裁切，无论在 ChatCut 还是导出进剪映后，随时可左右拉出完整余量。
- **动效与底片绝对分离**：所有覆盖层动效（含分屏细线边框）必须以透明背景渲染为独立 Alpha ProRes 4444 `.mov` 放 **V3 轨**，严禁嵌底片或烧录进 V1（导出剪映同样 0 会员费且替换底片动效不消失）。
- **100% 逐字零错别字锁死**：ChatCut 字幕、HyperFrames 动效、片尾与封面文案强制逐字对齐用户确认文案，交付前字符级比对。
- **慢运镜长镜头友好 + 抖动三级评估 + 灰片还原**：支持 1 句 1 镜或同场景连续 2 句共用 1 个慢运镜长镜头；自动识别灰片（Log/HLG）先还原 Rec.709 再全片统一调色。
- **抖音蓝V专属发布包（100% 紧扣本期视频内容，严禁货不对板）**：视频排轨验收后自动输出 3 版侧重不同的视频标题、5–8 个分层 `#话题标签` 与 1 条置顶评论引导话术，**强制逐条核对仅基于本期视频真实画面与旁白（绝不把酒店资料里本期未出镜的设施塞进标题）**，同时过滤广告法极限违禁词，并存档至 `05_work/publish-copy.md`。
- **竖屏 + 横屏双画幅封面制作（独立 `/grill-me` + 支持参考图）**：成片排轨完成后自动触发一轮封面 `/grill-me` 访谈，支持丢入参考图复刻版式质感，支持从已调色成片抽真实高清帧或用实拍图；封面标题同样强制紧扣本期画面内容、零错字、零拉伸，同时输出 `1080×1920`（严格锁定居中 `3:4` 抖音蓝V主页安全区）与独立横屏构图的 `1920×1080` 高清 PNG 至 `05_work/covers/`。
- **BGM 零 API 费衔接 + 防脱机 + 单店记忆隔离**：默认输出 Gemini 网页版 **Lyria 3 Pro** 英文提示词（不依赖 `gemini-api` CLI），额度耗尽自动切换 ChatCut 内置同风格曲库；只复制用到的素材进工作区；单店记忆隔离于 `.agents/rules/video-revision-memory.md`。

## 仓库目录结构

```text
.
├── README.md                                  # 项目说明、安装与多端更新指南
├── CHANGELOG.md                               # 版本更新日志
├── .gitignore                                 # 防止误传酒店资料、大体积素材、封面成品与单店记忆
└── video-production/                          # 核心 Skill 目录（共 7 个文件）
    ├── SKILL.md                               # 主流程编排与全局铁律
    └── references/
        ├── interview-checklist.md             # 文案优先 /grill-me 访谈清单与兜底类型
        ├── luxury-aesthetic-guide.md          # 多风格手册 + 跨方向丝滑分屏动效设计规范
        ├── footage-and-color-guide.md         # 审片、防拉伸、分屏、全片不裁、防抖、灰片调色与剪映安全转场
        ├── storyboard-template.md             # /plan 分镜与 ChatCut 多轨软裁模板
        ├── publish-and-cover-guide.md         # 抖音蓝V合规发布包（严禁货不对板）+ 双画幅封面规范
        └── workspace-memory-template.md       # 单店工作区记忆初始化模板
```

## 本机环境依赖

使用本 Skill 需在本地电脑准备好以下 4 项工具：

1. **FFmpeg & FFprobe**（支持 `libvidstab`）：用于抽帧审片、全片防抖、慢放、灰片还原与封面抽帧。
2. **Node.js (LTS)**：用于运行 HyperFrames 动效引擎。
3. **HyperFrames**：执行 `npx hyperframes skills update` 安装核心技能。
4. **ChatCut Desktop**：登录桌面端，并在侧边栏「这台电脑上的 Agent」中连接对应客户端（Antigravity / Codex / WorkBuddy）。如需精修，可直接通过 ChatCut 的 **Export → Project → 剪映专业版** 免费导出可编辑草稿。

## 各客户端安装与目录位置

将仓库中的 `video-production/` 文件夹放置或导入到对应客户端的技能目录后，重启客户端（或新开对话）即可生效：

| 客户端 | 全局 Skill 目标路径 / 导入方式 | 启动方式 |
| :--- | :--- | :--- |
| **Google Antigravity** | `~/.gemini/config/skills/video-production/` | `/grill-me /video-production 开始制作一条新视频` |
| **OpenAI Codex** | `~/.agents/skills/video-production/`（旧版兼顾 `~/.codex/skills/`） | 桌面端 `@Video Production` / CLI `$video-production` |
| **WorkBuddy 桌面端** | 左侧「技能 → 导入本地技能包」导入 `video-production` 文件夹或 ZIP | 挂载 `video-production` 后发「开始制作一条新视频」 |

## 其他电脑如何让 Agent 从 GitHub 直接更新

> **注意**：若仓库为 **Public（公开）**，可直接用下面指令让 Agent 拉取更新；若仓库为 **Private（私有）**，请先在浏览器打开 `https://github.com/zhangdongxu529/my-video-skills` 点击绿色 **Code → Download ZIP** 下载到本地，再交给 Agent 或导入 WorkBuddy。

把下面这句直接发给其他电脑上的 Agent 即可：

```text
请从我的 GitHub 仓库 https://github.com/zhangdongxu529/my-video-skills （或源码包 https://github.com/zhangdongxu529/my-video-skills/archive/refs/heads/main.zip ）下载最新版的 video-production 文件夹（包含 SKILL.md 和 references/ 全部 7 个文件），覆盖更新到本机当前客户端使用的 video-production 技能目录中；更新完成后列出各文件字节大小给我核对。
```

## 隐私与安全提醒

- 本仓库**仅存放通用 Skill 规则文件**。
- **切勿上传**任何酒店内部文档、价格表、实拍音视频素材、封面成品或单店记忆文件（`.agents/rules/video-revision-memory.md`）。
