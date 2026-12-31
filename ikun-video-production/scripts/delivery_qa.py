"""Audit local files and raw MCP responses for the current ChatCut project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import check_alpha
import check_copy
import check_duration
import check_orientation
import timeline
import selection
import storyboard
import quality
import picture_qa
from common import (WORK, REVIEW, PLAN, cli, digest, invalidate, local, nonempty, number, probe, read_json,
                    require, run, write)
from project_state import gate, reviewed

COVERS = {"cover-portrait-9x16.png": (1080, 1920), "cover-landscape-16x9.png": (1920, 1080)}
BANNED = "最 第一 唯一 绝对 顶级 极致 顶配 天花板 100% 国家级 世界级 全网最低 史无前例 绝无仅有 永久 首选".split()
INPUT = WORK + "/qa-input.json"


def exact(expected, actual, label):
    result = check_copy.check(expected, actual)
    require(result["ok"], f"{label} 逐字差异 {result['changes'][:8]}")
    return result["characters"]


def media_file(root, rel, allowed):
    path = local(root, rel)
    require(path.is_file() and path.stat().st_size and
            any(path.is_relative_to(local(root, d)) for d in allowed), f"路径或文件无效 {rel}")
    return path


def transition(item):
    if item == "cut":
        return
    require(isinstance(item, dict) and item["type"] == "opacity" and
            item["from"] != item["to"] and all(re.fullmatch("V1[a-z]?", item[k]) for k in ("from", "to"))
            and 0.4 <= number(item["overlap"], "跨轨重叠") <= 0.5
            and item["opacity"] == [0, 100], "只允许硬切或跨轨 0.4–0.5s 不透明度淡入")


def review_complete(root, data, note):
    """Verify the referenced evidence exists. Artistic judgment remains human."""
    if not isinstance(note, dict) or note.get("passed") is not True:
        return False
    for field in ("object", "result"):
        text = note.get(field)
        if not nonempty(text) or len(text.strip()) < 2 or text.strip().casefold() in (
                "true", "false", "ok", "yes", "通过", "占位", "示例", "测试", "无异常", "未通过", "失败"):
            return False
    ref = note.get("evidence")
    if not isinstance(ref, dict) or ("file" in ref) == ("readback" in ref):
        return False
    try:
        if "file" in ref:
            path = media_file(root, ref["file"], [WORK + "/_inspect", WORK + "/covers",
                              WORK + "/processed-footage", WORK + "/hyperframes-assets",
                              "01_script", "02_voiceover", "03_footage", "04_audio_bgm"])
            return path.suffix.lower() in (
                ".png", ".jpg", ".jpeg", ".webp", ".mov", ".mp4", ".wav", ".mp3", ".m4a",
                ".txt", ".md", ".json", ".log", ".srt") and digest(path) == ref["sha256"]
        path = media_file(root, data["readback"], [WORK + "/_inspect"])
        pointer = ref["readback"]
        if digest(path) != ref["sha256"] or not isinstance(pointer, str) or pointer != "/content/0/text":
            return False
        blocks = read_json(path)["content"]
        return blocks[0]["type"] == "text" and nonempty(blocks[0]["text"])
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def verify_edit(root, state, data, results):
    require(data["revision"] == state["submitted"], "验收清单对应的分镜版本过期")
    project_id = data["project_id"]
    require(nonempty(project_id) and data["new_empty"] is True, "未核实本次新建的空白工程")
    raw = media_file(root, data["readback"], [WORK + "/_inspect"])
    width, height = data["canvas"]
    require((width, height) in COVERS.values(), "项目分辨率无效")
    results["readback_hash"] = digest(raw)
    results["project_id"] = project_id
    stamped = {k: v for k, v in data.items() if k not in ("covers", "review")}
    fingerprints = {data["readback"]: results["readback_hash"]}
    used = {rec["id"]: rec for rec in reviewed(root, state["copies"])}
    results.update(timeline.verify(root, state, data, raw, used, fingerprints))
    if data["captions"]:
        cap = data["caption_readback"]
        fingerprints[cap] = digest(local(root, cap))
    c = quality.config()
    picks = selection.chosen(root, state, read_json(local(root, REVIEW)),
                             read_json(local(root, selection.RESULT)))
    rows = {r[0]: r for r in storyboard.shot_rows(local(root, PLAN).read_text("utf-8-sig"))}
    results["v1"] = []
    for item in data["v1"]:
        key = item["id"]
        require(re.fullmatch("V1[a-z]?", item["track"]), "底片轨道错误")
        rec = used[key]
        src = media_file(root, state["copies"][key], ["03_footage"])
        require(digest(src) == rec["sha256"], f"{key} 项目内副本已变化")
        out = media_file(root, item["file"], ["03_footage", WORK + "/processed-footage"])
        fingerprints[item["file"]] = digest(out)
        native = src == out
        if not native:
            require(out.is_relative_to(local(root, WORK + "/processed-footage")),
                    "底片不是本条素材的副本或处理结果")
        else:
            require(item["speed"] == 1, "使用全长原片时仅记录底片速度 1")
        geo = check_orientation.check(src, out, item["scaleX"], item["scaleY"], native=native)
        for k in item.get("scale_keyframes", []):
            require(number(k["x"], "X") == number(k["y"], "Y"), f"{key} 关键帧拉伸")
        length = check_duration.check(src, out, item["speed"])
        transition(item["transition"])
        card = next(c for c in picks[item["shot"]] if c["id"] == key)
        source = next(m for m in storyboard.SOURCE.finditer(rows[item["shot"]][5]) if m[1] == key)
        if source[2]:
            card = dict(card, start=float(storyboard.seconds(source[2])),
                        end=float(storyboard.seconds(source[3])))
        grade = picture_qa.graded(root, src, out, card, item, state, c)
        results["v1"].append(dict(id=key, geometry=geo, duration=length, grade=grade))
    picture_qa.transitions(data["v1"], results["fps"])
    export = media_file(root, data["composite"], [WORK + "/_inspect"])
    fingerprints[data["composite"]] = digest(export)
    picture_qa.composite(export, data, results["fps"], c, results)
    require(all(x["grade"]["allowed"] for x in results["v1"]), "实拍偏暗或未经访谈允许压暗")
    approved = read_json(local(root, WORK + "/approved-copy.json"))
    script = state["script"]
    if script["mode"] == "script":
        src = media_file(root, state["copies"]["script"], ["01_script"])
        require(digest(src) == script["hash"] and nonempty(approved["captions"]), "文案副本变化或字幕基准为空")
        if src.suffix.lower() in (".txt", ".md"):
            exact(src.read_text(encoding="utf-8-sig"), approved["captions"], "确认文案")
    captions = data["captions"]
    require(isinstance(captions, list), "请提供按时间排列的字幕文本数组")
    results["caption_characters"] = exact(approved["captions"], "".join(captions), "字幕")
    ids = [item["id"] for item in data["hf"]]
    require("HF-END" in ids and len(ids) == len(set(ids)) and set(ids) == set(approved["hf"]),
            "缺少 HF-END 或动效与确认清单不符")
    results["hf"] = {}
    results["motion_frames"] = {}
    for idx, item in enumerate(data["hf"]):
        key = item["id"]
        file = media_file(root, item["file"], [WORK + "/hyperframes-assets"])
        fingerprints[item["file"]] = digest(file)
        exact(approved["hf"][key], item["text"], key)
        results["motion_frames"][key] = picture_qa.motion_frames(root, file, idx)
        if item["track"] == "V3":
            results["hf"][key] = check_alpha.check(file, width, height)
        else:
            require(item["track"] == "V2" and item.get("full_card") is True, "覆盖动效必须在 V3，V2 只放独立整屏卡")
            results["hf"][key] = check_alpha.check(file, width, height, card=True)
    for item in data["audio"]:
        if item.get("builtin") is not True:
            file = item["file"]
            fingerprints[file] = digest(media_file(root, file, ["02_voiceover", "04_audio_bgm", "03_footage"]))
    results["edit_stamp"] = hashlib.sha256(json.dumps([stamped, fingerprints],
                                          sort_keys=True).encode()).hexdigest()


def wording(text):
    require(nonempty(text), "发布/封面文案缺失")
    normalized = unicodedata.normalize("NFKC", text)
    hits = [token for token in BANNED if token in normalized]
    require(not hits, f"出现须排查的禁用词 {hits}")


def verify_publish(root, results):
    # One title per line, one #tag line, one pinned comment line. No hidden extra copy.
    raw = local(root, WORK + "/publish-copy.md").read_text(encoding="utf-8-sig")
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    require(len(lines) == 5, "发布包应含三行标题、一行标签、一行置顶评论")
    titles, tags = lines[:3], lines[3].split()
    require(len(set(titles)) == 3 and all(15 <= len(t) <= 35 for t in titles), "标题数量、长度或重复错误")
    require(5 <= len(tags) <= 8 and len(tags) == len(set(tags))
            and all(re.fullmatch("#[^#\\s]+", t) for t in tags), "需要 5–8 个不同的话题标签")
    for line in lines:
        wording(line)
    results["publish"] = {"titles": 3, "tags": len(tags), "comments": 1,
                          "sha256": digest(local(root, WORK + "/publish-copy.md"))}


def verify_covers(root, data, results):
    locked = read_json(local(root, WORK + "/covers/approved-copy.json"))
    results["covers"] = {}
    for name, size in COVERS.items():
        file = media_file(root, WORK + "/covers/" + name, [WORK + "/covers"])
        m = probe(file)
        require(m["codec"] == "png" and (m["width"], m["height"]) == size, f"{name} 尺寸或格式错误")
        run(["ffmpeg", "-v", "error", "-xerror", "-i", file, "-f", "null", "-"])
        item = data["covers"][name]
        wording(item["text"])
        exact(locked[name], item["text"], name)
        bounds = item["bounds"]
        require(isinstance(bounds, list) and bounds, f"{name} 缺少文字和标志边界")
        w, h = size
        mx, my = (64, 240) if w == 1080 else (0, 0)
        for left, top, right, bottom in bounds:
            require(mx <= left < right <= w-mx and my <= top < bottom <= h-my, f"{name} 越出安全区")
        results["covers"][name] = {"dimensions": size, "boxes": len(bounds)}


def audit(root, stage):
    require(stage in ("edit", "publish", "final"), "未知验收阶段")
    if stage == "edit":
        invalidate(root, ("publish", "final"))
    elif stage == "publish":
        invalidate(root, ("final",))
    results = {}
    report = {"ok": False, "stage": stage, "checked": results, "errors": [], "pending": []}
    try:
        state = gate(root)
        data = read_json(local(root, INPUT))
        report["revision"] = state["submitted"]
        required = ["new_project_and_tracks", "visual_match", "color_shake_speed",
                    "audio", "transition_readback", "independent_motion", "glyphs"]
        tasks = [("edit", lambda: verify_edit(root, state, data, results))]
        if stage in ("publish", "final"):
            tasks.append(("publish", lambda: verify_publish(root, results)))
            required += ["current_episode_and_wording"]
        if stage == "final":
            tasks.append(("covers", lambda: verify_covers(root, data, results)))
            required += ["both_covers_and_actual_images"]
        for name, task in tasks:
            try:
                task()
            except (ValueError, OSError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
                report["errors"].append(f"{name} {exc}")
        if stage != "edit":
            previous = "edit" if stage == "publish" else "publish"
            earlier = read_json(local(root, WORK + f"/qa-{previous}.json"))
            require(earlier.get("ok") is True and earlier.get("stage") == previous
                    and earlier.get("revision") == state["submitted"]
                    and earlier["checked"]["edit_stamp"] == results.get("edit_stamp"),
                    f"先完成本版 {previous} 验收，回读及文件变动后须重新验收")
            if stage == "final":
                require(earlier["checked"]["publish"] == results.get("publish"), "发布包已变更，须重新验收")
        notes = data.get("review", {})
        report["pending"] = [key for key in required if not review_complete(root, data, notes.get(key))]
        report["review_notes"] = notes
    except (ValueError, OSError, KeyError, IndexError, TypeError, ArithmeticError, AttributeError) as exc:
        report["errors"].append(f"输入或审批无效 {exc}")
    report["ok"] = not (report["errors"] or report["pending"])
    report["status"] = ("FAILED" if report["errors"] else
                        "REVIEW_REQUIRED" if report["pending"] else "CHECKS_PASSED")
    report["scope"] = "核对 Desktop 的实际回读格式、本地文件与所给证据，不能证明已目视复核或已验证剪映导出。"
    write(local(root, WORK + f"/qa-{stage}.json"), report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--stage", choices=["edit", "publish", "final"], default="final")
    args = p.parse_args()
    return audit(args.project, args.stage)


if __name__ == "__main__":
    cli(main)
