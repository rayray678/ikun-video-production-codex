"""Compare the Desktop timeline and item captures with import receipts and approved shots."""
from decimal import Decimal
import re

import chatcut
import desktop
import storyboard
from common import PLAN, digest, local, nonempty, read_json, require


def frames(row, start, length):
    a, n = row.get(start), row.get(length)
    require(type(a) is int and a >= 0 and type(n) is int and n > 0,
            "入点或时长缺失，帧数须为整数且时长为正")
    return a, n


def validate_readback(raw, bound, canvas=None, evidence=None):
    data = read_json(raw)
    chatcut.check_errors(data)
    require(isinstance(data, dict) and isinstance(bound, dict), "请提供绑定的工程与时间线")
    require("content" in data, "仅接受 MCP 原始时间线回读")
    data, files = desktop.read_timeline(raw, data, chatcut.identity(bound), bound["fps"], canvas, bound["assets"])
    if evidence is not None:
        evidence.extend(files)
    placed, orders = {}, {}
    for track in chatcut.tracks(data, bound):
        if track["type"] == "video":
            order = track.get("order")
            require(type(order) is int and order >= 0 and order not in orders.values(),
                    "视频轨道层级缺失或重复")
            orders[track["id"]] = order
        for item in track["items"]:
            require(isinstance(item, dict), "片段返回结构无效")
            chatcut.scope(item, bound)
            iid, aid = item.get("id"), item.get("assetId")
            require(nonempty(iid) and iid not in placed and nonempty(aid),
                    "缺少片段或素材 ID、ID 重复")
            tid = track["id"]
            require(item.get("trackId", tid) == tid, "片段所属轨道矛盾")
            placed[iid] = (track["type"], tid, aid, *frames(item, "startFrame", "durationFrames"))
    require(placed, "时间线没有实际片段明细")
    return placed, orders


def verify_asset(root, bound, item):
    record = bound["assets"].get(item["asset_id"])
    require(record and record["file"] == item["file"] and
            digest(local(root, item["file"])) == record["sha256"], "素材与 push_asset 导入记录不符")
    require(digest(local(root, record["response"])) == record["response_hash"] and
            chatcut.imported_asset(root, bound, record) == item["asset_id"],
            "素材导入回执缺失或已变化")


def verify(root, state, data, raw, used, fingerprints=None):
    bound = chatcut.binding(root, state)
    require(not bound.get("pending"), "存在未登记的导入回执")
    require(data["project_id"] == bound["projectId"] and data["timeline_id"] == bound["timelineId"],
            "验收目标不是本次新建工程及时间线")
    evidence = []
    placed, orders = validate_readback(raw, bound, data["canvas"], evidence)
    claims = [item for group in ("v1", "hf", "audio") for item in data[group]]
    for key in ("track_id", "item_id", "asset_id"):
        desktop.index_ids(row[key] for row in claims)
    shots = storyboard.parse(local(root, PLAN).read_text(encoding="utf-8-sig"), used.values())
    expected = {(shot, key) for shot, (_, _, keys) in shots.items() for key in keys}
    cards = {shot for shot, (_, _, keys) in shots.items() if not keys}
    fps = Decimal(str(bound["fps"]))
    roles, ids, seen, bgm = {}, {}, set(), False
    for group, pattern in (("v1", "V1[a-z]?"), ("hf", "V[23]"), ("audio", "A[12]")):
        for item in data[group]:
            role, tid, iid = item["track"], item["track_id"], item["item_id"]
            tid, iid = desktop.short(tid), desktop.short(iid)
            require(re.fullmatch(pattern, role) and nonempty(tid) and nonempty(iid), "轨道角色或片段 ID 错误")
            require(ids.setdefault(tid, role) == role and roles.setdefault(role, tid) == tid,
                    "轨道角色与实际轨道 ID 不一致")
            kind = "audio" if group == "audio" else "video"
            start, length = frames(item, "start_frame", "duration_frames")
            aid = item["asset_id"]
            if item.get("builtin") is True:
                aid = desktop.short(aid)
            actual = placed.pop(iid, None)
            require(actual, f"{iid} 回读片段缺失或重复")
            for field, expected_value, observed in zip(
                    ("轨道类型", "轨道 ID", "素材 ID", "起点帧", "时长帧数"),
                    (kind, tid, aid, start, length), actual):
                require(expected_value == observed,
                        f"{iid} {field}不符，预期 {expected_value}，实测 {observed}")
            if group == "audio" and item.get("builtin") is True:
                require(role == "A2" and data.get("chatcut_bgm") is True and not item.get("file"),
                        "内置音乐须有实际 A2 回读")
                bgm = True
            else:
                verify_asset(root, bound, item)
            if role == "V2":
                require(item.get("shot") in cards and length <= 2*fps, "未批准整屏或时长超过 2 秒")
                row = next(r for r in storyboard.shot_rows(local(root, PLAN).read_text("utf-8-sig"))
                           if r[0] == item["shot"])
                require(item["id"] in re.split(r"[\s，,、]+", row[7]), "整屏编号与批准分镜不符")
            if group == "v1" or role == "V2":
                shot = item["shot"]
                if group == "v1":
                    pair = (shot, item["id"])
                    require(pair in expected and pair not in seen, "分镜与实际 V1 片段不一致")
                    seen.add(pair)
                else:
                    cards.remove(shot)
                a, b, _ = shots[shot]
                require(abs(a * fps - start) <= Decimal("0.5") and
                        abs(b * fps - (start + length)) <= Decimal("0.5"),
                        f"{shot} 回读起止帧与批准分镜不符")
            if group == "audio" and role == "A2" and item.get("file", "").startswith("04_audio_bgm/"):
                bgm = True
    require(not placed and seen == expected and not cards, "回读有未核对片段或缺少批准的镜头")
    layers = [(int(role[1]), orders[tid]) for role, tid in roles.items() if role.startswith("V")]
    require(all(a < b for x, a in layers for y, b in layers if x < y),
            "实际层级不符，必须保持 V1 在下、V2 独立、V3 在上")
    require(bgm, "未回读到实际背景音乐")
    project = desktop.payload(read_json(raw.with_suffix(".project.json")))
    require(not project["activeTimeline"].get("captionsPresent") or data["captions"],
            "工程存在字幕，缺少实际字幕回读")
    if data["captions"]:
        path = local(root, data["caption_readback"])
        response = chatcut.captured(root, data["caption_readback"])
        texts = desktop.caption_text(path, response, chatcut.identity(bound))
        require(texts == data["captions"], "字幕清单与实际显示文字不符")
        evidence.append(path.with_suffix(".request.json"))
    if fingerprints is not None:
        for path in evidence:
            fingerprints[path.name] = digest(path)
    return {"timeline_id": bound["timelineId"], "track_ids": roles, "fps": bound["fps"]}
