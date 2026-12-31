# v2.3.2 执行与验收

由 Codex 运行，用户只需回答访谈、网页选片、审批分镜和检查交付结果。需要 Python 3.10+，基础功能只使用标准库，美感模型可选。命令中的 `S` 代表本技能的 `scripts` 绝对目录，`P` 代表本期项目根目录，`T` 代表当前会话独立临时目录。替换这些占位符，含空格的路径加引号。Windows 可使用 `python -X utf8 -B`，macOS/Linux 使用 `python3 -B`。每个命令支持 `--help`。阶段读取命令会先打印原文，执行和验收命令返回 JSON。退出码非 0 或 `ok=false` 时停在当前步骤，报告原因并修复后重跑。不可自行填入成功结果。

## Phase 0–2 预检、建档和读取记忆

1. 先通过 Codex 的工具发现机制核实当前会话实际可用的 `chatcut_desktop` 能力。只将该服务真实返回的工具名称数组保存到 `T/session-tools.json`，使用短名称或 `mcp__chatcut_desktop__` 前缀，不记录密钥、参数或项目数据。工具不可见时传空数组。不能手填预期值、从别的会话复制或调用草稿接口探测。
2. 运行 `python -B S/preflight.py --session-tools T/session-tools.json --out T/preflight.json`。可加 `--diagnose-codex` 对照独立 Codex 进程的工具发现结果。脚本只检查提供的当前会话工具清单和本机依赖，不会自行取得聊天上下文，独立诊断不替代当前会话。预检失败不得初始化项目。正式预检启动时先撤销旧记录。脚本以 Codex 线程、会话和可用的宿主进程标识核对系统临时目录下的最新一次检查，只保存标识摘要和检查结果。若宿主不提供线程和会话标识，由调用方为本会话新建随机 `IKUN_SESSION_ID` 并在每条命令保持一致，禁止跨会话复用。独立诊断（只给 `--diagnose-codex`）不签发记录。
3. 用户确认项目名后，运行 `python -B S/init_project.py P --preflight T/preflight.json`。同一酒店已有共享记忆时附加 `--memory 已确认的单店记忆文件绝对路径`。每条视频使用独立目录。续做同一视频先重新预检，用同一项目目录再次执行以刷新预检，保留进度。不要用旧项目状态开始新视频。
4. Phase 2 亲自完整读取返回的 `agents`、`memory` 路径并汇报。检查 `override`，不得改写无关规则。

## Phase 3 逐题确认

先问文案，使用以下二选一命令。已有文案直接取原件，跳过卖点问题。聊天内联文案可以在项目的规划文档区保存为纯文本草稿作为来源，审批后才复制进 `01_script/`。无文案只登记已确认的本期卖点。

```text
python -B S/project_state.py P script "文案原件绝对路径"
python -B S/project_state.py P visual "本期确认的 1 至 3 个卖点"
```

每次只提一个问题并等待用户本轮答复。先由 Codex 判断回复是否回答当前问题。具体意见中提及「上次」「默认」不构成推脱。与问题无关的意见可另记，仍须追问本题。脚本只过滤纯推脱，不判断语义。获得明确答复后**只执行一次** `python -B S/project_state.py P style 项目键 "实际问题" "用户原答" "确认的具体方案"`。项目键按 `video` → `motion` → `HF-END` → `music` 顺序取值。用户只答编号时保留编号并在最后一项记录对应设计。预先提出的偏好仍需逐项直接确认。不得批量调用或自行补答。用 `python -B S/project_state.py P status` 查看进度，继续下一道待答问题。其余规格也按访谈清单逐题确认，再写 `05_work/project-brief.md`。

## Phase 4 审片与分镜

- 执行 `python -B S/inspect_footage.py P "素材一绝对路径" "素材二绝对路径"`。可再调用追加素材。以显示时间戳定位六帧并在 `05_work/_inspect/` 下为每条素材生成单帧和拼图。极短视频若无法得到六个不同的帧，停止并请求替换素材。技术失败的条目要保留失败记录，解决后重新运行。用户明确撤回无法抽帧的素材时，执行 `python -B S/inspect_footage.py P --retire clip-0002 --reason "用户确认撤回的具体原因"` 并补入新素材。保留原记录和撤回理由，不得用撤回来绕过缺片询问。
- **打开每张拼图和六张单帧**，稳定性补看连续帧。只在实际查看后填写 `footage-audit.json` 各条的 `viewed`、`used`（布尔值），`content`、`composition`、`shake`、`grey`、`window`（内容、构图评级、抖动等级、灰片依据、原速可用区间）以及 `usable_seconds`（原速可用秒数）。淘汰素材也记录。看不清则保留「不确定」，停下询问。不得改动文件指纹和探测值。执行 `python -B S/inspect_footage.py P` 同步 Markdown，并向用户展示记录。

### 先网页选片，收到结果再写分镜

1. 同步查看 `_inspect` 内逐条 `quality.json`、六帧拼图（格宽 540）与每个入围镜头的 `key` 原尺寸图。按真实帧时间分段，FFmpeg scdet 分数 ≥5 切分。慢叠化、闪灯可能漏切或误切，须看连续画面复核。分析不物理裁底片。判据集中在 `references/quality.json`。修改阈值后重新审片。
2. 全帧等权，以宽 540 的 SDR 8 位 TV 范围 Y′ 码值计算。YAVG <100 或 Y′<48 的占比 >42% 为偏暗。Y′≥230 占比 >8% 为过曝。SATAVG <8 为发灰。四邻域拉普拉斯响应加 128 并限幅到 8 位后与 128 的平均绝对差 <1.4 为发虚。字幕和噪点会抬高清晰度，低纹理景观可能偏低。模型可用时在镜头 20%、50%、80% 取不同帧计算均值与最高分。只用客观数据时如实报告。
3. 为每个实拍分镜位写 2–3 个不同候选到 `P/05_work/_inspect/slots.json`。缺片时先补片。逐个核对原图后才写 viewed。镜号与后续第 9 节一致。多格用同一 shot，按底片排列顺序分别填写 panel 1、2、3。禁止拿同一候选凑数。示意输入如下。

```json
[{"shot":"01","panel":1,"title":"庭院开场","candidates":[
  {"id":"clip-0001","scene":1,"composition":"A","stability":19,"match":9,"reason":"光线均匀，庭院层次分明。","viewed":true},
  {"id":"clip-0002","scene":2,"composition":"B","stability":16,"match":10,"reason":"门头契合文案，边缘略杂。","viewed":true}
]}]
```

4. 构图 A/B/C 得 25/16/0。稳定度 0–20、文案匹配 0–10 由连续画面与文案判断。曝光 25 分减去离 128 的绝对差除以 6，过曝再扣 12，偏暗扣 10，最低 0。美感均值乘 2，限 0–20 分。回退用边缘×2（至多 12）加饱和度÷2（至多 8）。相加满分 100。偏暗、过曝、发虚、C 级或人工设 `exclude:true` 的只作备选，网页须明确指定。无法挽救的抖动淘汰。没有合格镜头时不得自动推荐。
5. `python -B S/selection.py P build P/05_work/_inspect/slots.json`。把 `P/05_work/_inspect/select/index.html` 给用户，传到另一台机器时整目录复制。短预览最长 4 秒，仅供选片。**停在此处**。用户点选、备注，复制结果贴回对话。浏览器禁用存储时在关闭前复制。不得代填回贴。若要换一组，先更新候选再生成网页。
6. 将用户原样回贴保存为 `P/05_work/_inspect/reply.json`，执行 `python -B S/selection.py P accept P/05_work/_inspect/reply.json`。脚本回填 used。核对备注并再次同步审片 Markdown。选片结果只表示用户的素材选择。更换访谈或审片内容须重建页面，旧回贴无效。多镜头素材底片栏必须标明原速入出点且在所选镜头区间内。网页文件与回贴由脚本校验，用户身份与真实意愿须对照本轮消息。

### 分镜与审批

- 写 `05_work/storyboard-plan.md`，包含完整第 9 节表格。同步建立 `05_work/approved-copy.json`，例如 `{"captions":"本期逐字完整旁白","hf":{"HF-01":"经确认的开场文字","HF-END":"经确认的落版文字"}}`。纯画面无字幕时 `captions` 用空字符串。每个动效都列出，没有文字的值用空字符串。审批时将这些基准一并给用户看。
- 提交前逐镜核对第 9 节。镜号唯一，九列齐全，无示例占位，起止时间写 `MM:SS-MM:SS`（可带小数或小时），按时间排列，跨轨重叠须体现在实际起止时间中。底片栏写 `clip-0001`，多格写 `clip-0001 + clip-0002`。有指定原速入出点和慢放时可写 `clip-0001[00:01-00:05.5]@0.5x`，区间须在原片内并符合已审可用时长。每个选用编号必须出现。独立整屏卡的底片栏只写 `V2`，动效栏写 `V2 整屏 HF-END`（换成实际动效编号），单列获批且 ≤2 秒，不得覆盖 V1。其他无内容项写「无」。
- 有文案时，第 9 节第 4 列逐镜写实际覆盖的完整原文，每句仅出现一次。无旁白的行写「无」。第 10 节动效表如有填写，第 1 列写纯编号，第 4 列写逐字文案，无字写「无」。正文不要添加装饰引号或 Markdown 强调，表内换行用 `<br>`，竖线用 `\|`。提交时与锁定文字逐字比较。
- TXT 和 Markdown 使用原始 UTF-8 正文逐字比对，只忽略换行。其他文档先对照原件提取正文，交用户核实，保存为 `05_work/script-transcript.txt`，并在 `approved-copy.json` 加入原件 SHA-256 字段 `transcript_source_sha256`。不得把锁定字幕直接当作原文。每次正式复检（含 Phase 4）后须用最新通过记录重新运行建档接续命令。
- 执行 `python -B S/project_state.py P submit`，把返回的 `revision` 与该版完整分镜表一同发给用户，**立即硬停**。审批题第一项为 `1. (Recommended) 批准这版分镜，开始执行`。收到用户明确批准后，执行 `python -B S/project_state.py P approve "上次提交返回的完整 revision" "批准这版分镜，开始执行"`。选择该选项记录其原文。自由文本必须是明确批准本版的表达，使用实际答复，含糊或无法识别就请用户点选，不能代填。脚本核对状态和版本，无法自行认证聊天消息的发件人。
- `python -B S/project_state.py P revise plan` 撤销审批以修改分镜或追加素材。将 `plan` 改成某一风格键会同时清除该风格及后续风格，改成 `script` 会重置文案分支和四项风格。更新简报、审片、确认文案和分镜后重新提交与审批。只允许通过脚本更新 `production-state.json`。

## Phase 5 制作和回读

每批复制、处理、渲染、建工程或修改时间轴**之前**运行 `python -B S/project_state.py P gate` 核对批准记录。禁止绕开失败直接调用其他工具。`python -B S/project_state.py P copy` 重新核对后只复制已选视频和文案原件，按内容摘要去重，同名异内容保留两份。配音、音乐和标识按主流程只复制选用文件。`gate` 不替代宿主权限，不会自动拦截从其他终端发出的命令。

单独定位问题可用下列只读命令，输出由脚本验证，不能按示例数值代填。

```text
python -B S/check_orientation.py 原片 底片 --scale-x 1 --scale-y 1
python -B S/check_duration.py 原片 底片 --speed 0.5
python -B S/check_alpha.py 动效.mov 1080 1920 --project P
python -B S/check_copy.py 确认版.txt 实际版.txt
```

获批并复制后，对每条偏暗 SDR 片执行 `python -B S/quality.py 全长输入文件 P/05_work/processed-footage/唯一编号 --grade`。先做必要的全长 Rec.709 还原。读取输出目录下的 `quality.json`。有偏暗镜头时输出全长 `lift.mov`，逐镜按帧启用轻量 hqdn3d（1.2/1/2/1.5）和不降低 Y′ 的 gamma 曲线。目标 110，gamma 上限 1.65，单像素曲线最多提 32 码值。亮镜不套曲线，全部正常时直接用原片。核对 `compare-*.png` 左原右新、after 指标、噪点、肤色和高光。仍暗或损害细节时保留备选，回选片补镜。只有视频风格明确选「电影感暗调」才可整体压暗。镜头下限仍生效。调色用可复验的全长文件，禁用无法核实的轨道二次压暗。

除用户明确要求，禁止启动 HyperFrames Studio。每次动效检查都在 `05_work/_inspect/motion/` 留关键帧并目视，V3 还须逐帧检查 Alpha，任一帧平均不透明度达到 95% 即拦截。独立 V2 例外在检查命令加 `--card`，并复核不透明画布、镜号、动效编号与批准时长。所有转场保持完整底图，不把左右遮罩收成竖条。分屏或纹理复杂的镜头优先硬切。跨轨叠化只允许 0.4–0.5 秒，按真实回读帧交叉检查。

`speed` 只指**写出底片时**的速度。全长原速、仅在时间轴变速时填 1。半帧容差只用于解释编码取整，不能据此截断。时长相等仍需核实首尾和加工命令。Alpha 检查会实际解码，需人工复核内容与边缘。逐字比较只忽略换行。

### 首次执行先绑定新工程

以下 `C` 指 `python -B S/chatcut.py P`。脚本只准备参数、记录并核对响应，由 Codex 使用本会话实际 MCP 工具。禁止手填回执。先 `gate`、`copy`，再按次序执行。

1. 首次执行时 `gate` 的 `chatcut` 为空。仅在确认尚未建工程时，先 `create_project` 新建指定名称、宽高和 fps 的本地空白工程，原始返回存入 `05_work/_inspect/chatcut-created.json`。后续操作始终传本次返回的 `projectId`，时间线操作另传 `timelineId`。用 `read_project` 核对项目与画布，存为同目录 `chatcut-empty.project.json`。用 `preview_timeline` 的 `timeline` 视图核对空轨，原始响应和请求分别存为 `chatcut-empty.json` 与 `chatcut-empty.request.json`。执行 `C bind --fps 确认帧率`。创建后未完成绑定就中断时，保留回执并核实，严禁重复新建。旧项目缺少绑定证据时停止核实。
2. 绑定后才能使用原生处理、导入、编辑工具。接续或返修按 `gate` 返回的 ID 重新核对。必要时只用 `target_project` 指向该工程。`get_active_project` 不指定操作目标。禁止列举其他草稿。记录稳定轨道 ID，轨道排序变化后复查，禁止只依赖 V1 等别名。
3. 每个本地文件单独运行 `C prepare "项目相对路径"`，将输出的 `push_asset` 对象原样用作 MCP 参数。默认 `skipTranscription: true`。若确需云端转写，先明确告知文件名、上传音频和用途，单独询问并硬停。只有用户对本文件明确选择「同意将本文件音频上传云端转写」后才可附加 `--cloud-consent "同意将本文件音频上传云端转写"`。此同意只用于该次导入，禁止替用户选择。保存实际响应至 `save_response` 指定的位置，同目录将实际请求存为同名 `.request.json`（替换后缀 `.json`），运行 `C register`，核对导入 ID 后才可处理下一份。中断时先检查待登记请求与本工程。只有核实未发出请求或明确失败且实际未导入，才能用 `C cancel-unimported --reason "已核实未导入的依据"` 记录原因并释放待登记项。超时、结果不明或已有成功回执时禁止撤销和重发。
4. 用 `edit_track` 管轨，用 `edit_item` 放置片段，字幕用 `read_captions` 与 `edit_captions`。完成后重新回读全部时间线。用 `inspect_item` 按真实 ID 核实起止帧、源入点、变速及动效，检查工程层级与片段对应关系。

### Desktop 0.12.31 实测回读格式

在 Windows 本机用一个空白工程、竖屏彩条、透明 MOV、正弦音和一句 SRT 字幕验证。颠倒轨道层级或缩短底片时验收失败，恢复后通过。未验证内置曲库、复杂特效、其他版本或剪映实际导出。字段或格式无法识别、分页未完成时保留原始数据并停止，禁止按清单填补。

保留每次 MCP 的完整响应对象，包括 `content` 和实际存在的 `structuredContent`。在同目录保存对应的 `*.request.json`，对象格式为 `{"tool":"工具短名","args":{}}`，其中 `args` 必须是实际调用参数。响应可能含本机路径或编辑凭据，原件只在本机项目留存，不得提交仓库或分享未脱敏原件。

| 工具 | 对应本机回读和核对方式 |
| --- | --- |
| `create_project` | 第一段 `content[0].text` 为 JSON 字符串，读取 `projectId`、`timelineId` 和画布。后续文本不是 JSON。 |
| `read_project` | 第一段 JSON 的 `project.projectId` 和 `activeTimeline.id` 必须与建工程回执一致。核对帧率、画布、轨道数和时长。 |
| `push_asset` | 每次仅导入一份文件，核对 `results[0].assetId`、`sourcePath`、成功计数及请求中的转写开关。 |
| `edit_item` | 保存 `adds[].id`、`trackId`、`startFrame`、`durationFrames`。音频新增回执可能没有素材 ID，使用对应的真实导入回执。 |
| `preview_timeline` | 只传本期 ID 与 `views:["timeline"]`，必要时增加 `limit` 以一次读全。首段为文本，核对时间线 ID、全长范围、条目数、轨道 `order` 和片段半开区间。跳过 `gap`。 |
| `inspect_item` | 传 `itemIds`，每批至多 10 个。按单独一行 `---` 分隔多份 JSON。核对 `timeline.id`、`track.id`、`item.id`、素材、入点和时长。短 ID 按 UUID 去连字符后的前十位核对，冲突时停下。 |
| `read_captions` | 核对未过滤的全量可见字幕，检查 `timelineId`、`page` 和 `cards[].text`。有 `displayText` 时核对显示文字。工程 ID 从请求和项目回读交叉确认。 |

最终回读在 `05_work/_inspect/` 下保存。分别以 `readback.json`、`readback.project.json`、`readback.items.json`、`captions.json` 存放时间线、工程、片段详情和字幕响应。片段详情第二批起使用 `readback.items-2.json`、`readback.items-3.json` 等。每次都保留同名请求，如 `readback.items.request.json`。片段检查须完整覆盖当前时间线，禁止混用不同版本的回执。

在 `05_work/_inspect/` 放入本次工程完整合成预览（可静音，与工程同尺寸、同恒定帧率，首帧对齐，终点为最后一个画面帧）。缺少实际预览就不能验收。检查文件来源及与当前版本的一致性。脚本不能证明导出来源。逐帧扫描四边各 8%，纯黑单边或成对近黑平坦色带报错，需要检查是否误报暗背景。逐镜检查合成亮度和选中区间底片调色前后亮度，编码波动容差 0.5，下限 100 不打折。逐帧抽查重影与 V3 内容，算法不能识别所有已烘焙的叠化。核实 `qa-edit.json` 的 composite、v1.grade 和 motion_frames。

时间线原始响应保存为 `05_work/_inspect/readback.json`。将批准的计划、创建与导入回执、实际排轨记录及渲染输入整理为 `05_work/qa-input.json`，与回读独立对比。不要直接照抄回读作为预期。下例只说明清单格式，编号、帧数、路径及内容均须替换。

```json
{
  "revision": "批准版本的完整摘要",
  "project_id": "本期工程ID",
  "timeline_id": "本期时间线ID",
  "new_empty": true,
  "readback": "05_work/_inspect/readback.json",
  "canvas": [1080, 1920],
  "composite": "05_work/_inspect/composite.mp4",
  "v1": [
    {"shot":"01","id":"clip-0001","track":"V1","track_id":"底片轨ID","item_id":"片段ID","asset_id":"底片导入ID","start_frame":0,"duration_frames":300,"file":"03_footage/原片.mp4","speed":1,"scaleX":1,"scaleY":1,"transition":"cut"}
  ],
  "hf": [
    {"id":"HF-END","track":"V3","track_id":"动效轨ID","item_id":"动效片段ID","asset_id":"动效导入ID","start_frame":180,"duration_frames":120,"file":"05_work/hyperframes-assets/hf-end.mov","text":"实际落版文字"}
  ],
  "caption_readback": "05_work/_inspect/captions.json",
  "captions": ["回读字幕第一段","第二段"],
  "audio": [
    {"track":"A1","track_id":"配音轨ID","item_id":"配音片段ID","asset_id":"配音导入ID","start_frame":0,"duration_frames":180,"file":"02_voiceover/录音.wav"},
    {"track":"A2","track_id":"音乐轨ID","item_id":"音乐片段ID","asset_id":"音乐导入ID","start_frame":0,"duration_frames":300,"file":"04_audio_bgm/本期音乐.mp3"}
  ],
  "review": {}
}
```

- 每个实际片段一项。V1 的 `shot` 对应批准的镜号，`id` 对应审片编号。帧数按建工程帧率计算。缩放动画另附 `scale_keyframes` 数组，例如 `[{"x":1,"y":1},{"x":1.04,"y":1.04}]`。入点只允许 `"cut"`（含首镜）或 `{"type":"opacity","from":"V1","to":"V1b","overlap":0.5,"opacity":[0,100]}`。跨轨叠化同时目视核查轨道与曲线。
- V2 独立整屏卡须填 `"full_card":true` 和对应镜号 `shot`。V3 必须是独立透明 MOV。纯画面无字幕时用空数组。内置音乐在顶层设 `"chatcut_bgm":true`，对应 A2 项设 `"builtin":true`，省略本地文件路径，仍须提供实际素材及片段标识。动效与封面文字必须从实际渲染输入提取并看图核对。
- `review` 的每项记录须明确填写 `passed`（只有实查通过才能填 `true`），并包含实际检查对象 `object`、具体复核结论 `result` 和 `evidence`。证据可用项目内证据文件及其 SHA-256，也可用原始时间线 JSON 的字段指针及该回读文件的 SHA-256。禁止只填布尔值、占位文字或无关证据。按实际文件计算摘要，不得代填。脚本无法代替人工判断证据内容与检查事项是否相符。

```json
{
  "glyphs": {"passed":true,"object":"片尾逐字检查的画面与位置","result":"填写实际观察结果","evidence":{"file":"05_work/_inspect/end.png","sha256":"该图实际摘要"}},
  "transition_readback": {"passed":true,"object":"实际轨道和片段","result":"填写实际转场核对结果","evidence":{"readback":"/content/0/text","sha256":"readback.json 实际摘要"}}
}
```

- 需逐项完成 `new_project_and_tracks`（新工程、轨道与完整时长）、`visual_match`（逐句画面匹配）、`color_shake_speed`（恢复、调色、防抖及慢放）、`audio`（音乐、配音与混音）、`transition_readback`（逐处转场）、`independent_motion`（底片与动效独立）、`glyphs`（字幕、动效、零缺字）。原始响应真实性、画面效果和内容匹配须实际查看。必要时查看关键帧与导出工程。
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
