"""Test the whole video stream after processing, independent of timeline in/out points."""
import argparse
from common import cli, number, probe, require


def check(source, output, speed=1.0):
    a, b = probe(source), probe(output)
    expected = number(a["seconds"], "原片时长") / number(speed, "底片处理速度")
    actual = number(b["seconds"], "输出时长")
    tolerance = 0.5 / number(b["fps"], "输出帧率") + 0.00001
    require(abs(actual - expected) <= tolerance,
            f"全片时长不符，应为 {expected:.6f}s，实际 {actual:.6f}s，容差 {tolerance:.6f}s")
    return {"ok": True, "expected_seconds": expected, "actual_seconds": actual,
            "tolerance_seconds": tolerance}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--speed", type=float, default=1.0)
    return check(**vars(p.parse_args()))


if __name__ == "__main__":
    cli(main)
