"""Print the exact references for one phase and log the files read, never a summary."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from common import SKILL, digest, require


def route(phase):
    table = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    lines = [line for line in table.splitlines() if line.startswith("| " + phase + " ")]
    require(len(lines) == 1, f"找不到唯一的 Phase {phase} 路由")
    paths = re.findall(r"references/[\w-]+\.md", lines[0])
    require(paths and len(paths) == len(set(paths)), "路由为空或含重复引用")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["0","1","2","3","4","5","6A","6B"])
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    require(args.log.suffix == ".jsonl" and not args.log.resolve().is_relative_to(SKILL),
            "读取记录请使用技能目录外的独立 .jsonl 文件")
    records = []
    for rel in route(args.phase):
        file = SKILL / rel
        content = file.read_text(encoding="utf-8")
        require(content.strip(), f"{file} 内容为空")
        print(f"\n=== {rel} ===\n{content}", flush=True)
        records.append({"file": rel, "sha256": digest(file), "bytes": file.stat().st_size})
    record = dict(phase=args.phase, utc=datetime.now(timezone.utc).isoformat(), files=records)
    args.log.parent.mkdir(parents=True, exist_ok=True)
    with args.log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (ValueError,OSError) as err:
        sys.exit(str(err))
