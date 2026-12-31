"""Generate a self-contained offline review folder and bind the returned choices to the plan."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import uuid

from common import REVIEW, WORK, cli, digest, local, nonempty, number, read_json, require, run, write
import quality
import storyboard

BASE = WORK + "/_inspect/select/"
BOOK = BASE + "book.json"
RESULT = BASE + "selection.json"


def fingerprint(state, records):
    active = [{k: v for k, v in r.items() if k != "used"} for r in records if not r.get("withdrawn")]
    payload = [state["script"], state["styles"], active, quality.config()]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()


def version(book):
    data = {k:v for k,v in book.items() if k != "version"}
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def rank(q, item):
    grade = item["composition"]
    shake = number(item["stability"], "稳定度", positive=False)
    match = number(item["match"], "文案匹配", positive=False)
    require(grade in ("A", "B", "C") and shake <= 20 and match <= 10, "选片评分越界")
    tags = sorted(set(q["tags"] + q.get("after", {}).get("tags", [])))
    exposure = max(0, 25 - abs(q["y"]-128)/6 - 12*("过曝" in tags) - 10*("偏暗" in tags))
    beauty = q["aesthetic"].get("mean")
    if beauty is None:
        aesthetic = min(12, q["edge"]*2) + min(8, q["sat"]/2)
    else:
        aesthetic = min(20, max(0, beauty*2))
    scores = {"构图": {"A":25, "B":16, "C":0}[grade], "稳定": shake,
              "曝光": round(exposure, 1), "美感" if beauty is not None else "客观替代": round(aesthetic, 1),
              "匹配": match}
    return dict(scores=scores, total=round(sum(scores.values()), 1), tags=tags,
                eligible=grade != "C" and not set(tags) & {"偏暗", "发虚", "过曝"})


def build(root, state, records, slots):
    require(state["phase"] == "interview" and slots, "须在生成分镜前选片")
    active = {r["id"]:r for r in records if not r.get("withdrawn")}
    folder = local(root, BASE)
    folder.mkdir(exist_ok=True, parents=True)
    book = dict(nonce=uuid.uuid4().hex, inputs=fingerprint(state, records), slots=[])
    seen = set()
    require(all(not r.get("error") for r in active.values()), "有素材尚未完成审片")
    verified = set()
    for index, slot in enumerate(slots, 1):
        shot = slot["shot"]
        panel = slot.get("panel", 1)
        require(re.fullmatch(r"[\w.-]+", shot) and (shot, panel) not in seen and
                type(panel) is int and 1 <= panel <= 3 and nonempty(slot["title"])
                and 2 <= len(slot["candidates"]) <= 3, "每个分镜位须有标题及 2–3 个候选")
        seen.add((shot, panel))
        cards = []
        for j, item in enumerate(slot["candidates"], 1):
            r = active[item["id"]]
            require(r["viewed"] is True and item.get("viewed") is True and nonempty(item["reason"])
                    and r["config"] == quality.config() and (r["id"] in verified or
                    digest(r["source"]) == r["sha256"])
                    and r["shake"] not in ("Unsalvageable Shake", "三级", "淘汰"),
                    "先核对来源、原图、可用性及推荐理由")
            verified.add(r["id"])
            q = next((s for s in r["shots"] if s["scene"] == item["scene"]), None)
            require(q and all((x["id"],x["scene"]) != (r["id"],q["scene"]) for x in cards),
                    "重复或不存在的候选镜头")
            code = f"{index:02}-{j}"
            src = local(root, (Path(r["sheet"]).parent/q["key"]).as_posix())
            require(digest(src) == q["key_hash"], "原尺寸关键帧有变化，请重新抽帧")
            shutil.copyfile(src, folder/(code+".png"))
            length = min(4, q["end"]-q["start"])
            start = (q["start"]+q["end"]-length)/2
            run(quality.FF + ["-y", "-ss", start, "-i", r["source"], "-t", length, "-an",
                              "-vf", "scale=540:round(540/dar/2)*2,setsar=1", "-c:v", "libx264",
                              "-pix_fmt", "yuv420p", "-movflags", "+faststart", folder/(code+".mp4")])
            score = rank(q, item)
            if str(r["composition"]).strip().upper().startswith("C") or item.get("exclude"):
                score["eligible"] = False
            cards.append(dict(code=code, id=r["id"], scene=q["scene"], start=q["start"], end=q["end"],
                              reason=item["reason"], grade=item["composition"], y=q["y"], edge=q["edge"],
                              aesthetic=q["aesthetic"], **score))
        cards.sort(key=lambda x: (x["eligible"], x["total"]), reverse=True)
        book["slots"].append(dict(shot=shot, panel=panel, title=slot["title"], cards=cards))
    book["version"] = version(book)
    template = Path(__file__).with_name("selection.html").read_text("utf8")
    write(folder/"index.html", template.replace("__BOOK__", json.dumps(book, ensure_ascii=False)
          .replace("<", "\\u003c")))
    write(local(root, BOOK), book)
    return book


def chosen(root, state, records, result):
    book = read_json(local(root, BOOK))
    require(result["version"] == book["version"] == version(book) and
            book["inputs"] == fingerprint(state, records),
            "选片页已过期，请重新选片")
    require(isinstance(result["picks"], list) and len(book["slots"]) == len(result["picks"]) > 0,
            "请逐位选片")
    choices = {}
    for slot, pick in zip(book["slots"], result["picks"]):
        cards = {x["code"]:x for x in slot["cards"]}
        key = pick["code"]
        require(key in cards and isinstance(pick.get("note"), str)
                and isinstance(pick.get("reject"), list) and set(pick["reject"]) <= cards.keys()
                and key not in pick["reject"], "选片编号、备注或换片记录无效")
        card = cards[key]
        require(card["eligible"] or pick.get("override") is True, "备选须用户明确指定")
        choices.setdefault(slot["shot"], []).append((slot["panel"], card))
    return {shot:[c for _, c in sorted(items)] for shot, items in choices.items()}


def accept(root, state, records, result):
    require(state["phase"] == "interview", "修改前先 revise plan")
    selections = chosen(root, state, records, result)
    ids = {c["id"] for cards in selections.values() for c in cards}
    for r in records:
        r["used"] = r["id"] in ids and not r.get("withdrawn")
    write(local(root, REVIEW), records)
    write(local(root, RESULT), result)
    from inspect_footage import render_review
    render_review(root, records)
    return selections


def validate(root, state, shots, plan):
    require(local(root, RESULT).is_file() and local(root, BOOK).is_file(), "缺少网页选片结果，禁止提交分镜")
    records = read_json(local(root, REVIEW))
    picks = chosen(root, state, records, read_json(local(root, RESULT)))
    require({s:[c["id"] for c in cards] for s, cards in picks.items()} ==
            {s:ids for s, (_, _, ids) in shots.items() if ids}, "分镜与网页选片不一致")
    for row in storyboard.shot_rows(plan):
        for match, card in zip(storyboard.SOURCE.finditer(row[5]), picks.get(row[0], [])):
            _, a, b, _ = match.groups()
            if a:
                require(card["start"]-.0001 <= float(storyboard.seconds(a)) and
                        float(storyboard.seconds(b)) <= card["end"]+.0001, "超出选定镜头区间")
            else:
                require(len(next(r for r in records if r["id"] == card["id"])["shots"]) == 1,
                        "多镜头素材必须标明选定区间")


def main():
    from project_state import load, ready
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("action", choices=["build", "accept"])
    p.add_argument("input", type=Path)
    args = p.parse_args()
    root = args.project
    state = load(root)
    ready(state)
    records = read_json(local(root, REVIEW))
    info = read_json(args.input)
    if args.action == "build":
        build(root, state, records, info)
        return {"page": str(local(root, BASE+"index.html"))}
    return {"selected": accept(root, state, records, info)}


if __name__ == "__main__":
    cli(main)
