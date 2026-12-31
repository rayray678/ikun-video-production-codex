# Phase 0 工具预检

每次开工或换会话接续时都要实测。只做只读探测，不安装、不改配置、不访问任何草稿。先核实 Python 3.10+ 可运行，缺失时报告并给出 [Python 安装页](https://www.python.org/downloads/)。按 `references/automation.md` 的 Phase 0 运行预检脚本。逐项记录通过、缺失或无法验证，以及实际证据。收集完全部预检结果再报告，任一项未通过就停在 Phase 0。修复后重新预检。

| 项目 | 必须取得的证据 | 未通过时给用户的修复方法 |
| --- | --- | --- |
| `chatcut_desktop` MCP | 在当前 Codex 会话发现该服务实际暴露的新建工程、素材导入和时间轴编辑工具，核实连接正常。本机另行握手成功但当前会话未加载工具时，报告两者的区别，提示新开对话复检。仅查看工具定义和不涉及项目的连接状态。配置文件、安装目录、网页端、文档 MCP 和本技能的依赖声明均不能证明可用。 | 按 [ChatCut 官方指南](https://chatcut.io/docs/agent-plugin) 安装并打开桌面端，登录，在「这台电脑上的 Agent」中确认 Codex 已连接，再开新对话。 |
| FFmpeg、FFprobe 和 libvidstab | 分别执行 `ffmpeg -version` 和 `ffprobe -version`，两者都须成功。执行 `ffmpeg -hide_banner -filters`，逐名核实 `vidstabdetect` 和 `vidstabtransform` 均存在。 | 从 [FFmpeg 下载页](https://ffmpeg.org/download.html) 安装含 FFprobe 和 libvidstab 的完整构建，把其 `bin` 目录加入 PATH，重启终端和 Codex。若版本冲突，核对实际命中的可执行文件。 |
| Node.js | 执行 `node --version` 并核对 [HyperFrames 对 Codex 的运行要求](https://hyperframes.heygen.com/guides/with-codex)（Node.js 22.19 或以上），确认 `npm --version`、`npx --version` 可运行。 | 安装满足要求的 [Node.js LTS](https://nodejs.org/en/download) 和随附的 npm，重开终端。在 Windows 上可用 `npm.cmd` 和 `npx.cmd`。 |
| HyperFrames skill | 依次在 `~/.agents/skills/`、`~/.codex/skills/`、`$CODEX_HOME/skills/`（如已设置）查找并打开 `hyperframes/SKILL.md`，核对 `name: hyperframes` 和非空正文。报告首个有效实际路径，同名多份时警告，指向同一文件的链接去重。美感模型仅提示。仅 CLI 存在、项目局部副本、空目录或失效链接均不通过。 | 按 [官方安装指南](https://hyperframes.heygen.com/guides/skills) 执行 `npx hyperframes skills update`，核实共享目录中的入口文件，再开新对话。 |

### 当前会话必须发现的 12 个工具

- 工程与导入需要 `create_project`、`target_project`、`read_project`、`get_active_project`、`push_asset`。
- 时间线、轨道和片段编辑需要 `manage_timelines`、`edit_track`、`edit_item`。
- 时间线及片段核对需要 `preview_timeline`、`inspect_item`。字幕读写需要 `read_captions`、`edit_captions`。

缺任何一项都停在 Phase 0。只查工具定义，禁止调用工程工具探测。工作中不能用当前窗口代替绑定目标，禁止 `list_projects`。运行新版预检会使本会话旧记录立即失效，重新通过后用最新报告接续项目。若仅独立进程可见，确认 ChatCut 已连接 Codex，检查 `~/.codex/config.toml` 中 `[mcp_servers.chatcut_desktop]`，新开对话，仍不可见则重启 Codex 后复检。

- 严禁通过列举、打开、克隆或新建工程测试连接。若无法无副作用地验证，标为「无法验证」，说明缺少的证据。
- 回复时逐项列出实测版本、滤镜、技能路径和 MCP 工具可见性。只给未通过项附修复步骤。禁止用手写工程、脚本模拟时间轴或静态效果顶替缺失工具，禁止声称已经排轨。
- 全部通过后才能继续。执行中工具失联也要停下，报告最后一次可验证的操作和未完成项，修复并复检后从已核实的位置继续。不要为恢复进度查找其他草稿。
