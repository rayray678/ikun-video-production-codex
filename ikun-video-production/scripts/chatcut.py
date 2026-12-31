"""Prepare MCP arguments and bind captures. No project calls are issued by this script.

Wire mapping is PROVISIONAL (待真机验证). Tool definitions describe the identifiers
and frame units, not the exact response envelopes. Accept only the shapes below.
"""
import argparse
from pathlib import Path
import uuid

from common import STATE, WORK, cli, digest, local, nonempty, number, read_json, require, write

INSPECT = WORK + "/_inspect/"
CREATED = INSPECT + "chatcut-created.json"
EMPTY = INSPECT + "chatcut-empty.json"
CONSENT = "同意将本文件音频上传云端转写"


def captured(root, rel):
    path = local(root, rel)
    require(path.is_relative_to(local(root, WORK + "/_inspect")) and path.suffix == ".json",
            "请保留本工程 _inspect 下的原始 JSON 回读")
    data = read_json(path)
    require(isinstance(data, dict), "回读外层格式待真机验证，请保留原文并停止")
    check_errors(data)
    return data


def check_errors(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = k.lower().replace("_", "")
            require(not (key in ("error", "errors", "iserror") and v)
                    and not (key in ("success", "ok") and v is False)
                    and not (key == "status" and str(v).lower() in ("failed", "error", "timeout")),
                    "MCP 回读失败、超时或包含错误")
            check_errors(v)
    elif isinstance(obj, list):
        for value in obj:
            check_errors(value)


def identity(data):
    require(all(nonempty(data.get(k)) for k in ("projectId", "timelineId")),
            "缺少 projectId 或 timelineId，返回结构待真机验证")
    return {k: data[k] for k in ("projectId", "timelineId")}


def scope(row, bound):
    for key, value in identity(bound).items():
        require(row.get(key, value) == value, "工程或时间线身份不一致")


def tracks(raw, bound):
    require(identity(raw) == identity(bound), "不是本期工程和时间线")
    require(isinstance(raw.get("tracks"), list), "tracks 返回结构待真机验证")
    require(not raw.get("page", {}).get("nextOffset"), "时间线仍有后续分页")
    require(not any(raw.get(k) for k in ("nextOffset", "nextCursor", "hasMore", "truncated",
                                         "items", "clips", "segments")),
            "时间线明细不全或结构待真机验证，禁止跳过分页或顶层片段")
    seen = set()
    for track in raw["tracks"]:
        require(isinstance(track, dict), "轨道返回结构待真机验证")
        scope(track, bound)
        tid = track.get("id")
        require(nonempty(tid) and tid not in seen and track.get("type") in ("video", "audio"),
                "轨道标识重复或轨道类型待真机验证")
        seen.add(tid)
        require(isinstance(track.get("items"), list) and not any(track.get(k) for k in
                ("clips", "segments", "nextOffset", "hasMore", "truncated")), "轨道片段结构待真机验证")
        yield track


def bind(root, state, fps):
    require("chatcut" not in state, "已绑定本期工程，禁止重新创建或切换目标")
    require(state.get("copies"), "先复制已批准的素材")
    target = identity(captured(root, CREATED))
    empty = captured(root, EMPTY)
    require(not any(t["items"] for t in tracks(empty, target)), "新建工程时间线不为空")
    state["chatcut"] = dict(**target, fps=number(fps, "建工程帧率"), assets={},
                            captures={p: digest(local(root, p)) for p in (CREATED, EMPTY)})
    write(local(root, STATE), state)
    return {"ok": True, **target}


def binding(root, state):
    require("chatcut" in state, "先绑定本次新建空白工程及时间线")
    bound = state["chatcut"]
    require(identity(bound) == identity(captured(root, CREATED)), "建工程身份已变化")
    require(set(bound["captures"]) == {CREATED, EMPTY} and all(
        digest(local(root, p)) == h for p, h in bound["captures"].items()), "建工程或空轨回读已变化")
    return bound


def prepare(root, state, file, cloud_consent=None):
    bound = binding(root, state)
    require(not bound.get("pending"),
            "上一份导入尚未登记，请先核实实际回执，禁止重复导入")
    path = local(root, file)
    require(path.is_file() and path.stat().st_size > 0, "导入文件不存在或为空")
    require(any(path.is_relative_to(local(root, d)) for d in (
        "03_footage", "02_voiceover", "04_audio_bgm", WORK + "/processed-footage",
        WORK + "/hyperframes-assets")), "仅可导入已选用的工作区媒体")
    require(cloud_consent is None or cloud_consent == CONSENT,
            "云端转写须先逐文件说明上传用途并取得用户明确同意")
    if path.is_relative_to(local(root, "03_footage")):
        require(any(path == local(root, rel) for rel in state["copies"].values()),
                "原片未在本版已批准的复制清单中")
    request = dict(projectId=bound["projectId"], filePath=str(path),
                   skipTranscription=cloud_consent is None)
    key = uuid.uuid4().hex
    bound["pending"] = dict(file=path.relative_to(Path(root).resolve()).as_posix(),
                            sha256=digest(path), consent=cloud_consent,
                            revision=state["submitted"], response=INSPECT + "push-" + key + ".json")
    write(local(root, STATE), state)
    return {"ok": True, "push_asset": request, "save_response": bound["pending"]["response"]}


def register(root, state):
    bound = binding(root, state)
    entry = bound.get("pending")
    require(entry and entry["revision"] == state["submitted"], "无本版待登记的导入请求")
    require(digest(local(root, entry["file"])) == entry["sha256"], "请求导入的文件已变化")
    response = captured(root, entry["response"])
    scope(response, bound)
    aid = response.get("assetId")
    require(nonempty(aid), "push_asset 的 assetId 返回结构待真机验证")
    entry["response_hash"] = digest(local(root, entry["response"]))
    previous = bound["assets"].get(aid)
    require(not previous or (previous["file"], previous["sha256"]) == (entry["file"], entry["sha256"]),
            "导入素材 ID 对应了其他文件")
    bound["assets"][aid] = bound.pop("pending")
    write(local(root, STATE), state)
    return {"ok": True, "assetId": aid, **identity(bound)}


def cancel_unimported(root, state, reason):
    """Local bookkeeping only. A timeout or an unknown response cannot prove failure."""
    bound = binding(root, state)
    entry = bound.get("pending")
    require(entry and nonempty(reason), "请先核实未导入并说明原因")
    path = local(root, entry["response"])
    if path.exists():
        raw = read_json(path)
        require(isinstance(raw, dict) and raw.get("isError") is True and not raw.get("assetId")
                and str(raw.get("status", "")).lower() != "timeout",
                "有成功或无法确认的回执，禁止撤销")
        scope(raw, bound)
    bound.setdefault("unimported", []).append(dict(bound.pop("pending"), reason=reason))
    write(local(root, STATE), state)
    return {"ok": True, "cancelled": entry["file"]}


def main():
    from project_state import gate
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    cmd = parser.add_subparsers(dest="action", required=True)
    cmd.add_parser("bind").add_argument("--fps", type=float, required=True)
    prep = cmd.add_parser("prepare")
    prep.add_argument("file")
    prep.add_argument("--cloud-consent")
    cmd.add_parser("register")
    cmd.add_parser("cancel-unimported").add_argument("--reason", required=True)
    args = parser.parse_args()
    state = gate(args.project)
    if args.action == "bind":
        return bind(args.project, state, args.fps)
    if args.action == "prepare":
        return prepare(args.project, state, args.file, args.cloud_consent)
    if args.action == "cancel-unimported":
        return cancel_unimported(args.project, state, args.reason)
    return register(args.project, state)


if __name__ == "__main__":
    cli(main)
