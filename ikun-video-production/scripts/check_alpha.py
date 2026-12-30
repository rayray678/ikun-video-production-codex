"""Verify ProRes 4444 and decode every alpha plane to catch flattened or empty overlays."""
import argparse
from pathlib import Path
import re
from common import cli, probe, require, run


def check(file, width, height):
    m = probe(file)
    require(Path(file).suffix.lower() == ".mov" and m["codec"] == "prores" and
            m["profile"] in ("4444", "4444 XQ") and m["pixel"].startswith("yuva444p"),
            "V3 必须是带 Alpha 的 ProRes 4444 MOV")
    require((m["width"], m["height"]) == (width, height) and m["rotation"] == 0,
            "V3 必须匹配项目画布")
    # rescale the alpha plane to 8-bit gray, signalstats reports video-range 16..235
    log = run(["ffmpeg", "-v", "error", "-xerror", "-i", Path(file).resolve(), "-map", "0:V:0",
               "-vf", "alphaextract,format=gray,scale=out_range=tv:in_range=full,"
               "format=yuv444p,signalstats,metadata=print:file=-", "-f", "null", "-"])
    def values(key):
        return [int(v) for v in re.findall(r"lavfi\.signalstats\." + key + r"=(\d+)", log)]
    low, high = values("YMIN"), values("YMAX")
    require(low and len(low) == len(high), "无法读取 Alpha 像素")
    require(min(low) < 235 and max(high) > 16 and any(a < b for a, b in zip(low, high)),
            "Alpha 全不透明、全透明或只有整帧统一透明度，需核实覆盖层")
    return {"ok": True, "pixel": m["pixel"], "alpha_frames": len(low),
            "range_tv": [min(low), max(high)]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    return check(**vars(p.parse_args()))


if __name__ == "__main__":
    cli(main)
