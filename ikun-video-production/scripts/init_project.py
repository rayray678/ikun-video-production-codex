"""Initialize one video workspace without replacing existing instructions or memory."""
import argparse
import os
from pathlib import Path
from common import SKILL, STATE, WORK, cli, local, read_json, require, write
from preflight import validate

START = "<!-- ikun-video-production:begin -->"
END = "<!-- ikun-video-production:end -->"
MEMORY = ".agents/rules/video-revision-memory.md"


def init(root, report, memory=None):
    root = Path(root).resolve()
    require(root != Path(root.anchor) and not root.is_relative_to(SKILL),
            "请选择独立的视频项目目录")
    state = local(root, STATE)
    old = read_json(state) if state.exists() else {}
    try:
        validate(report)
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        # An unsuccessful resume must not leave the project enabled by an earlier pass.
        cached = local(root, WORK + "/preflight.json")
        if old.get("schema") == 1 and cached.is_file():
            write(cached, {"ok": False, "reason": "接续预检失败"})
        raise
    if memory:
        mem = Path(memory).resolve(strict=True)
        require(mem.is_file() and mem.name == "video-revision-memory.md", "请选择同店现有记忆文件")
    elif old.get("memory"):
        mem = (root / old["memory"]).resolve(strict=True)
    else:
        mem = local(root, MEMORY)
    rel = Path(os.path.relpath(mem, root)).as_posix()
    require(not old or old.get("memory") == rel, "接续项目不能静默更换酒店记忆")
    require(not any(c in rel for c in "\n\r`"), "记忆路径含不安全字符")
    agents = local(root, "AGENTS.md")
    before = agents.read_bytes().decode("utf-8") if agents.exists() else ""
    require(before.count(START) == before.count(END) <= 1 and
            (START not in before or before.index(START) < before.index(END)),
            "AGENTS.md 的技能标记不完整或重复，请先核对原文件")
    template = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    block = START + template.split(START, 1)[1].split(END, 1)[0].replace(MEMORY, rel) + END
    if START in before:
        after = before[:before.index(START)] + block + before[before.index(END)+len(END):]
    else:
        after = before + ("\n\n" if before else "") + block + "\n"
    for directory in ("01_script", "02_voiceover", "03_footage", "04_audio_bgm",
                      "05_work/_inspect", "05_work/processed-footage", "05_work/covers",
                      "05_work/hyperframes-assets"):
        local(root, directory).mkdir(exist_ok=True, parents=True)
    if not mem.exists():
        write(mem, (SKILL / "references/workspace-memory-template.md").read_text(encoding="utf-8"))
    require(mem.is_file(), "单店记忆不可读")
    if after != before:
        write(agents, after)
    if not old:
        write(state, {"schema": 1, "memory": rel, "styles": {}, "phase": "interview"})
    write(local(root, WORK + "/preflight.json"), report)
    return {"ok": True, "project": str(root), "agents": str(agents), "memory": str(mem),
            "override": (root / "AGENTS.override.md").exists(), "state": str(state)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--preflight", required=True, type=Path)
    p.add_argument("--memory", type=Path, help="Existing same-hotel memory only")
    args = p.parse_args()
    return init(args.project, read_json(args.preflight), args.memory)


if __name__ == "__main__":
    cli(main)
