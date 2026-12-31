"""Verify ProRes 4444 and decode every alpha plane to catch flattened or empty overlays."""
import argparse
from pathlib import Path
import re
from common import cli, probe, require, run


def check(file, width, height, card=False):
    m = probe(file)
    require((m["width"], m["height"]) == (width, height) and m["rotation"] == 0,
            "动效必须匹配项目画布")
    if card:
        # A standalone card may be an opaque encode without any alpha plane.
        require(m["seconds"] <= 2.00001, "整屏素材超过 2 秒")
        if not m["pixel"].startswith(("yuva","gbrap","argb","rgba","abgr","bgra","ya")):
            return {"ok": True, "pixel": m["pixel"], "card": True, "alpha_frames": 0}
    else:
        require(Path(file).suffix.lower() == ".mov" and m["codec"] == "prores" and
            m["profile"] in ("4444", "4444 XQ") and m["pixel"].startswith("yuva444p"),
            "V3 必须是带 Alpha 的 ProRes 4444 MOV")
    # rescale the alpha plane to 8-bit gray, signalstats reports video-range 16..235
    log = run(["ffmpeg", "-v", "error", "-xerror", "-i", Path(file).resolve(), "-map", "0:V:0",
               "-vf", "alphaextract,format=gray,scale=out_range=tv:in_range=full,"
               "format=yuv444p,signalstats,metadata=print:file=-", "-f", "null", "-"])
    def values(key):
        return [int(v) for v in re.findall(r"lavfi\.signalstats\." + key + r"=(\d+)", log)]
    low, high = values("YMIN"), values("YMAX")
    require(low and len(low) == len(high), "无法读取 Alpha 像素")
    if card:
        require(min(low) >= 234, "独立整屏存在透明区域，须核对是否露底")
        return {"ok": True, "pixel": m["pixel"], "card": True, "alpha_frames": len(low)}
    require(min(low) < 235 and max(high) > 16 and any(a < b for a, b in zip(low, high)),
            "Alpha 全不透明、全透明或只有整帧统一透明度，需核实覆盖层")
    means = [float(v) for v in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+)", log)]
    require(len(means) == len(low) and max(means) < 16+219*.95, "存在整屏近不透明帧，须用透明 V3")
    return {"ok": True, "pixel": m["pixel"], "alpha_frames": len(low),
            "range_tv": [min(low), max(high)]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    p.add_argument("--project", type=Path, help="Save review frames in 05_work/_inspect/motion")
    p.add_argument("--card", action="store_true", help="Inspect an approved V2 card")
    args = p.parse_args()
    from common import digest
    from picture_qa import motion_frames
    project = args.project or next((d.parent for d in Path(args.file).resolve().parents
                                    if d.name == "05_work"), None)
    require(project, "请传 --project 指定检查图所在项目")
    result = {"frames": motion_frames(project.resolve(), args.file, digest(args.file)[:12])}
    result.update(check(args.file, args.width, args.height, args.card))
    return result


if __name__ == "__main__":
    cli(main)
