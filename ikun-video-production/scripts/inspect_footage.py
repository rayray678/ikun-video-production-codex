"""Read candidate video files and prepare the visual review. Never infer a scene from its name."""
import argparse
from bisect import bisect_right
from pathlib import Path
import uuid
import quality
from common import (REVIEW, WORK, cli, digest, frame_times, local, number, probe,
                    read_json, require, run, write)
from project_state import load, ready

PERCENT = (10, 25, 45, 65, 85, 95)


def sample(path, media, out):
    fps = number(media["fps"], "帧率")
    times, last = frame_times(path, fps)
    duration = times[-1] + last - times[0]
    require(duration > 0, "没有可用画面")
    indices = [max(0, bisect_right(times, times[0] + duration*p/100) - 1) for p in PERCENT]
    require(len(set(indices)) == 6, "目标时刻未覆盖六个不同帧，禁止补图凑数")
    expression = "+".join(f"eq(n,{i})" for i in indices)
    prefix = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n"]
    pattern = out / "frame-%02d.png"
    run(prefix + ["-i", path, "-map", "0:V:0", "-vf",
                  f"select='{expression}',scale=round(ih*dar):ih,setsar=1",
                  "-fps_mode", "passthrough", "-frames:v", "6", pattern])
    require(all((out / f"frame-{i:02}.png").stat().st_size for i in range(1, 7)),
            "未生成全部六帧")
    run(prefix + ["-start_number", "1", "-i", pattern, "-vf",
                  "scale=540:-2,tile=3x2:padding=4:margin=4",
                  "-frames:v", "1", out / "contact-sheet.png"])
    return [round(times[i] - times[0], 7) for i in indices]


def render_review(project, records):
    lines = ["# 候选素材审片", "",
             "|编号与原路径|抽帧秒数与拼图|内容|构图|显示方向|抖动等级|灰片与依据|稳定区间|原速可用秒数|选用|问题|",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in records:
        fields = [r["id"] + " " + r["source"], str(r["samples"]) + " " + r["sheet"],
                  r["content"], r["composition"], r["media"].get("orientation"),
                  r["shake"], r["grey"], r["window"], r["usable_seconds"],
                  r["used"], ("已撤回 " + r["withdrawn"]) if r.get("withdrawn") else r.get("error", "")]
        cells = [str(x if x is not None else "不确定").replace("|", r"\|").replace("\n", " ")
                 for x in fields]
        lines.append("|" + "|".join(cells) + "|")
    for r in records:
        for shot in r.get("shots", []):
            lines.append(f"\n- {r['id']} / {shot['scene']} · {shot['start']:.3f}–{shot['end']:.3f}s "
                         f"Y {shot['y']} 暗部 {shot['shadows']:.1%} 高光 {shot['highlights']:.1%} "
                         f"饱和 {shot['sat']} 边缘 {shot['edge']} {shot['tags']} "
                         f"美感 {shot['aesthetic']} [原图]({Path(r['sheet']).parent.name}/{shot['key']})")

    write(local(project, WORK + "/_inspect/footage-audit.md"), "\n".join(lines) + "\n")


def inspect(project, clips, retire=None, reason=None):
    state = load(project)
    ready(state)
    require(state["phase"] == "interview" or not (clips or retire), "变更审片清单前先 revise plan")
    project = Path(project).resolve()
    audit = local(project, REVIEW)
    records = read_json(audit) if audit.exists() else []
    if retire:
        row = next((r for r in records if r["id"] == retire), None)
        require(row and reason and reason.strip(), "撤回需有效素材编号和用户确认的理由")
        row.update(withdrawn=reason, used=False)
        write(audit, records)
    require(records or clips, "请提供候选视频")
    for clip in clips:
        path = Path(clip).resolve()
        key = str(path)
        previous = next((r for r in records if r["source"] == key and not r.get("withdrawn")), None)
        identity = previous["id"] if previous else f"clip-{len(records)+1:04d}"
        entry = dict(id=identity, source=key, samples=[], sheet="", media={}, viewed=False,
                     used=None, usable_seconds=None, content="不确定", composition="不确定",
                     shake="不确定", window="不确定", grey="不确定")
        try:
            entry["sha256"] = digest(path)
            if previous and previous.get("sha256") == entry["sha256"] and not previous.get("error"):
                if (local(project, previous["sheet"]).is_file() and previous.get("shots")
                        and previous.get("config") == quality.config()
                        and all("key_hash" in q and (local(project, previous["sheet"]).parent /
                                q["key"]).is_file() for q in previous["shots"])):
                    continue
            entry["media"] = probe(path)
            folder = audit.parent / (identity + "-" + uuid.uuid4().hex[:12])
            folder.mkdir()
            entry["samples"] = sample(path, entry["media"], folder)
            entry.update(quality.analyze(path, folder))
            entry["sheet"] = (folder / "contact-sheet.png").relative_to(project).as_posix()
        except (OSError, ValueError, IndexError, TypeError, KeyError, ArithmeticError) as exc:
            entry["error"] = "不确定，询问用户。" + str(exc)
        if previous:
            records[records.index(previous)] = entry
        else:
            records.append(entry)
        write(audit, records)
    render_review(project, records)
    active = [r for r in records if not r.get("withdrawn")]
    return {"ok": not any("error" in r for r in active), "records": records,
            "review_required": [r["id"] for r in active if not r["viewed"]]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--retire", help="Withdraw an explicitly retracted candidate by clip ID")
    p.add_argument("--reason", help="User-confirmed reason for withdrawal")
    p.add_argument("clips", type=Path, nargs="*", help="Omit files to refresh Markdown after visual review")
    args = p.parse_args()
    return inspect(args.project, args.clips, args.retire, args.reason)


if __name__ == "__main__":
    cli(main)
