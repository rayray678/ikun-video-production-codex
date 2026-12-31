# ikun 酒店短视频制作 · Codex v2.3.2

`ikun-video-production` 用于酒店实拍短视频制作、ChatCut 排轨、剪映交接、抖音蓝V发布包和竖屏＋横屏双封面。排轨使用本机 **ChatCut Desktop MCP**，可同时在剪映中手动精修其他草稿。

## 二次开发声明与致谢

感谢原作者 [zhangdongxu529](https://github.com/zhangdongxu529) 分享 [my-video-skills](https://github.com/zhangdongxu529/my-video-skills)。本项目基于其 [v2.1.1 版本](https://github.com/zhangdongxu529/my-video-skills/tree/4620d605ee70032a6f9ce1cd1eeae714da358ea1) 独立二次开发。文案优先、逐条访谈、全长底片、透明动效分轨、剪映交接和双画幅封面的工作方法来自原项目。

[rayray678](https://github.com/rayray678) 维护本仓库的 Codex 适配、执行脚本与自动验收。`ikun-video-production` 为独立名称，本版的修改、维护及问题反馈由本仓库负责。感谢原作者为酒店视频制作整理的细致规范。详见 [版本记录](CHANGELOG.md)。

## v2.3.2 测试分支

在另一台电脑验证此版时，明确从 `codex/v2.3.2-footage-quality` 检出，确认 `SKILL.md` 的版本后按下文整目录安装。默认安装会取 main。旧项目在重新提交分镜前须重新审片、选片并审批。不要直接沿用旧版批准记录。

- 文案和四项访谈后，审片按镜头记录曝光、暗部、高光、饱和、边缘和可选美感分。阈值见 [quality.json](ikun-video-production/references/quality.json)。先打开本地选片页，用户贴回结果后才生成分镜表并另行审批。
- 验收需要本期完整的合成预览，逐帧检查黑边，逐镜检查亮度。默认只提不压。覆盖动效只用透明 V3，独立 V2 必须单列获批且不超过 2 秒。高细节画面优先硬切，跨轨叠化最多 0.5 秒。
- 运行 `python -X utf8 -B -m unittest discover -s ikun-video-production/tests -v` 做离线回归。测试使用临时目录与模拟回读，不操作工程。

### 可选的本地美感评分

基础功能只需要标准库与原有工具。可选依赖安装在执行脚本的 Python 环境中。模型目录默认为 `~/.cache/ikun`，可用环境变量 `IKUN_MODELS` 指向其他绝对路径。权重只从下列官方来源取得，放在仓库外。脚本不联网、不自动安装。大小为权重估算，不含 Python 包。

1. 首选 [LAION improved-aesthetic-predictor](https://github.com/christophschuhmann/improved-aesthetic-predictor) 的 `sac+logos+ava1-l14-linearMSE.pth`（Apache-2.0，约 3.7 MB）与 [OpenAI CLIP](https://github.com/openai/CLIP) 的 `ViT-L-14.pt`（MIT，约 890 MB）。手动下载评分头到模型目录。需要时执行以下命令安装依赖和下载编码器。

```sh
python -m pip install "torch>=2.6" torchvision pillow git+https://github.com/openai/CLIP.git
python -c "import clip,os,pathlib; clip.load('ViT-L/14',device='cpu',download_root=os.getenv('IKUN_MODELS') or str(pathlib.Path.home()/'.cache/ikun'))"
```

2. 备选 [idealo NIMA MobileNet](https://github.com/idealo/image-quality-assessment/tree/master/models/MobileNet)（Apache-2.0）。执行 `python -m pip install tensorflow pillow`，将 `weights_mobilenet_aesthetic_0.07.hdf5`（约 13 MB 参数，完整文件可能含训练状态）放在同一目录。
3. 预检只提示。每镜独立子进程推理，优先 LAION，失败尝试已配好的 NIMA，每个后端超时 60 秒。无模型、依赖损坏、推理失败或有效帧不足时在报告中注明仅客观数据。首次配置后用新目录运行 `python -B ikun-video-production/scripts/quality.py 视频路径 报告目录`，检查 `quality.json` 中的 `aesthetic.status/mean/peak`。已缓存的旧审片记录要重新分析才会出现模型分数。

## 一句话安装

把下面这句话直接发给另一台电脑上的 Codex 即可。

```text
请从我的 GitHub 仓库 https://github.com/rayray678/ikun-video-production-codex 安装或更新 ikun-video-production 到 ~/.agents/skills/ikun-video-production/，保留全部 scripts、references 和 agents 文件，更新前备份同名旧版，再验证 Codex 能识别 $ikun-video-production 并汇报缺少的依赖。
```

已安装 Node.js 的电脑也可在终端执行以下 [skills CLI](https://github.com/vercel-labs/skills) 命令。已有同名技能时请先备份本地修改。

```sh
npx --yes skills add rayray678/ikun-video-production-codex --skill ikun-video-production -a codex -g -y
```

该命令只安装本技能。ChatCut Desktop、HyperFrames 和本地工具按下表分别准备。新开 Codex 会话后输入 `$ikun-video-production 开始制作本期酒店视频，先做工具预检`。

## 在 Codex 中使用

1. 将本仓库的 [ikun-video-production/](ikun-video-production/) **整目录**放到 `~/.agents/skills/ikun-video-production/`（Windows 为 `%USERPROFILE%\.agents\skills\ikun-video-production\`）。检查入口是 `ikun-video-production/SKILL.md`，并保留同级的 `agents/`、`scripts/`、`references/` 和 `tests/`。避免同时安装多个同名副本。
2. 在酒店项目工作区新开 Codex 对话，输入下面的请求。制作项目和技能仓库分开放置。

   > 请用 `$ikun-video-production` 制作本期酒店短视频，先预检工具，再逐题访谈。

3. Phase 0 会列出实测结果。缺项时先按下表修复，重开会话再预检。详细步骤见 [工具预检](ikun-video-production/references/tool-preflight.md)。

| 工具 | 准备方法 |
| --- | --- |
| [Python 3.10+](https://www.python.org/downloads/) | 执行与验收脚本只用 Python 标准库，无需另装 Python 包。 |
| [ChatCut Desktop](https://chatcut.io/docs/agent-plugin) | 安装、登录，在「这台电脑上的 Agent」确认 Codex 已连接。新会话须能发现 `chatcut_desktop` 本地工具。 |
| [FFmpeg 与 FFprobe](https://ffmpeg.org/download.html) | 使用包含 libvidstab 的完整版本，`ffmpeg -filters` 须同时列出 `vidstabdetect` 和 `vidstabtransform`。 |
| [Node.js](https://nodejs.org/en/download) | 安装满足 HyperFrames 要求的 LTS 版本，确认 Node.js、npm、npx 可运行。 |
| [HyperFrames](https://hyperframes.heygen.com/guides/with-codex) | 执行 `npx hyperframes skills update`，按预检报告核实实际生效路径，检查同名副本。 |

## v2.3.2 执行与验收

本版按当前 Codex 会话检查 12 个 ChatCut 工具。重新预检后用最新报告接续项目。每条视频首次执行先创建空白工程，固定工程和时间线标识。导入默认关闭云端转写，需要时先针对该文件取得用户明确同意。

**历史验证范围为 v2.3.1 在 Windows 的 ChatCut Desktop 0.12.31 本地排轨与回读。v2.3.2 只做离线检查，尚待原片和工程验证。** 合成彩条、透明动效、正弦音和单句字幕通过排轨验收。颠倒动效层级、缩短底片时均被拦截。其他版本或复杂响应结构不匹配时停止并保留原始响应。未验证剪映实际导出。

| 制作环节 | 脚本检查和输出 |
| --- | --- |
| 开工 | 按阶段读取参考文件并记录清单，检查依赖，建立项目目录、单店记忆和 `AGENTS.md`，保留原有内容。 |
| 文案与四项风格 | 分开记录视频、动效字幕、专属片尾和音乐的提问与答复。用户事先说过偏好也要逐题确认。 |
| 选镜 | 根据真实时间戳提取六帧和拼图，记录显示方向、色彩标签及逐条审片结果。 |
| 审批与复制 | 分镜、文案、简报和审片记录绑定到同一版本。验明当前版本已获批准后，才复制选用视频和文案。 |
| 交付 | 核对底片比例和全片时长、V3 透明像素、实际字幕及动效文案、回读轨道、转场、发布包、双封面尺寸和安全区。 |

[执行与验收指南](ikun-video-production/references/automation.md) 列出命令、输入字段和返修办法。打开项目 `05_work/qa-edit.json`、`qa-publish.json` 和 `qa-final.json` 可以看见错误和待复核项。用户答复、工具清单和时间轴回读需从真实会话取得，脚本无法替代目视审片、语义核对或剪映实际导出。下方业务规范是交付要求，是否达标须按每个项目的验收结果判断。

维护者可在仓库根目录运行 `python -B -m unittest discover -s ikun-video-production/tests -v`。测试用 FFmpeg 生成合成视频，使用隔离的模拟项目，不打开 ChatCut 草稿。

## 审批与记忆

- 每个阶段开始前会完整读取路由表指定的文件并列出已读清单。内置访谈每次只问一题，等待作答后继续。
- 每条候选素材按时长的 10%、25%、45%、65%、85%、95% 抽帧，检查拼图和每张图，输出逐条审片记录。看不清就标「不确定」并询问。
- 分镜写入 `05_work/storyboard-plan.md` 后，在对话中发出完整分镜表并停下。明确批准当前版后才会复制选用素材、处理底片、渲染和排轨。排轨验收后交付发布包，另做封面访谈。
- 项目根目录的 `AGENTS.md` 指向 `.agents/rules/video-revision-memory.md`。从该项目根目录打开后续对话，Phase 2 仍会显式读取单店记忆并报告要点。仅跨酒店通用规则写入 `~/.codex/AGENTS.md`。记忆修改后展示实际 diff，等你确认。
- Codex 的加载方式见 [技能目录和元数据](https://developers.openai.com/codex/skills/) 与 [AGENTS.md](https://developers.openai.com/codex/guides/agents-md/)。`agents/openai.yaml` 声明所需的本地 MCP，服务连接由 ChatCut Desktop 注册。

## 核心能力与硬性规范

- **ChatCut 排轨 + 剪映专业版无损交接（不抢剪映窗口、导出 0 丢转场）**：
  - 由本地 `chatcut_desktop` MCP 新建全新空白工程（严禁列举、打开、克隆或参考任何其他草稿），方便你同时在剪映里手动修改其他草稿互不冲突。
  - **防导出剪映丢转场机制**：严禁使用剪映不兼容的 ChatCut 独占转场；需要柔和叠化时改用**跨轨 0.4s–0.5s 重叠 + 不透明度淡入关键帧**（导进剪映自由层级 100% 保留），或留**纯硬切**进剪映 3 秒「应用到全部」。
- **文案优先智能访谈**：Phase 3 第一题优先要文案——有文案直接参考文案定重点、跳过卖点追问；仅无文案的纯画面视频才从酒店资料中问卖点。
- **四大风格每条直问（绝不写死）**：每条视频逐项确认「视频风格与节奏」「动效与字幕风格」「每次全新的专属片尾动效 `HF-END`」「音乐风格与氛围」。
- **严禁横竖屏拉伸 + 丝滑跨方向分屏拼贴动效**：审片强制识别含手机旋转元数据在内的真实方向；`ffmpeg` 严禁强行拉伸（保持原始 `DAR` 与 `SAR=1:1`），ChatCut 中锁死等比缩放（`scaleX == scaleY`）。支持横屏三竖格、竖屏三横格（或双格）拼贴，配交错丝滑入场、微幅慢推漂移与独立 V3 透明细线边框。
- **全片非破坏性处理（无论多长一律不裁）**：严禁 `ffmpeg` 物理截断（禁用 `-ss`/`-t`/`-to`），100% 完整导出原片时长，仅在 ChatCut 时间轴做软裁切，无论在 ChatCut 还是导出进剪映后，随时可左右拉出完整余量。
- **动效与底片绝对分离**：所有覆盖层动效（含分屏细线边框）必须以透明背景渲染为独立 Alpha ProRes 4444 `.mov` 放 **V3 轨**，严禁嵌底片或烧录进 V1（导出剪映同样 0 会员费且替换底片动效不消失）。
- **100% 逐字零错别字锁死**：ChatCut 字幕、HyperFrames 动效、片尾与封面文案强制逐字对齐用户确认文案，交付前字符级比对。
- **慢运镜长镜头友好 + 抖动三级评估 + 灰片还原**：支持 1 句 1 镜或同场景连续 2 句共用 1 个慢运镜长镜头；自动识别灰片（Log/HLG）先还原 Rec.709 再全片统一调色。
- **抖音蓝V专属发布包（100% 紧扣本期视频内容，严禁货不对板）**：视频排轨验收后自动输出 3 版侧重不同的视频标题、5–8 个分层 `#话题标签` 与 1 条置顶评论引导话术，**强制逐条核对仅基于本期视频真实画面与旁白（绝不把酒店资料里本期未出镜的设施塞进标题）**，同时过滤广告法极限违禁词，并存档至 `05_work/publish-copy.md`。
- **竖屏 + 横屏双画幅封面制作（内置独立访谈 + 支持参考图）**：成片排轨完成后自动触发一轮封面访谈，支持丢入参考图复刻版式质感，支持从已调色成片抽真实高清帧或用实拍图；封面标题同样强制紧扣本期画面内容、零错字、零拉伸，同时输出 `1080×1920`（严格锁定居中 `3:4` 抖音蓝V主页安全区）与独立横屏构图的 `1920×1080` 高清 PNG 至 `05_work/covers/`。
- **BGM 零 API 费衔接 + 防脱机 + 单店记忆隔离**：默认输出 Gemini 网页版 **Lyria 3 Pro** 英文提示词（不依赖 `gemini-api` CLI），额度耗尽自动切换 ChatCut 内置同风格曲库；只复制用到的素材进工作区；单店记忆隔离于 `.agents/rules/video-revision-memory.md`。

## 仓库目录

```text
.
├── README.md
├── CHANGELOG.md
└── ikun-video-production/
    ├── SKILL.md
    ├── agents/
    │   └── openai.yaml
    ├── scripts/                  # 执行、验收和共用代码
    ├── tests/                    # 离线回归测试
    └── references/
        ├── quality.json
        ├── automation.md
        ├── tool-preflight.md
        ├── interview-checklist.md
        ├── luxury-aesthetic-guide.md
        ├── footage-and-color-guide.md
        ├── storyboard-template.md
        ├── publish-and-cover-guide.md
        └── workspace-memory-template.md
```

## 更新与回退

从本仓库的 `main` 分支获取更新。需要复现首次适配版本时，选择 `v2.2.0` 标签。按提交记录或标签选定版本，备份现有本地改动后，整体更新技能目录，避免混用不同版本的主文件和参考文件。新开会话核对预检结果。需要回退时，从历史提交中取出对应的 `ikun-video-production/` 目录重新安装。

## 隐私与安全提醒

- 本仓库**仅存放通用技能、脚本、测试和文档**。
- **切勿上传**任何酒店内部文档、价格表、实拍音视频素材、封面成品或单店记忆文件（`.agents/rules/video-revision-memory.md`）。
