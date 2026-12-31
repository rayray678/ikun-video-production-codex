"""Per-shot SDR measurements and bounded lift, using only FFmpeg and the standard library."""
import argparse
from pathlib import Path
import re
from statistics import mean
import subprocess
import tempfile

import aesthetic
from common import SKILL, cli, digest, number, probe, read_json, require, run, write

CONFIG = SKILL / "references/quality.json"
FF = ["ffmpeg", "-v", "error", "-nostdin", "-xerror"]


def config():
    c = read_json(CONFIG)
    for key, val in c.items():
        number(val, key, positive=False)
    require(0 < c["min_y"] <= c["target_y"] <= 235 and 1 <= c["max_gamma"] <= 3
            and c["max_lift"] <= 64 and 0 < c["border_fraction"] <= .25
            and c["dark_pixel"] < c["bright_pixel"] <= 255
            and max(c["shadow_ratio"], c["highlight_ratio"]) <= 1, "画质阈值不合法")
    return c


def measure(path, c):
    # First pass through signalstats on the normalized picture, then on three
    # planes containing absolute Laplacian, shadow mask and highlight mask.
    graph = ("scale=540:-2:out_range=tv,format=yuv420p,scdet,signalstats,"
             "metadata=print:file=stats.txt,extractplanes=y,split=3[a][b][c];"
             "[a]convolution='0 1 0 1 -4 1 0 1 0':0bias=128,lut=y='abs(val-128)'[edge];"
             f"[b]lut=y='if(lt(val,{c['dark_pixel']}),255,0)'[lo];"
             f"[c]lut=y='if(gte(val,{c['bright_pixel']}),255,0)'[hi];"
             "[edge][lo][hi]mergeplanes=0x001020:yuv444p,signalstats,metadata=print:file=-")
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(FF + ["-i", str(Path(path).resolve()), "-map", "0:V:0", "-vf",
                                    graph, "-f", "null", "-"], cwd=tmp, capture_output=True)
        require(proc.returncode == 0, proc.stderr.decode(errors="replace")[-600:])
        raw = (Path(tmp)/"stats.txt").read_text("utf8")
        masks = proc.stdout.decode()
    def values(log, key):
        return map(float, re.findall(key+r"=([\d.]+)", log))
    times = map(float, re.findall(r"pts_time:([-\d.e+]+)", raw))
    rows = list(zip(times, values(raw, "scd.score"), values(raw, "YAVG"), values(raw, "SATAVG"),
                    values(masks, "YAVG"), values(masks, "UAVG"), values(masks, "VAVG"), strict=True))
    require(rows, "没有 signalstats 帧")
    return rows


def summary(rows, c):
    require(rows, "没有可测帧")
    y, sat, edge, lo, hi = [mean(col) for col in list(zip(*rows))[2:]]
    flags = [(y < c["min_y"] or lo/255 > c["shadow_ratio"], "偏暗"),
             (hi/255 > c["highlight_ratio"], "过曝"), (sat < c["min_sat"], "发灰"),
             (edge < c["min_edge"], "发虚")]
    return dict(y=round(y, 3), sat=round(sat, 3), edge=round(edge, 3),
                shadows=round(lo/255, 5), highlights=round(hi/255, 5),
                tags=[name for bad, name in flags if bad], frames=len(rows))


def windows(rows, duration, c):
    cuts = [0] + [i for i, r in enumerate(rows) if i and r[1] >= c["scene_score"]]
    for a, b in zip(cuts, cuts[1:] + [len(rows)]):
        yield a, b, rows[a][0]-rows[0][0], rows[b][0]-rows[0][0] if b < len(rows) else duration


def lift_filter(y, c):
    gamma = min(c["max_gamma"], max(1.0, 1 + (c["target_y"]-y)/55))
    return ("hqdn3d=1.2:1:2:1.5,"
            f"lutyuv=y='max(val,min(val+{c['max_lift']},16+219*pow(clip((val-16)/219,0,1),1/{gamma})))'")


def render_lift(src, dest, shots, c):
    filters = []
    for shot in shots:
        if "偏暗" in shot["tags"]:
            enable = f":enable='between(n,{shot['first']},{shot['stop']-1})'"
            noise, curve = lift_filter(shot["y"], c).split(",", 1)
            filters.extend((noise+enable, curve+enable))
    if not filters:
        return False
    run(FF + ["-n", "-i", src, "-map", "0:V:0", "-map", "0:a?", "-vf",
              "scale=round(ih*dar/2)*2:ih:out_range=tv,setsar=1,format=yuv420p," + ",".join(filters),
              "-fps_mode", "passthrough", "-c:v", "libx264", "-crf", "15", "-c:a", "copy", dest])
    return True


def extract(path, out, indices):
    # Decode once across all cuts rather than seeking from frame zero for each scene.
    expr = "+".join(f"eq(n,{i})" for i in indices)
    run(FF + ["-y", "-i", path, "-map", "0:V:0", "-vf",
              f"select='{expr}',scale=round(ih*dar):ih,setsar=1",
              "-fps_mode", "passthrough", "-frames:v", len(indices), out/"still-%06d.png"])
    pics = {i:out/f"still-{j:06}.png" for j, i in enumerate(indices, 1)}
    require(all(pic.is_file() for pic in pics.values()), "缺少镜头原尺寸关键帧")
    return pics


def frame(path, index, dest):
    run(FF + ["-y", "-i", path, "-vf", f"select='eq(n,{index})',scale=round(ih*dar):ih,setsar=1",
              "-frames:v", "1", dest])
    require(dest.is_file(), "关键帧缺失")


def compare(before, after, dest):
    run(FF + ["-y", "-i", before, "-i", after, "-filter_complex",
              "[0:v]scale=540:-2[a];[1:v]scale=540:-2[b];[a][b]hstack", "-frames:v", "1", dest])


def analyze(path, out, grade=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    c = config()
    media = probe(path)
    rows = measure(path, c)
    shots = []
    spans = list(windows(rows, media["seconds"], c))
    groups = [sorted({min(b-1, a+int((b-a)*p)) for p in (.2, .5, .8)}) for a,b,_,_ in spans]
    pictures = extract(path, out, [n for group in groups for n in group])
    for i, (a, b, start, end) in enumerate(spans, 1):
        pics = [pictures[n] for n in groups[i-1]]
        shots.append(dict(scene=i, first=a, stop=b, start=round(start, 6), end=round(end, 6),
                          key=pics[len(pics)//2].name, key_hash=digest(pics[len(pics)//2]),
                          aesthetic=aesthetic.score(pics),
                          **summary(rows[a:b], c)))
    if grade:
        require(media["color"]["color_transfer"] not in ("arib-std-b67","smpte2084"),
                "请先将 HDR 素材全长还原为 Rec.709")
    if grade and render_lift(path, out/"lift.mov", shots, c):
        after = measure(out/"lift.mov", c)
        require(len(rows) == len(after), "调色帧数变化")
        for shot in shots:
            a, b = shot["first"], shot["stop"]
            shot["after"] = summary(after[a:b], c)
            shot["reserve"] = bool({"偏暗", "发虚", "过曝"} &
                                   set(shot["tags"]+shot["after"]["tags"]))
            if "偏暗" in shot["tags"]:
                pic = out/f"lift-{a}.png"
                frame(out/"lift.mov", (a+b)//2, pic)
                shot["compare"] = f"compare-{a}.png"
                compare(out/shot["key"], pic, out/shot["compare"])
    report = dict(config=c, shots=shots)
    write(out/"quality.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--grade", action="store_true", help="Write a full-length lift.mov when needed")
    return analyze(**vars(parser.parse_args()))


if __name__ == "__main__":
    cli(main)
