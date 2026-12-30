"""Compare rotated display geometry and timeline scale. Never stretch to canvas."""
import argparse
from fractions import Fraction
import math
from common import cli, probe, number, require


def check(source, output, scale_x, scale_y, *, native=False):
    a, b = probe(source), probe(output)
    number(scale_x, "scaleX")
    number(scale_y, "scaleY")
    require(math.isclose(scale_x, scale_y, rel_tol=1e-8), "时间轴非等比缩放")
    if not native:
        require(b["rotation"] == 0 and b["sar"] == "1:1", "底片旋转未归零或 SAR 未确认为 1:1")
    require(Fraction(a["dar"]) == Fraction(b["dar"]), "显示比例变化，禁止拉伸")
    return {"ok": True, "orientation": a["orientation"], "dar": a["dar"], "scale": scale_x}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--scale-x", type=float, required=True)
    p.add_argument("--scale-y", type=float, required=True)
    return check(**vars(p.parse_args()))


if __name__ == "__main__":
    cli(main)
