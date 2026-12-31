"""Probe local dependencies and the current client's advertised MCP tools, read-only."""
import argparse
import aesthetic
import hashlib
import tempfile
import uuid
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import threading
from common import cli, read_json, require, run, write

REQUIRED = {
    "create_project", "push_asset", "edit_track", "edit_item", "manage_timelines",
    "target_project", "read_project", "get_active_project", "preview_timeline",
    "inspect_item", "read_captions", "edit_captions",
}
SCHEMA = "ikun-preflight/2"
CHECKS = {"ffmpeg", "ffprobe", "libvidstab", "node", "npm", "npx", "hyperframes", "chatcut_desktop"}


def check_mcp(names):
    require(isinstance(names, list) and all(isinstance(k, str) for k in names),
            "需要当前 Codex 会话的 ChatCut 工具名称数组")
    bare = {k.removeprefix("mcp__chatcut_desktop__") for k in names}
    missing = REQUIRED - bare
    require(not missing, "未发现 " + ", ".join(sorted(missing)))
    return sorted(REQUIRED)


def codex_diagnostic():
    """Probe a NEW Codex instance, never use this to certify the caller's session."""
    p = subprocess.Popen(["codex", "app-server", "--stdio"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    timer = threading.Timer(35, p.kill)
    timer.start()
    def send(method, params, request=None):
        payload = {"method": method, "params": params}
        if request:
            payload["id"] = request
        p.stdin.write(json.dumps(payload) + "\n")
        p.stdin.flush()
        if request:
            for line in p.stdout:
                r = json.loads(line)
                if r.get("id") == request:
                    require("result" in r, "Codex 无法列出工具")
                    return r["result"]
            raise ValueError("Codex 连接中断")
    try:
        send("initialize", {"clientInfo": {"name": "ikun_preflight", "version": "2.3.2"}}, 1)
        send("initialized", {})
        result = send("mcpServerStatus/list", {"serverName": "chatcut_desktop",
                      "detail": "toolsAndAuthOnly"}, 2)
        for entry in result["data"]:
            if entry["name"] == "chatcut_desktop":
                t = entry["tools"]
                names = list(t) if isinstance(t, dict) else [v["name"] for v in t]
                return {"count": len(names), "available": check_mcp(names)}
        raise ValueError("服务未注册")
    finally:
        timer.cancel()
        if p.poll() is None:
            p.terminate()
        p.wait(timeout=5)
        p.stdin.close()
        p.stdout.close()


def local_version(tool):
    exe = tool + ".cmd" if os.name == "nt" and tool in ("npm", "npx") else tool
    path = shutil.which(exe)
    require(path, f"找不到 {exe}")
    output = run([path, "-version" if tool.startswith("ff") else "--version"], 15)
    first = output.splitlines()[0]
    if tool == "node":
        require(tuple(map(int, first.lstrip("v").split(".")[:2])) >= (22, 19), "Node.js 版本太低")
    return first


def filters():
    text = run(["ffmpeg", "-hide_banner", "-filters"], 15)
    for name in ("vidstabdetect", "vidstabtransform"):
        require(re.search(r"\b" + name + r"\b", text), f"缺少 {name}")
    return "vidstabdetect + vidstabtransform"


def hyperframes():
    roots = [Path.home()/".agents", Path.home()/".codex"]
    if os.getenv("CODEX_HOME"):
        roots.append(Path(os.environ["CODEX_HOME"]))
    paths = list(dict.fromkeys((root/"skills/hyperframes/SKILL.md").resolve() for root in roots))
    found = [p for p in paths if p.is_file()]
    for path in found:
        try:
            parts = path.read_text(encoding="utf-8-sig").split("---", 2)
        except (OSError, UnicodeError):
            continue
        if len(parts) == 3 and re.search(r'(?m)^name:\s*["\x27]?hyperframes["\x27]?\s*$',
                                        parts[1]) and parts[2].strip():
            return dict(path=str(path), warnings=["重复安装 " + ", ".join(map(str, found))]
                        if len(found) > 1 else [])
    raise ValueError("HyperFrames 入口缺失或无效 " + ", ".join(map(str, paths)))


def session_key():
    identity = os.getenv("CODEX_THREAD_ID") or os.getenv("CODEX_SESSION_ID") or os.getenv("IKUN_SESSION_ID")
    require(identity and identity.strip(), "缺少本次会话标识，请从当前 Codex 会话重新预检")
    key = [identity, os.getenv("CODEX_SESSION_ID"), os.getenv("CODEX_MCP_PARENT_PID")]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def receipt():
    return Path(tempfile.gettempdir()) / "ikun-video-production" / (session_key() + ".json")


def begin_attempt():
    # Revoke the previous run before launching any probe, including probes that may crash.
    run_id = uuid.uuid4().hex
    write(receipt(), {"run": run_id, "ok": False})
    return run_id


def finish_attempt(run_id, checks):
    report = dict(schema=SCHEMA, session=session_key(), run=run_id, checks=checks,
                  ok=set(checks) == CHECKS and all(c["ok"] for c in checks.values()))
    require(read_json(receipt())["run"] == run_id, "已启动另一轮预检，请使用最新结果")
    write(receipt(), report)
    return report


def validate(report):
    require(report.get("ok") is True and report.get("schema") == SCHEMA
            and set(report.get("checks", {})) == CHECKS, "请先通过 Phase 0 全部预检")
    for item in report["checks"].values():
        require(item.get("ok") is True and item.get("evidence"), "预检证据缺失")
    check_mcp(report["checks"]["chatcut_desktop"]["evidence"])
    require(report.get("session") == session_key() and receipt().is_file(),
            "预检已过期或来自其他会话，请重新预检并接续项目")
    latest = read_json(receipt())
    require(all(report.get(k) == latest.get(k) for k in ("schema", "run", "session", "ok", "checks"))
            and latest.get("run"), "预检失败或已更新，请以本次通过的结果重新建档或接续")


def collect(session_tools=None, diagnose=False, *, diagnostic_only=False):
    run_id = None if diagnostic_only else begin_attempt()
    checks = {}
    def check(key, fn, repair):
        try:
            checks[key] = {"ok": True, "evidence": fn()}
        except (OSError, ValueError, IndexError, KeyError, TypeError, subprocess.SubprocessError) as e:
            checks[key] = {"ok": False, "error": str(e), "repair": repair}
    ff = "从 https://ffmpeg.org/download.html 安装含 FFprobe 和 libvidstab 的完整构建并配置 PATH"
    for k in ("ffmpeg", "ffprobe", "node", "npm", "npx"):
        check(k, lambda: local_version(k), ff if k.startswith("ff") else
              "安装含 npm 的 Node.js LTS 22.19+ 并重开终端")
    check("libvidstab", filters, ff)
    check("hyperframes", hyperframes, "运行 npx hyperframes skills update 后新开对话")
    def session():
        require(session_tools, "未提供当前会话工具清单")
        return check_mcp(read_json(session_tools))
    check("chatcut_desktop", session, "安装并登录 ChatCut Desktop，连接 Codex 后新开会话，传入该会话实测工具清单")
    result = (finish_attempt(run_id, checks) if run_id else
              {"schema": SCHEMA, "checks": checks, "ok": False})
    try:
        result["optional_aesthetic"] = aesthetic.notice()
    except Exception:
        result["optional_aesthetic"] = "仅客观数据，未能检查可选模型"
    if diagnose:
        try:
            result["separate_codex_only"] = codex_diagnostic()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            result["separate_codex_only"] = {"error": str(exc)}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--session-tools", type=Path, help="JSON array of current chatcut_desktop tool names")
    p.add_argument("--diagnose-codex", action="store_true")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = collect(args.session_tools, args.diagnose_codex,
                     diagnostic_only=args.diagnose_codex and not args.session_tools and not args.out)
    if args.out:
        write(args.out, result)
    return result


if __name__ == "__main__":
    cli(main)
