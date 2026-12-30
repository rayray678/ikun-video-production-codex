# v2.3.0 执行与验收

由 Codex 运行，用户只需回答访谈、审批分镜和检查交付结果。需要 Python 3.10+，只使用标准库。命令中的 `S` 代表本技能的 `scripts` 绝对目录，`P` 代表本期项目根目录，`T` 代表当前会话独立临时目录。替换这些占位符，含空格的路径加引号。Windows 可使用 `python -X utf8 -B`，macOS/Linux 使用 `python3 -B`。每个命令支持 `--help`。阶段读取命令会先打印原文，执行和验收命令返回 JSON。退出码非 0 或 `ok=false` 时停在当前步骤，报告原因并修复后重跑。不可自行填入成功结果。

## Phase 0–2 预检、建档和读取记忆

1. 先通过 Codex 的工具发现机制核实当前会话实际可用的 `chatcut_desktop` 能力。只将该服务真实返回的工具名称数组保存到 `T/session-tools.json`，使用短名称或 `mcp__chatcut_desktop__` 前缀，不记录密钥、参数或项目数据。工具不可见时传空数组。不能手填预期值、从别的会话复制或调用草稿接口探测。
2. 运行 `python -B S/preflight.py --session-tools T/session-tools.json --out T/preflight.json`。可加 `--diagnose-codex` 对照独立 Codex 进程的工具发现结果。脚本只检查提供的当前会话工具清单和本机依赖，不会自行取得聊天上下文，独立诊断不替代当前会话。预检失败不得初始化项目。
3. 用户确认项目名后，运行 `python -B S/init_project.py P --preflight T/preflight.json`。同一酒店已有共享记忆时附加 `--memory 已确认的单店记忆文件绝对路径`。每条视频使用独立目录。续做同一视频先重新预检，用同一项目目录再次执行以刷新预检，保留进度。不要用旧项目状态开始新视频。
4. Phase 2 亲自完整读取返回的 `agents`、`memory` 路径并汇报。检查 `override`，不得改写无关规则。

## Phase 3 逐题确认

先问文案，使用以下二选一命令。已有文案直接取原件，跳过卖点问题。聊天内联文案可以在项目的规划文档区保存为纯文本草稿作为来源，审批后才复制进 `01_script/`。无文案只登记已确认的本期卖点。

```text
python -B S/project_state.py P script "文案原件绝对路径"
python -B S/project_state.py P visual "本期确认的 1 至 3 个卖点"
```

每次只提一个问题并等待用户本轮答复。收到后**只执行一次** `python -B S/project_state.py P style 项目键 "实际问题" "用户原答" "确认的具体方案"`。项目键按 `video` → `motion` → `HF-END` → `music` 顺序取值。用户只答编号时保留编号并在最后一项记录对应设计。预先提出的偏好仍需逐项直接确认。不得批量调用或自行补答。用 `python -B S/project_state.py P status` 查看进度，继续下一道待答问题。其余规格也按访谈清单逐题确认，再写 `05_work/project-brief.md`。

## Phase 4 审片与分镜

- 执行 `python -B S/inspect_footage.py P "素材一绝对路径" "素材二绝对路径"`。可再调用追加素材。以显示时间戳定位六帧并在 `05_work/_inspect/` 下为每条素材生成单帧和拼图。极短视频若无法得到六个不同的帧，停止并请求替换素材。技术失败的条目要保留失败记录，解决后重新运行。用户明确撤回无法抽帧的素材时，执行 `python -B S/inspect_footage.py P --retire clip-0002 --reason "用户确认撤回的具体原因"` 并补入新素材。保留原记录和撤回理由，不得用撤回来绕过缺片询问。
- **打开每张拼图和六张单帧**，稳定性补看连续帧。只在实际查看后填写 `footage-audit.json` 各条的 `viewed`、`used`（布尔值），`content`、`composition`、`shake`、`grey`、`window`（内容、构图评级、抖动等级、灰片依据、原速可用区间）以及 `usable_seconds`（原速可用秒数）。淘汰素材也记录。看不清则保留「不确定」，停下询问。不得改动文件指纹和探测值。执行 `python -B S/inspect_footage.py P` 同步 Markdown，并向用户展示记录。
- 写 `05_work/storyboard-plan.md`，包含完整第 9 节表格。同步建立 `05_work/approved-copy.json`，例如 `{"captions":"本期逐字完整旁白","hf":{"HF-01":"经确认的开场文字","HF-END":"经确认的落版文字"}}`。纯画面无字幕时 `captions` 用空字符串。每个动效都列出，没有文字的值用空字符串。审批时将这些基准一并给用户看。
- 执行 `python -B S/project_state.py P submit`，把返回的 `revision` 与该版完整分镜表一同发给用户，**立即硬停**。审批题第一项为 `1. (Recommended) 批准这版分镜，开始执行`。收到用户明确批准后，执行 `python -B S/project_state.py P approve "上次提交返回的完整 revision" "批准这版分镜，开始执行"`。选择该选项记录其原文。自由文本必须是明确批准本版的表达，使用实际答复，含糊或无法识别就请用户点选，不能代填。脚本核对状态和版本，无法自行认证聊天消息的发件人。
- `python -B S/project_state.py P revise plan` 撤销审批以修改分镜或追加素材。将 `plan` 改成某一风格键会同时清除该风格及后续风格，改成 `script` 会重置文案分支和四项风格。更新简报、审片、确认文案和分镜后重新提交与审批。只允许通过脚本更新 `production-state.json`。

## Phase 5 制作和回读

每批复制、处理、渲染、建工程或修改时间轴**之前**运行 `python -B S/project_state.py P gate` 核对批准记录。禁止绕开失败直接调用其他工具。`python -B S/project_state.py P copy` 重新核对后只复制已选视频和文案原件，按内容摘要去重，同名异内容保留两份。配音、音乐和标识按主流程只复制选用文件。`gate` 不替代宿主权限，不会自动拦截从其他终端发出的命令。

单独定位问题可用下列只读命令，输出由脚本验证，不能按示例数值代填。

```text
python -B S/check_orientation.py 原片 底片 --scale-x 1 --scale-y 1
python -B S/check_duration.py 原片 底片 --speed 0.5
python -B S/check_alpha.py 动效.mov 1080 1920
python -B S/check_copy.py 确认版.txt 实际版.txt
```

`speed` 只指**写出底片时**的速度。全长原速、仅在时间轴变速时填 1。半帧容差只用于解释编码取整，不能据此截断。时长相等仍需核实首尾和加工命令。Alpha 检查会实际解码，需人工复核内容与边缘。逐字比较只忽略换行。

### 回读清单

新建工程时保存工程标识。用当前项目的实际 MCP 回读结果写 `05_work/_inspect/readback.json`，包括工程标识和时间轴数据。保存带 `project_id` 或 `projectId` 及非空 `tracks` 的 JSON，轨道内须有真实的 `clips`、`segments` 或 `items`。响应嵌套时可保存多条本工程原始回读组成的数组。如果回读格式不兼容或不含明细，停止并报告，不能臆造字段或填空轨。把回读值、真实文件路径和已完成的复核记录整理到 `05_work/qa-input.json`。下例只是字段说明，不能把示例或计划当成回读依据。不能取得字段时标成未完成并停止交付。

```json
{
  "revision": "批准版本的完整摘要",
  "project_id": "本次新建的工程标识",
  "new_empty": true,
  "readback": "05_work/_inspect/readback.json",
  "canvas": [1080, 1920],
  "v1": [
    {"id":"clip-0001","track":"V1","file":"03_footage/原片.mp4","speed":1,"scaleX":1,"scaleY":1,"transition":"cut"}
  ],
  "hf": [
    {"id":"HF-END","track":"V3","file":"05_work/hyperframes-assets/hf-end.mov","text":"实际落版文字"}
  ],
  "captions": ["回读字幕第一段","第二段"],
  "audio": ["02_voiceover/录音.wav","04_audio_bgm/本期音乐.mp3"],
  "review": {}
}
```

- 所有路径相对于项目根目录。每个片段独立记录，自带缩放动画的 `v1` 项还须提供 `scale_keyframes`，值为 `[{"x":1,"y":1},{"x":1.04,"y":1.04}]` 这样的实际关键帧数组。每个入点只允许 `"cut"`（含首镜）或 `{"type":"opacity","from":"V1","to":"V1b","overlap":0.5,"opacity":[0,100]}`。跨轨叠化时同时目视检查轨道和曲线。
- 纯整屏卡用 `"track":"V2","full_card":true`。V3 必须是独立透明 MOV。`captions` 按时间顺序填写，纯画面无字幕用空数组。使用已核实的 ChatCut 内置音乐时标 `"chatcut_bgm":true`，本地音频逐个列入 `audio`。实际渲染文字与封面文案须取自渲染输入并看图核对，禁止复制确认基准冒充实际值。
- `review` 为键到**实际复核说明**的映射，不能只填布尔值或占位语。依次核实 `new_project_and_tracks`（本次工程、轨道及完整时长）、`visual_match`（逐句画面匹配）、`color_shake_speed`（恢复、调色、防抖及慢放）、`audio`（音乐、配音和混音）、`transition_readback`（逐处转场）、`independent_motion`（底片与动效独立）、`glyphs`（字幕、动效、零缺字）。必要时查看关键帧和导出工程。原始回读的真实性以及语义、审美、是否夹带未出镜卖点等需要实际查看，程序只能核对输入和本地文件。
- 执行 `python -B S/delivery_qa.py P --stage edit`。通过后制作发布包，将 `05_work/publish-copy.md` 的非空行限定为 3 行标题、1 行空格分隔的话题、1 行置顶评论。`review` 加 `current_episode_and_wording` 的内容匹配、逐条事实和禁用词复核。运行 `python -B S/delivery_qa.py P --stage publish`，通过后再发送发布包并开始独立封面访谈。

## Phase 6A / 6B 双画幅与返修

访谈确认封面文案后，按两个 PNG 文件名建立 `05_work/covers/approved-copy.json`，值为对应的全部锁定文字。两个成品分别目视检查后，在验收清单中加入 `covers` 字段，逐一填写渲染实际文字以及所有文字、徽标和 Logo 的外框 `[左,上,右,下]`（像素）。

```json
{
  "covers": {
    "cover-portrait-9x16.png": {"text":"竖屏实际文字","bounds":[[80,300,960,520]]},
    "cover-landscape-16x9.png": {"text":"横屏实际文字","bounds":[[100,200,1300,420]]}
  }
}
```

`review` 补充 `both_covers_and_actual_images`（真实底图、双画幅独立构图、安全区和逐字核对），运行 `python -B S/delivery_qa.py P --stage final`。必须顺序执行 `edit`、`publish`、`final`。重新验收前序会使后续旧报告变为 `STALE`。只改封面可重跑最终验收，若回读、底片、动效或音频变化，则从排轨开始重跑。报告保存在 `05_work/qa-edit.json`、`qa-publish.json`、`qa-final.json`。`FAILED` 修复错误，`REVIEW_REQUIRED` 补做复核，`CHECKS_PASSED` 仅表示本阶段文件及提交的证据通过检查。未实际在剪映导出并核对时，禁止声称导出验证成功。
