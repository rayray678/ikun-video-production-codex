"""Shared local I/O. Paths in a delivery manifest are relative to one project."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid
from fractions import Fraction

SKILL = Path(__file__).resolve().parents[1]
WORK = "05_work"
STATE = WORK + "/production-state.json"
REVIEW = WORK + "/_inspect/footage-audit.json"
PLAN = WORK + "/storyboard-plan.md"
BRIEF = WORK + "/project-brief.md"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(s):
    return (isinstance(s, str) and bool(s.strip()) and
            not any(word in s.casefold() for word in
                    ("不确定", "待确认", "待复核", "待检查", "未确认", "未复核",
                     "未检查", "未通过", "未完成", "待填写", "todo", "pending")))


def invalidate(root, stages=("edit", "publish", "final")):
    for stage in stages:
        path = local(root, WORK + f"/qa-{stage}.json")
        if path.is_file():
            write(path, {"ok": False, "status": "STALE", "stage": stage,
                         "reason": "审批或前序验收已变化，须重新验收"})


def number(x, name, *, positive=True):
    require(type(x) in (float, int) and math.isfinite(x) and
            (x > 0 if positive else x >= 0), f"{name} 数值无效")
    return x


def local(root, rel):
    base = Path(root).resolve()
    part = Path(rel)
    require(not part.anchor and ".." not in part.parts, f"必须用项目相对路径 {rel}")
    p = (base / part).resolve()
    require(p.is_relative_to(base) and p != base, f"越出项目目录 {rel}")
    return p


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    tmp = path.parent / (".ikun-" + uuid.uuid4().hex + ".tmp")
    try:
        with tmp.open("xb") as f:
            f.write(content.encode("utf-8"))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(args, timeout=None):
    cmd = [str(a) for a in args]
    p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=timeout, encoding="utf-8", errors="replace")
    require(p.returncode == 0, f"{cmd[0]} 失败 {p.stderr[-600:]}")
    return p.stdout


def probe(file):
    """Use the video stream duration, not the duration of a longer audio track."""
    p = Path(file).resolve(strict=True)
    data = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "V:0",
                           "-show_streams", "-of", "json", p]))
    require(data.get("streams"), f"{p.name} 无视频流")
    s = data["streams"][0]
    w, h = int(s["width"]), int(s["height"])
    a = next((d["rotation"] for d in s.get("side_data_list", []) if "rotation" in d),
             s.get("tags", {}).get("rotate", 0))
    rot = float(a) % 360
    require(rot in (0, 90, 180, 270), f"不确定的旋转角度 {rot}")
    sar = s.get("sample_aspect_ratio", "N/A")
    # Containers may omit square SAR on originals. Do not certify it on exports.
    ratio = Fraction(sar.replace(":", "/")) if sar not in ("N/A", "0:1") else Fraction(1)
    require(ratio > 0, "像素比例无效")
    dar = Fraction(w, h) * ratio
    if rot in (90, 270):
        dar = 1 / dar
    fps = next((float(Fraction(s[k])) for k in ("avg_frame_rate", "r_frame_rate")
                if s.get(k) not in (None, "0/0", "N/A", "0/1")), None)
    duration = s.get("duration")
    if duration in (None, "N/A") and fps:
        times, last = frame_times(p, fps)
        duration = times[-1] + last - times[0]
    return dict(width=w, height=h, rotation=rot, sar=sar, dar=str(dar),
                orientation="竖屏" if dar < 1 else "横屏" if dar > 1 else "方形",
                fps=fps, seconds=float(duration) if duration else None,
                codec=s.get("codec_name"), profile=s.get("profile"), pixel=s.get("pix_fmt"),
                color={k:s.get(k) for k in ("color_space", "color_transfer", "color_primaries")})


def frame_times(path, fps):
    """Decoded frame order corresponds to n in ffmpeg's select filter, including VFR."""
    args = ["ffprobe", "-v", "error", "-select_streams", "V:0", "-show_frames",
            "-show_entries", "frame=best_effort_timestamp_time,duration_time,pkt_duration_time",
            "-of", "compact=p=0", Path(path).resolve()]
    times, last = [], None
    for line in run(args).splitlines():
        fields = dict(part.split("=", 1) for part in line.split("|") if "=" in part)
        if "best_effort_timestamp_time" in fields:
            times.append(float(fields["best_effort_timestamp_time"]))
            last = fields.get("duration_time", fields.get("pkt_duration_time"))
    require(times and all(math.isfinite(t) for t in times) and
            all(b >= a for a, b in zip(times, times[1:])), "时间戳缺失或乱序，需人工核对")
    last = float(last) if last not in (None, "N/A") else 0
    return times, last if last > 0 else 1 / fps


def cli(main):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        result = main()
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        if isinstance(result, dict) and result.get("ok") is False:
            sys.exit(1)
    except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError,
            subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        sys.exit(1)
