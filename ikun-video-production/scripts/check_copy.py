"""Exact UTF-8 character comparison. Ignore line wrapping only."""
import argparse
from difflib import SequenceMatcher
from pathlib import Path
from common import cli, require


def flatten(text):
    require(isinstance(text, str), "文案须为字符串")
    return text.replace("\r", "").replace("\n", "")


def check(expected, actual):
    a, b = flatten(expected), flatten(actual)
    require("□" not in b and "\ufffd" not in b, "出现缺失字形或解码错误")
    if a != b:
        changes = [dict(kind=op, expected_offset=i, actual_offset=j, expected=a[i:end],
                        actual=b[j:stop])
                   for op, i, end, j, stop in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                   if op != "equal"]
        return {"ok": False, "changes": changes}
    return {"ok": True, "characters": len(a), "changes": []}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("expected", type=Path)
    p.add_argument("actual", type=Path)
    args = p.parse_args()
    return check(args.expected.read_text(encoding="utf-8-sig"),
                 args.actual.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    cli(main)
