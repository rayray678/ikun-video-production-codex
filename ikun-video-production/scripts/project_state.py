"""Sequenced interview, approval fingerprint and selective, verified workspace copies."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from common import (BRIEF, PLAN, REVIEW, STATE, WORK, cli, digest, local, nonempty,
                    invalidate, number, read_json, require, write)
from preflight import validate
import check_copy
import chatcut
import storyboard
import selection

STYLES = ("video", "motion", "HF-END", "music")
DEFER = re.compile(
    r"(?:四(?:个|大)风格|这次|这条|就)?(?:"
    r"(?:按|照|沿用|和|用|跟)(?:上次|上回|之前|上条|以前)(?:一样|的)?|"
    r"照旧|随你|随便|你(?:来|帮我|看着|自己)?(?:选|定|决定|安排|做主)|"
    r"看着办|同上|默认|待定|以后再说|都行|无所谓|you decide|same as (?:last|before)"
    r")(?:就行|就好|吧|啊|啦|了)?", re.I)


def deferred(text):
    # Only reject a reply made entirely of deferrals. Codex judges relevance to the question.
    clauses = [part.strip() for part in re.split(r"[,，。.!！?？;；、\n]+", text) if part.strip()]
    return not clauses or all(DEFER.fullmatch(part) for part in clauses)


def load(project):
    validate(read_json(local(project, WORK + "/preflight.json")))
    state = read_json(local(project, STATE))
    require(state["schema"] == 1, "项目状态版本不兼容")
    return state


def next_style(state):
    return next((name for name in STYLES if name not in state["styles"]), None)


def ready(state):
    require(state.get("script") and not next_style(state), "请先确认文案分支和全部四项风格")
    for key in STYLES:
        entry = state["styles"][key]
        require(all(nonempty(entry[k]) for k in ("question", "reply", "choice")), f"缺少 {key} 确认")


def interview(project, action, *values):
    state = load(project)
    require(state["phase"] == "interview", "已提交的项目需先 revise")
    if action in ("script", "visual"):
        require(not state.get("script") and not state["styles"], "已确定文案分支，变更请先 revise script")
        value, = values
        if action == "script":
            path = Path(value).resolve(strict=True)
            require(path.is_file() and path.stat().st_size, "文案文件为空")
            state["script"] = {"mode": action, "path": str(path), "hash": digest(path)}
        else:
            require(nonempty(value), "无文案分支须先确认本期卖点")
            state["script"] = {"mode": action, "highlights": value}
    else:
        key, question, reply, choice = values
        require(state.get("script"), "先问文案")
        require(key == next_style(state), f"下一题必须是 {next_style(state)}")
        require(nonempty(question) and all(nonempty(v) and not deferred(v)
                    for v in (reply, choice)), "请直接提问并取得明确答复")
        require(not choice.strip().isdigit(), "选项编号要对应具体设计")
        require(all(question != item["question"] for item in state["styles"].values()),
                "四项风格必须分别提问")
        state["styles"][key] = dict(question=question, reply=reply, choice=choice)
    write(local(project, STATE), state)
    return {"ok": True, "next": next_style(state) or "finish brief and inspect"}


def check_source(project, source, checksum, copy_rel=None):
    original = Path(source)
    if original.is_file():
        require(digest(original) == checksum, f"源文件已变化，须重新核对 {source}")
    else:
        require(copy_rel, f"找不到原件 {source}")
    if copy_rel:
        require(digest(local(project, copy_rel)) == checksum, f"项目内副本已变化 {copy_rel}")


def reviewed(project, copies=None):
    records = read_json(local(project, REVIEW))
    require(isinstance(records, list) and records, "缺少逐条审片记录")
    seen, used = set(), []
    for rec in records:
        key = rec["id"]
        require(key not in seen, f"{key} 记录重复")
        seen.add(key)
        if rec.get("withdrawn"):
            require(rec["used"] is False and nonempty(rec["withdrawn"]), "撤回原因不明")
            continue
        require(not rec.get("error"), f"{key} 抽帧失败")
        require(type(rec["used"]) is bool, f"{key} 未确认是否选用")
        for field in ("content", "composition", "shake", "grey", "window"):
            require(nonempty(rec[field]), f"{key} {field} 不确定，暂停并逐题询问")
        sheet = local(project, rec["sheet"])
        require(rec["viewed"] is True and len(rec["samples"]) == 6 and
                len(set(rec["samples"])) == 6 and sheet.is_file() and
                all((sheet.parent/f"frame-{i:02}.png").is_file() for i in range(1, 7)),
                f"{key} 六帧审片未完成")
        length = number(rec["usable_seconds"], "可用时长", positive=False)
        require(length <= rec["media"]["seconds"] + 0.001, f"{key} 可用时长超出全片")
        if rec["used"]:
            require(length > 0 and rec["shake"] not in ("Unsalvageable Shake", "三级", "淘汰"),
                    f"{key} 没有可用片段")
            check_source(project, rec["source"], rec["sha256"], (copies or {}).get(key))
            used.append(rec)
    require(used, "没有可用素材，触发缺片询问")
    return used


def revision(project, state):
    ready(state)
    copies = state.get("copies", {})
    selected = reviewed(project, copies)
    script = state["script"]
    if script["mode"] == "script":
        check_source(project, script["path"], script["hash"], copies.get("script"))
    plan = local(project, PLAN).read_text(encoding="utf-8-sig")
    require(local(project, BRIEF).read_text(encoding="utf-8-sig").strip(), "项目简报为空")
    copy_file = WORK + "/approved-copy.json"
    locked = read_json(local(project, copy_file))
    require(isinstance(locked["captions"], str) and isinstance(locked["hf"], dict)
            and "HF-END" in locked["hf"] and all(isinstance(t, str) for t in locked["hf"].values()),
            "须锁定已确认字幕和动效文案，含 HF-END")
    if script["mode"] == "script":
        require(nonempty(locked["captions"]), "文案模式不能空字幕")
        source = (local(project, copies["script"]) if "script" in copies else Path(script["path"]))
        if source.suffix.lower() not in (".txt", ".md"):
            require(locked.get("transcript_source_sha256") == script["hash"],
                    "请核对原文档并记录与确认正文对应的原件 SHA-256")
            source = local(project, WORK + "/script-transcript.txt")
        diff = check_copy.check(source.read_text(encoding="utf-8-sig"), locked["captions"])
        require(diff["ok"], f"确认正文与锁定字幕逐字不符 {diff['changes'][:8]}")
    shots = storyboard.parse(plan, selected, locked, script["mode"] == "script")
    selection.validate(project, state, shots, plan)
    data = {name: digest(local(project, name)) for name in (PLAN, BRIEF, REVIEW, copy_file,
                                                           selection.BOOK, selection.RESULT)}
    if script["mode"] == "script" and Path(script["path"]).suffix.lower() not in (".txt", ".md"):
        data["transcript"] = digest(source)
    data.update(script=script, styles=state["styles"])
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def gate(project):
    state = load(project)
    require(state["phase"] == "approved" and state.get("approval"), "尚未批准分镜，停止执行")
    try:
        if "chatcut" in state:
            chatcut.binding(project, state)
        require(state["approval"]["revision"] == revision(project, state) == state["submitted"],
                "分镜、简报或审片内容已变化，须重新提交并批准")
    except (ValueError, OSError, KeyError, TypeError):
        invalidate(project)
        raise
    return state


def copied(project, source, folder, checksum):
    src = Path(source)
    require(digest(src) == checksum, "源文件已变更")
    for i in range(1, 10000):
        name = src.name if i == 1 else f"{src.stem}_{i:02}{src.suffix}"
        rel = folder + "/" + name
        dst = local(project, rel)
        if not dst.exists():
            with src.open("rb") as a, dst.open("xb") as b:
                shutil.copyfileobj(a, b)
            require(digest(dst) == checksum, f"{dst} 复制后校验失败")
            return rel
        if dst.is_file() and digest(dst) == checksum:
            return rel
    raise ValueError("同名文件过多")


def update(project, action, *values):
    state = load(project)
    target = local(project, STATE)
    if action == "status":
        return {"phase": state["phase"], "next_style": next_style(state) if state.get("script") else None,
                "next": "script" if not state.get("script") else next_style(state) or state["phase"],
                "submitted": state.get("submitted"),
                "approval": state.get("approval"), "notice": "仅显示历史记录，执行前必须 gate"}
    if action == "revise":
        key, = values
        state["phase"] = "interview"
        for name in ("approval", "submitted", "copies"):
            state.pop(name, None)
        if key == "script":
            state.pop("script", None)
            state["styles"].clear()
        elif key in STYLES:
            for name in STYLES[STYLES.index(key):]:
                state["styles"].pop(name, None)
        else:
            require(key == "plan", "请指定要修改的项目")
    elif action == "submit":
        state["submitted"] = revision(project, state)
        state.pop("approval", None)
        state.pop("copies", None)
        state["phase"] = "awaiting_approval"
    elif action == "approve":
        token, reply = values
        require(state["phase"] == "awaiting_approval" and
                token == state["submitted"] == revision(project, state), "提交版本不匹配")
        require(re.fullmatch(r"(?:批准(?:这版|当前版本|本版)?(?:分镜)?(?:[，, ]*开始执行)?|明确批准|同意按此版执行|approve(?:d)?)\s*[。！!]?",
                             reply.strip(), re.I), "需要用户明确回复批准本版分镜")
        state["approval"] = {"revision": token, "reply": reply}
        state["phase"] = "approved"
    elif action in ("gate", "copy"):
        state = gate(project)
        if action == "gate":
            bound = state.get("chatcut")
            return {"ok": True, "approved": state["submitted"],
                    "chatcut": {k: bound[k] for k in ("projectId", "timelineId")} if bound else None}
        if state.get("copies"):
            return {"ok": True, "copies": state["copies"], "reused": True}
        copies = {r["id"]: copied(project, r["source"], "03_footage", r["sha256"])
                  for r in reviewed(project)}
        script = state["script"]
        if script["mode"] == "script":
            copies["script"] = copied(project, script["path"], "01_script", script["hash"])
        state["copies"] = copies
    else:
        raise ValueError("未知动作")
    if action in ("revise", "submit", "approve"):
        invalidate(project)
    write(target, state)
    return {"ok": True, "phase": state["phase"], "revision": state.get("submitted"),
            "copies": state.get("copies")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    sub = p.add_subparsers(dest="action", required=True)
    for command in ("status", "gate", "copy", "submit"):
        sub.add_parser(command)
    sub.add_parser("revise").add_argument("key", choices=(*STYLES, "plan", "script"))
    sub.add_parser("script").add_argument("path")
    sub.add_parser("visual").add_argument("highlights")
    style = sub.add_parser("style")
    style.add_argument("key", choices=STYLES)
    for key in ("question", "reply", "choice"):
        style.add_argument(key)
    approve = sub.add_parser("approve")
    approve.add_argument("revision")
    approve.add_argument("reply")
    args = vars(p.parse_args())
    action, project = args.pop("action"), args.pop("project")
    handler = interview if action in ("script", "visual", "style") else update
    return handler(project, action, *args.values())


if __name__ == "__main__":
    cli(main)
