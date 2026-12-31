"""Check decoded SDR frames, independently of declared transition labels."""
from statistics import mean
import subprocess
from pathlib import Path

from common import WORK, local, probe, require, run
import quality


def dark_band(band, limit):
    # Allow sparse subtitles across otherwise flat pillarboxes.
    if max(band) <= 24:
        return True
    center = sorted(band)[len(band)//2]
    return center <= limit and sum(abs(x-center) <= 6 for x in band) >= .92*len(band)


def border(frame, width, c):
    height = len(frame)//width
    x = max(1, round(c["border_fraction"]*width))
    y = max(1, round(c["border_fraction"]*height))*width
    sides = [b"".join(frame[i:i+x] for i in range(j, len(frame), width))
             for j in (0, width-x)]
    bands = [*sides, frame[:y], frame[-y:]]
    dark = [dark_band(band, c["border_y"]) for band in bands]
    return [name for i, name in enumerate(("左", "右", "上", "下"))
            if dark[i] and (dark[i ^ 1] or dark_band(bands[i], 24))]


def scan(path, width, height, c):
    # Bounded RAM even for long exports. No frame-rate conversion.
    size = width*height
    ys, borders = [], []
    args = quality.FF + ["-i", path, "-map", "0:V:0", "-vf",
                         f"scale={width}:{height}:out_range=tv,format=yuv420p,extractplanes=y",
                         "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
        try:
            while frame := proc.stdout.read(size):
                require(len(frame) == size, "合成预览帧损坏")
                sides = border(frame, width, c)
                if sides:
                    borders.append((len(ys), sides))
                ys.append(sum(frame)/size)
        finally:
            proc.stdout.close()
        require(proc.wait() == 0 and ys, "无法逐帧解码合成预览")
    return ys, borders


def transitions(v1, fps):
    by_shot = {}
    for item in v1:
        by_shot.setdefault(item["shot"], []).append(item)
    previous = []
    for items in sorted(by_shot.values(), key=lambda group: group[0]["start_frame"]):
        for item in items:
            a = item["start_frame"]
            overlaps = [(p, p["start_frame"]+p["duration_frames"]-a) for p in previous
                        if p["start_frame"]+p["duration_frames"] > a]
            t = item["transition"]
            if not overlaps:
                require(t == "cut", "回读无叠化重叠")
                continue
            require(t != "cut" and t["to"] == item["track"] and
                    any(p["track"] == t["from"] for p, _ in overlaps), "实际叠化与声明轨道不符")
            for _, n in overlaps:
                require(n <= fps*.5 and abs(n-t["overlap"]*fps) <= .5,
                        "回读叠化超过 0.5 秒或与声明不符")
        previous.extend(items)


def composite(path, data, fps, c, results):
    m = probe(path)
    w, h = data["canvas"]
    require((m["width"],m["height"]) == (w,h) and m["rotation"] == 0 and
            abs(m["fps"]-fps) < .001, "合成预览须匹配工程尺寸和恒定帧率")
    ys, borders = scan(path, 162 if w < h else 288, 288 if w < h else 162, c)
    visuals = data["v1"] + data["hf"]
    require(len(ys) == max(i["start_frame"]+i["duration_frames"] for i in visuals),
            "合成预览未覆盖完整画面或帧数不符")
    by_shot = {}
    for i in data["v1"]:
        a = i["start_frame"]
        by_shot[i["shot"]] = round(mean(ys[a:a+i["duration_frames"]]), 3)
    results["composite"] = dict(frames=len(ys), shot_y=by_shot, border_frames=len(borders),
                                first_borders=borders[:12])
    dark = [s for s,y in by_shot.items() if y < c["min_y"]]
    require(not dark and not borders, f"成片偏暗镜号 {dark}，大面积黑边或暗色条帧 {borders[:6]}")


def allowed(before, after, state, c):
    dark_style = state["styles"]["video"]["choice"].strip() == "电影感暗调"
    return after >= c["min_y"] and (dark_style or after+.5 >= before)


def graded(root, src, dest, card, item, state, c):
    root = Path(root).resolve()
    start, end = card["start"], card["end"]
    def stats(path, speed):
        rows = quality.measure(path, c)
        return quality.summary([r for r in rows if start <= (r[0]-rows[0][0])*speed < end], c)
    before = stats(src, 1)
    after = stats(dest, item["speed"]) if src != dest else before
    result = dict(before=before, after=after)
    if src != dest:
        name = f"{item['shot']}-{item['id']}"
        folder = local(root, WORK+"/_inspect")
        pics = []
        for key, path, speed in (("before", src, 1), ("after", dest, item["speed"])):
            pic = folder/(name+"-"+key+".png")
            run(quality.FF + ["-y", "-ss", (start+end)/2/speed, "-i", path, "-frames:v", 1, pic])
            pics.append(pic)
        dest_pic = folder/(name+"-compare.png")
        quality.compare(*pics, dest_pic)
        result["compare"] = str(dest_pic.relative_to(root))
    result["allowed"] = allowed(before["y"], after["y"], state, c)
    return result


def motion_frames(root, path, key):
    root = Path(root).resolve()
    folder = local(root, WORK+"/_inspect/motion")
    folder.mkdir(exist_ok=True)
    m = probe(path)
    frames = []
    for i, frac in enumerate((.1, .5, .9)):
        dest = folder/f"motion-{key}-{i}.png"
        t = min(frac*m["seconds"], max(0, m["seconds"]-1/m["fps"]))
        run(quality.FF + ["-y", "-ss", t, "-i", path, "-frames:v", 1, dest])
        require(dest.is_file(), "动效关键帧缺失")
        frames.append(str(dest.relative_to(root)))
    return frames
