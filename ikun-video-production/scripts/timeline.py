"""Compare raw timeline evidence with the bound project, import receipts and approved shots.

待真机验证: track/item nesting, built-in audio identifiers and caption envelopes are
provisional. Never infer missing values from qa-input or the storyboard.
"""
from decimal import Decimal
import re

import chatcut
import storyboard
from common import PLAN, digest, local, nonempty, read_json, require


def frames(row, start, length):
    a, n = row.get(start), row.get(length)
    require(type(a) is int and a >= 0 and type(n) is int and n > 0,
            "入点或时长缺失，帧数须为整数且时长为正")
    return a, n


def validate_readback(raw, bound):
    data = read_json(raw)
    chatcut.check_errors(data)
    require(isinstance(data, dict) and isinstance(bound, dict), "请提供绑定的工程与时间线")
    placed, orders = {}, {}
    for track in chatcut.tracks(data, bound):
        if track["type"] == "video":
            order = track.get("order")
            require(type(order) is int and order >= 0 and order not in orders.values(),
                    "视频轨道层级缺失或重复，order 待真机验证")
            orders[track["id"]] = order
        for item in track["items"]:
            require(isinstance(item, dict), "片段返回结构待真机验证")
            chatcut.scope(item, bound)
            iid, aid = item.get("id"), item.get("assetId")
            require(nonempty(iid) and iid not in placed and nonempty(aid),
                    "缺少片段或素材 ID、ID 重复，字段待真机验证")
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
            chatcut.captured(root, record["response"]).get("assetId") == item["asset_id"],
            "素材导入回执缺失或已变化")


def verify(root, state, data, raw, used):
    bound = chatcut.binding(root, state)
    require(not bound.get("pending"), "存在未登记的导入回执")
    require(data["project_id"] == bound["projectId"] and data["timeline_id"] == bound["timelineId"],
            "验收目标不是本次新建工程及时间线")
    placed, orders = validate_readback(raw, bound)
    shots = storyboard.parse(local(root, PLAN).read_text(encoding="utf-8-sig"), used.values())
    expected = {(shot, key) for shot, (_, _, keys) in shots.items() for key in keys}
    cards = {shot for shot, (_, _, keys) in shots.items() if not keys}
    fps = Decimal(str(bound["fps"]))
    roles, ids, seen, bgm = {}, {}, set(), False
    for group, pattern in (("v1", "V1[a-z]?"), ("hf", "V[23]"), ("audio", "A[12]")):
        for item in data[group]:
            role, tid, iid = item["track"], item["track_id"], item["item_id"]
            require(re.fullmatch(pattern, role) and nonempty(tid) and nonempty(iid), "轨道角色或片段 ID 错误")
            require(ids.setdefault(tid, role) == role and roles.setdefault(role, tid) == tid,
                    "轨道角色与实际轨道 ID 不一致")
            kind = "audio" if group == "audio" else "video"
            start, length = frames(item, "start_frame", "duration_frames")
            require(placed.pop(iid, None) == (kind, tid, item["asset_id"], start, length),
                    f"{iid} 回读轨道、素材、起点或时长与清单不符，或片段重复")
            if group == "audio" and item.get("builtin") is True:
                require(role == "A2" and data.get("chatcut_bgm") is True and not item.get("file"),
                        "内置音乐须有实际 A2 回读")
                bgm = True
            else:
                verify_asset(root, bound, item)
            if group == "v1" or (group == "hf" and role == "V2" and item.get("shot") in cards):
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
    if data["captions"]:
        response = chatcut.captured(root, data["caption_readback"])
        require(chatcut.identity(response) == chatcut.identity(bound), "字幕回读目标不符")
        require(not response.get("nextOffset") and not response.get("page", {}).get("nextOffset")
                and isinstance(response.get("cards"), list), "字幕分页未完成或结构待真机验证")
        require([card["displayText"] for card in response["cards"]] == data["captions"],
                "字幕清单与实际显示文字不符")
    return {"timeline_id": bound["timelineId"], "track_ids": roles, "fps": bound["fps"]}
