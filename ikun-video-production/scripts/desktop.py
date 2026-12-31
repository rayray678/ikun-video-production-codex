"""ChatCut Desktop MCP captures. Parse the original response, never the expected edit."""
import json
import re

from common import nonempty, read_json, require


def blocks(raw):
    require(isinstance(raw, dict) and not raw.get("isError") and not raw.get("error")
            and raw.get("ok") is not False and raw.get("success") is not False,
            "MCP 调用失败")
    texts = [block["text"] for block in raw.get("content", []) if block.get("type") == "text"]
    require(texts and all(isinstance(text, str) and text.strip() for text in texts), "缺少 MCP 原始文本块")
    return texts


def payload(raw):
    """The first block can be JSON even when later blocks contain client hints."""
    body = json.loads(blocks(raw)[0])
    require(isinstance(body, dict) and not body.get("error") and not body.get("isError"),
            "MCP 响应正文不是成功的 JSON 对象")
    if "structuredContent" in raw:
        require(raw["structuredContent"] == body, "结构化响应与文本不符")
    return body


def creation(raw):
    value = payload(raw)
    require(value.get("status") == "project-created" and value.get("surface") == "chatcut-desktop",
            "缺少新建本地工程回执")
    return value


def request(path, tool, target):
    record = read_json(path.with_suffix(".request.json"))
    args = record["args"]
    require(record["tool"] == tool and all(args.get(k) == v for k, v in target.items()),
            f"{tool} 原始请求的工程或时间线身份不符")
    return args


HEADER = re.compile(r'Timeline ".*" ([\w-]+) \| (\d+)x(\d+) ([\d.]+)fps \| (\d+)f \([^)]*\) \| range \[(\d+),(\d+)\)')
COUNTS = re.compile(r"^Tracks (\d+) \| showing (\d+) of (\d+) entries;", re.M)


def preview(path, raw, target, fps, canvas):
    """preview_timeline omits projectId. Require the matching read_project capture."""
    args = request(path, "preview_timeline", target)
    require(args.get("views", ["timeline"]) == ["timeline"] and not any(
            k in args for k in ("tracks", "itemIds", "fromFrame", "toFrame")) and not args.get("offset"),
            "需要未过滤的完整时间线视图")
    project = payload(read_json(path.with_suffix(".project.json")))
    active = project["activeTimeline"]
    require(project["project"]["projectId"] == target["projectId"] and
            active["id"] == target["timelineId"], "工程回读目标不符")
    views = blocks(raw)
    require(len(views) == 1, "需要独立的完整 timeline 视图")
    text = views[0]
    head = HEADER.fullmatch(text.splitlines()[0])
    counts = COUNTS.findall(text)
    require(head and len(counts) == 1, "无法识别时间线标题或片段计数")
    tid, width, height, rate, length, left, right = head.groups()
    require(tid == target["timelineId"] and float(rate) == active["frameRate"] == fps and
            [int(width), int(height)] == [active["compositionWidth"], active["compositionHeight"]] == canvas,
            "回读工程、帧率或画布不一致")
    require(int(left) == 0 and int(length) == int(right) == active["durationFrames"],
            "回读不是完整时间范围")
    ntracks, shown, total = map(int, counts[0])
    require(ntracks == active["trackCount"] and shown == total, "回读轨道不符或分页不完整")
    return text, ntracks, total, int(length)


def empty_timeline(path, raw, created, target, fps):
    canvas = [created["compositionWidth"], created["compositionHeight"]]
    text, count, total, frames = preview(path, raw, target, fps, canvas)
    timeline_rows(text, count, total, frames)
    require(total == frames == 0, "新建工程时间线不为空")
    return [path.with_suffix(s) for s in (".request.json", ".project.json")]


# Desktop reports stable IDs as ten hex digits in both timeline and item summaries.
# Normalize only documented short IDs or full UUIDs. Reject collisions before matching.
def short(value):
    require(nonempty(value) and re.fullmatch(
        r"(?:[0-9a-f]{10}|[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})", value, re.I),
        "无效的 ChatCut 标识")
    return value.replace("-", "")[:10].lower()


def index_ids(values):
    by_prefix = {}
    for value in values:
        key = short(value)
        require(by_prefix.setdefault(key, value) == value, "短 ID 冲突，请核对完整标识")
    return by_prefix


TRACK = re.compile(r"([VA]\d+) ([0-9a-f]{10}) (video|audio) order=(\d+)(?: .*)?")
ENTRY = re.compile(r"\s+\[(\d+),(\d+)\) (.*)")
MEDIA = re.compile(r'(video|image|audio) ([0-9a-f]{10}) placed ".*" asset ([0-9a-f]{10})(?: src .*)?')


def timeline_rows(text, ntracks, total, duration):
    tracks, seen, count = [], set(), 0
    for line in text.splitlines():
        head = TRACK.fullmatch(line)
        entry = ENTRY.fullmatch(line)
        if head:
            alias, tid, kind, order = head.groups()
            require((alias.startswith("V")) == (kind == "video"), "轨道类型与别名不符")
            tracks.append(dict(id=tid, type=kind, order=int(order), items=[]))
        elif entry:
            count += 1
            start, end, body = entry.groups()
            a, b = int(start), int(end)
            require(tracks and 0 <= a < b <= duration, "轨道区间缺失或越界")
            if body == "gap":
                continue
            match = MEDIA.fullmatch(body)
            require(match, "未识别的时间线条目，请保留原始响应")
            kind, iid, aid = match.groups()
            track = tracks[-1]
            require(iid not in seen and (kind == "audio") == (track["type"] == "audio"),
                    "片段 ID 重复或媒体轨道不符")
            seen.add(iid)
            track["items"].append(dict(id=iid, assetId=aid, startFrame=a, durationFrames=b-a,
                                       trackId=track["id"], type=kind))
    require(len(tracks) == ntracks and count == total, "未读全时间线轨道或条目")
    return tracks


def inspect(path, target, fps, tracks):
    remaining = {i["id"]: i for t in tracks for i in t["items"]}
    files = []
    batch = 1
    while remaining:
        ext = ".items" if batch == 1 else f".items-{batch}"
        source = path.with_suffix(ext + ".json")
        args = request(source, "inspect_item", target)
        requested = index_ids(args["itemIds"])
        require(0 < len(requested) == len(args["itemIds"]) <= 10 and requested.keys() <= remaining.keys(),
                "inspect_item 检查对象缺失、重复或不在时间线上")
        for text in blocks(read_json(source)):
            for part in re.split(r"\r?\n---\r?\n", text):
                detail = json.loads(part)
                item = detail["item"]
                iid = item["id"]
                require(iid in requested and iid in remaining, "inspect_item 与回读片段不对应")
                expected = remaining.pop(iid)
                require(detail["timeline"]["id"] == short(target["timelineId"]) and
                        detail["timeline"]["frameRate"] == fps and
                        detail["track"]["id"] == expected["trackId"] and
                        detail["asset"]["id"] == expected["assetId"] and
                        item.get("enabled") is True and
                        all(item[k] == expected[k] for k in ("type", "assetId", "startFrame", "durationFrames")),
                        f"{iid} 片段详情与时间线、轨道、素材或时长不符")
        require(not requested.keys() & remaining.keys(), "未读全 inspect_item 详情")
        files.extend([source, source.with_suffix(".request.json")])
        batch += 1
    return files


def read_timeline(path, raw, target, fps, canvas, assets):
    text, ntracks, total, duration = preview(path, raw, target, fps, canvas)
    tracks = timeline_rows(text, ntracks, total, duration)
    extra = [path.with_suffix(".request.json"), path.with_suffix(".project.json")]
    extra.extend(inspect(path, target, fps, tracks))
    imported = index_ids(assets)
    for track in tracks:
        for item in track["items"]:
            # Built-in audio may not have a local import receipt.
            aid = item["assetId"]
            item["assetId"] = imported.get(aid, aid)
    return dict(**target, tracks=tracks), extra


def caption_text(path, response, target):
    args = request(path, "read_captions", target)
    require(set(args) <= {"projectId", "timelineId", "limit", "words"}, "禁止过滤字幕回读")
    value = payload(response)
    page = value["page"]
    require(value["timelineId"] == target["timelineId"] and
            value.get("projectId", target["projectId"]) == target["projectId"] and
            value["captions"]["visible"] is True and not page["hasMore"] and
            not page.get("nextOffset") and page["offset"] == 0 and
            page["returned"] == page["total"] == len(value["cards"]),
            "字幕目标错误、不可见或分页未完成")
    visible = {t["id"] for t in value["captions"]["tracks"] if t["visible"] is True}
    texts = []
    for card in value["cards"]:
        require(not card["hidden"] and card["trackId"] in visible, "字幕卡或字幕轨已隐藏")
        texts.append(card["displayText"] if "displayText" in card else card["text"])
    return texts
