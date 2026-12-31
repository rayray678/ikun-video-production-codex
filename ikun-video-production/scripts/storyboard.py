"""Validate the approved nine-column storyboard, independent of the MCP wire format."""
from decimal import Decimal
import re

import check_copy
from common import nonempty, require

CLOCK = r"(?:\d+:)?\d+:[0-5]\d(?:\.\d+)?"
RANGE = re.compile(rf"({CLOCK})\s*[-–—~至]\s*({CLOCK})")
SOURCE = re.compile(rf"\b(clip-\d{{4,}})\b(?:\[({CLOCK})-({CLOCK})\])?(?:@(\d+(?:\.\d+)?)x)?")
PLACEHOLDER = re.compile(r"<[^>]+>|Sentence \d+\.\.\.|待填|待定|待补|占位|示例|\bTBD\b", re.I)


def seconds(code):
    parts = code.split(":")
    require(len(parts) == 2 or int(parts[1]) < 60, "小时制时间码的分钟应小于 60")
    value = Decimal(0)
    for token in parts:
        value = value * 60 + Decimal(token)
    return value


def sources(cell, used, duration):
    ids = []
    for match in SOURCE.finditer(cell):
        key, a, b, rate = match.groups()
        require(key in used and key not in ids, f"底片未选用或同镜重复 {key}")
        require(cell[match.end():match.end()+1] not in ("[", "@"), f"{key} 区间或速度格式错误")
        rec = used[key]
        available = Decimal(str(rec["usable_seconds"]))
        if a is not None:
            start, end = seconds(a), seconds(b)
            require(start < end <= Decimal(str(rec["media"]["seconds"])), f"{key} 底片区间越界")
            require(end - start <= available, f"{key} 区间超过原速可用时长")
            available = end - start
        speed = Decimal(rate or "1")
        require(speed > 0 and duration * speed <= available, f"{key} 可用时长不足，请核对区间和速度")
        ids.append(key)
    require(ids and cell.count("clip-") == len(ids), "底片栏须列审片编号，不能使用示例文件名")
    return ids


def verbatim(text):
    return text.replace(r"\|", "|").replace("<br>", "\n")


def check_text(plan, rows, locked, scripted):
    if scripted:
        spoken = "".join(verbatim(row[3]) for row in rows if row[3] != "无")
        require(check_copy.check(locked["captions"], spoken)["ok"], "第 9 节逐字文案与锁定字幕不一致")
    section = re.search(r"(?ms)^##\s+10[.、\s][^\n]*\n(.*?)(?=^##\s|\Z)", plan)
    if section:
        table = table_rows(section.group(1))
        actual = {}
        for row in table[2:]:
            require(len(row) == 6 and row[0] not in actual, "第 10 节动效行无效或重复")
            actual[row[0]] = "" if row[3] == "无" else verbatim(row[3])
        require(actual.keys() == locked["hf"].keys(), "第 10 节动效编号与锁定清单不一致")
        for key, value in actual.items():
            require(check_copy.check(locked["hf"][key], value)["ok"], f"{key} 动效文案逐字不符")


def table_rows(text):
    return [[c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            for line in text.splitlines() if line.strip().startswith("|")]


def shot_rows(plan):
    section = re.search(r"(?ms)^##\s+9[.、\s][^\n]*\n(.*?)(?=^##\s|\Z)", plan)
    require(section, "缺少模板第 9 节分镜表")
    rows = table_rows(section.group(1))
    require(len(rows) >= 3 and all(len(row) == 9 for row in rows) and
            all(re.fullmatch(":?-+:?", s) for s in rows[1]), "第 9 节须有九列和实际镜头行")
    return rows[2:]


def parse(plan, records, locked=None, scripted=False):
    rows = shot_rows(plan)
    used = {r["id"]: r for r in records}
    shots, seen = {}, set()
    previous = Decimal(-1)
    for row in rows:
        shot, time = row[:2]
        require(all(nonempty(v) and not PLACEHOLDER.search(v.replace("<br>", "")) for v in row),
                f"{shot} 请替换分镜模板占位内容，无此项写「无」")
        require(shot not in shots and re.fullmatch(r"[\w.-]+", shot), f"镜号重复或无效 {shot}")
        match = RANGE.fullmatch(time)
        require(match, f"{shot} 时间码须为 MM:SS-MM:SS，可带小数或小时")
        start, end = map(seconds, match.groups())
        require(previous <= start < end, f"{shot} 镜头时间倒序或时长非正")
        previous = start
        # Only an independent full-screen V2 card can have no V1 source.
        ids = [] if row[5] == "V2" and "V2" in row[7] else sources(row[5], used, end-start)
        if not ids:
            require(end-start <= 2 and "整屏" in row[7], "V2 须单列整屏且单段不超过 2 秒")
            if locked is not None:
                tokens = re.split(r"[\s，,、]+", row[7])
                require(len(set(tokens).intersection(locked["hf"])) == 1, "整屏须注明一个已锁定的动效编号")
        for _, y, others in shots.values():
            if start < y:
                require(ids and others and y-start <= Decimal("0.5") and end > y,
                        "禁止整屏覆盖实拍或叠化超 0.5 秒")
        seen.update(ids)
        shots[shot] = (start, end, ids)
    require(seen == set(used), "分镜与审片选用清单不一致")
    if locked is not None:
        check_text(plan, rows, locked, scripted)
    return shots
