"""Offline tests with generated local video fixtures. No MCP call, no actual delivery."""
from pathlib import Path
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import chatcut
import desktop_fixture as wire
import check_alpha
import check_copy
import check_duration
import check_orientation
import delivery_qa as qa
import init_project
import selection
import inspect_footage
import preflight
import project_state as state
from common import BRIEF, PLAN, REVIEW, WORK, digest, local, probe, read_json, run, write


def ff(*argv):
    run(["ffmpeg", "-nostdin", "-v", "error", "-n", *argv])


def generate(path, seconds=2):
    ff("-f", "lavfi", "-i", f"testsrc2=s=320x180:r=30:d={seconds}", "-c:v", "libx264",
       "-preset", "ultrafast", path)


def alpha(path, size="320x180", style="partial"):
    color = "0" if style != "opaque" else "1"
    effect = ",drawbox=w=140:h=140:x=0:y=0:c=white:t=fill:replace=1" if style == "partial" else ""
    ff("-f", "lavfi", "-i", f"color=black@{color}:s={size}:r=10:d=0.3,format=yuva444p10le{effect}",
       "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", path)


def mock_checks():
    # Test-only inputs, never installed as project evidence.
    checks = {k: {"ok": True, "evidence": sorted(preflight.REQUIRED) if k == "chatcut_desktop"
                  else "synthetic-test"} for k in preflight.CHECKS}
    return preflight.finish_attempt(preflight.begin_attempt(), checks)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.gettempdir()).resolve()
        self.testdir = self.base / ("ikun-unit-" + uuid4().hex)
        self.testdir.mkdir()
        # Never revoke a live Codex preflight while executing offline fixtures.
        env = patch.dict(os.environ, CODEX_THREAD_ID=uuid4().hex)
        tmp = patch("preflight.tempfile.gettempdir", return_value=str(self.testdir))
        env.start()
        tmp.start()
        self.addCleanup(env.stop)
        self.addCleanup(tmp.stop)
        self.root = self.testdir / "合成 测试"
        self.clip = self.testdir / "未命名 01.mp4"

    def tearDown(self):
        if self.testdir.resolve().parent == self.base and self.testdir.name.startswith("ikun-unit-"):
            shutil.rmtree(self.testdir)

    def begin(self):
        init_project.init(self.root, mock_checks())
        state.interview(self.root, "visual", "庭院")

    def pick(self):
        records = read_json(self.root/REVIEW)
        st = state.load(self.root)
        slots = [dict(shot="01", title="色块", candidates=[
            dict(id=r["id"],scene=1,composition="A",stability=18,match=8,reason="轮廓清楚",viewed=True)
            for r in records if not r.get("withdrawn")])]
        book = selection.build(self.root, st, records, slots)
        selection.accept(self.root, st, records, dict(version=book["version"],
                         picks=[dict(code="01-1", note="", reject=[], override=True)]))

    def prepared(self):
        self.begin()
        for name in state.STYLES:
            state.interview(self.root, "style", name, f"选择 {name}？", "1", "合成测试选项")
        generate(self.clip)
        alternative = self.testdir/"alt.mp4"
        generate(alternative, 1)
        res = inspect_footage.inspect(self.root, [self.clip, alternative])
        self.assertTrue(res["ok"], res)
        records = read_json(self.root/REVIEW)
        r = records[0]
        self.assertEqual(r["samples"], [0.2, 0.5, 0.9, 1.3, 1.7, 1.9])
        self.assertEqual(r["content"], "不确定")
        self.assertEqual(len(list((self.root/r["sheet"]).parent.glob("frame-*.png"))), 6)
        with self.assertRaises(ValueError):
            state.reviewed(self.root)
        r.update(viewed=True, used=True, content="测试色块", composition="A",
                 shake="平稳", window="0-2s", grey="否，测试源", usable_seconds=2)
        records[1].update(viewed=True, used=False, content="备用色块", composition="A",
                          shake="平稳", window="0-1s", grey="否，测试源", usable_seconds=1)
        write(self.root/REVIEW, records)
        self.pick()
        write(self.root / PLAN, "## 9. 分镜\n|镜号|时间|布局|字幕|画面|底片|色彩|动效|转场|\n"
              + "|---"*9 + "|\n|01|00:00-00:02|全屏|无|色块|clip-0001|原色|片尾|硬切|\n")
        write(self.root/BRIEF, "测试简报")
        write(self.root/WORK/"approved-copy.json", {"captions":"","hf":{"HF-END":"测试片尾"}})
        return state.update(self.root, "submit")["revision"]

    def approve(self):
        token = self.prepared()
        state.update(self.root, "approve", token, "批准这版分镜，开始执行")
        state.update(self.root, "copy")
        return token

    def test_missing_tool_stops_before_creating_folder(self):
        invalid = mock_checks()
        invalid["checks"]["chatcut_desktop"]["evidence"] = ["list_projects"]
        with self.assertRaises(ValueError):
            init_project.init(self.root, invalid)
        self.assertFalse(self.root.exists())

    def test_no_implicit_session_or_implicit_filter(self):
        with patch("preflight.run", return_value=" .. vidstabdetect V->V"):
            with self.assertRaises(ValueError):
                preflight.filters()
        with patch("preflight.local_version", return_value="test"), \
                patch("preflight.hyperframes", return_value="test"), \
                patch("preflight.filters", return_value="test"), \
                patch("preflight.codex_diagnostic", return_value={"count": 107}):
            self.assertFalse(preflight.collect(None, True)["ok"])

    def test_memory_and_agents_idempotent(self):
        self.root.mkdir()
        agents = self.root / "AGENTS.md"
        write(agents, "原有约定\n")
        shared = self.testdir / init_project.MEMORY
        write(shared, "同店记录")
        init_project.init(self.root, mock_checks(), shared)
        init_project.init(self.root, mock_checks())
        text = agents.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("原有约定"))
        self.assertIn("../.agents/rules/video-revision-memory.md", text)
        self.assertEqual(text.count(init_project.START), 1)
        self.assertEqual(shared.read_text(encoding="utf-8"), "同店记录")
        self.assertFalse((self.root / init_project.MEMORY).exists())

    def test_no_style_shortcuts(self):
        self.begin()
        self.assertEqual(state.update(self.root,"status")["next_style"],"video")
        for key, reply in (("motion", "确认"), ("video", "你定"), ("video", "按上次"),
                           ("video", "四个风格按上次就行")):
            with self.assertRaises(ValueError):
                state.interview(self.root, "style", key, "选择？", reply, "自选")
        self.assertFalse(state.load(self.root)["styles"])
        for name in state.STYLES[:3]:
            state.interview(self.root, "style", name, f"{name}？", "确认", "选项甲")
        with self.assertRaises(ValueError):
            inspect_footage.inspect(self.root, [self.clip])
        self.assertFalse(self.clip.exists())

    def test_script_change_restarts_confirmation(self):
        init_project.init(self.root, mock_checks())
        script = self.testdir/"文案.txt"
        write(script, "文案一")
        state.interview(self.root, "script", script)
        state.interview(self.root, "style", "video", "风格？", "1", "电影")
        with self.assertRaises(ValueError):
            state.interview(self.root, "visual", "错分支")
        state.update(self.root, "revise", "script")
        self.assertFalse(state.load(self.root)["styles"])

    def test_approval_rejects_wrong_version_and_silent_copy(self):
        token = self.prepared()
        for args in [("copy",), ("gate",), ("approve", token, "还没批准"), ("approve","abc","批准")]:
            with self.assertRaises(ValueError):
                state.update(self.root, *args)
        self.assertFalse(list((self.root/"03_footage").iterdir()))
        write(self.root / PLAN, "更改了方案")
        with self.assertRaises(ValueError):
            state.update(self.root, "approve", token, "批准")

    def test_approval_invalidation_and_safe_copy(self):
        token = self.prepared()
        state.update(self.root, "approve", token, "批准")
        original = self.root/"03_footage"/self.clip.name
        original.write_bytes(b"x"*self.clip.stat().st_size)
        result = state.update(self.root, "copy")
        copied = self.root / result["copies"]["clip-0001"]
        self.assertNotEqual(original, copied)
        self.assertEqual(digest(self.clip), digest(copied))
        self.assertEqual(state.update(self.root,"copy")["copies"],result["copies"])
        write(self.root/BRIEF, "文案或简报更新")
        with self.assertRaises(ValueError):
            state.gate(self.root)

    def test_source_modified_after_approval(self):
        self.approve()
        self.clip.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            state.gate(self.root)

    def test_rotation_and_geometry(self):
        generate(self.clip)
        out = self.testdir / "rotated.mp4"
        ff("-display_rotation", "90", "-i", self.clip, "-c", "copy", out)
        self.assertEqual(probe(out)["orientation"],"竖屏")
        with self.assertRaises(ValueError):
            check_orientation.check(out,self.clip,1,1)
        with self.assertRaises(ValueError):
            check_orientation.check(self.clip,self.clip,1,0.99)
        self.assertTrue(check_orientation.check(self.clip,self.clip,1,1)["ok"])

    def test_duration_speed(self):
        generate(self.clip)
        out = self.testdir / "full-speed.mp4"
        generate(out, 4)
        self.assertTrue(check_duration.check(self.clip,out,0.5)["ok"])
        with self.assertRaises(ValueError):
            check_duration.check(out,self.clip)
        with self.assertRaises(ValueError):
            check_duration.check(self.clip,out,0)

    def test_short_video_cannot_fake_six_frames(self):
        generate(self.clip, 0.1)
        with self.assertRaises(ValueError):
            inspect_footage.sample(self.clip, probe(self.clip), self.testdir)

    def test_alpha(self):
        for style in ("partial","opaque","empty"):
            movie = self.testdir / (style+".mov")
            alpha(movie,style=style)
            if style == "partial":
                self.assertTrue(check_alpha.check(movie,320,180)["ok"])
            else:
                with self.assertRaises(ValueError):
                    check_alpha.check(movie,320,180)

    def test_no_copy_normalization(self):
        self.assertTrue(check_copy.check("位置，甲","位置，\r\n甲")["ok"])
        for changed in ("位置,甲", "位 置，甲","位置，乙", "位置"):
            self.assertFalse(check_copy.check("位置，甲",changed)["ok"])

    def test_invalid_manifest_does_not_pass(self):
        self.root.mkdir()
        self.assertFalse(qa.audit(self.root,"final")["ok"])
        with self.assertRaises(ValueError):
            local(self.root,"../outside.txt")
        for item in ["dissolve",dict(type="opacity",overlap=0.3,opacity=[0,100],
                                    **{"from":"V1", "to":"V1a"})]:
            with self.assertRaises((ValueError, KeyError)):
                qa.transition(item)

    def timeline_fixture(self):
        token = self.approve()
        root = self.root
        work = root / WORK
        mov = "05_work/hyperframes-assets/end.mov"
        alpha(root / mov, "1080x1920")
        target = wire.new_target()
        wire.created(root/chatcut.CREATED, target)
        wire.capture(root/chatcut.EMPTY, target, frames=0)
        chatcut.bind(root, state.gate(root), 30)
        raw = dict(**target, tracks=[])
        manifest = dict(revision=token, project_id=target["projectId"], timeline_id=target["timelineId"],
                        new_empty=True, readback="05_work/_inspect/readback.json", canvas=[1080,1920],
                        v1=[], hf=[], captions=[], audio=[], chatcut_bgm=True, review={}, covers={})
        for role, group, start, frames, extra in [
            ("V1", "v1", 0, 60, dict(shot="01", id="clip-0001", file="03_footage/"+self.clip.name,
                                     speed=1, scaleX=1, scaleY=1, transition="cut")),
            ("V3", "hf", 51, 9, dict(id="HF-END", text="测试片尾", file=mov)),
            ("A2", "audio", 0, 60, dict(builtin=True))]:
            asset, track, item = (str(uuid4()) for _ in range(3))
            if "file" in extra:
                prep = chatcut.prepare(root, state.gate(root), extra["file"])
                self.assertTrue(prep["push_asset"]["skipTranscription"])
                wire.push(root, prep, asset)
                chatcut.register(root, state.gate(root))
            manifest[group].append(dict(track=role, track_id=track, item_id=item, asset_id=asset,
                                        start_frame=start, duration_frames=frames, **extra))
            raw["tracks"].append(dict(id=track, order=len(raw["tracks"]), type="audio" if group == "audio" else "video",
                                      items=[dict(id=item, assetId=asset, trackId=track,
                                                  startFrame=start, durationFrames=frames)]))
        wire.capture(root/manifest["readback"], target, raw["tracks"])
        manifest["composite"]="05_work/_inspect/composite.mp4"
        ff("-f","lavfi","-i","testsrc2=s=1080x1920:r=30:d=2","-preset","ultrafast",
           root/manifest["composite"])
        write(root/qa.INPUT, manifest)
        return manifest, raw

    def review_note(self, key):
        path = self.root/WORK/"_inspect/readback.json"
        return dict(passed=True, object="合成样本 " + key, result="离线测试已核对对应样本 " + key,
                    evidence=dict(readback="/content/0/text", sha256=digest(path)))

    def test_full_delivery_fixture_and_failed_readback(self):
        manifest, _ = self.timeline_fixture()
        root = self.root
        work = root / WORK
        result = qa.audit(root,"edit")
        self.assertEqual(result["status"],"REVIEW_REQUIRED",result)
        write(work / "publish-copy.md",
              "一份桂花酥，记录庭院里的下午茶时光\n在庭院坐一会，尝一口刚刚出炉的桂花酥\n从下午三点开始，坐在树下慢慢品一壶茶\n#甲 #乙 #丙 #丁 #戊\n你喜欢什么茶点？")
        for name,(w,h) in qa.COVERS.items():
            ff("-f","lavfi","-i",f"color=white:s={w}x{h}","-frames:v","1",work/"covers"/name)
            manifest["covers"][name]={"text":"仅供测试的封面","bounds":[[80,300,500,560]]}
        write(work/"covers/approved-copy.json",{name:"仅供测试的封面" for name in qa.COVERS})
        self.assertFalse(qa.audit(root,"final")["ok"])
        for stage in ("edit", "publish", "final"):
            report = qa.audit(root, stage)
            self.assertEqual(report["status"], "REVIEW_REQUIRED", report)
            manifest["review"].update({k:self.review_note(k) for k in report["pending"]})
            write(root/qa.INPUT,manifest)
            report = qa.audit(root,stage)
            self.assertTrue(report["ok"],report)
        write(root/qa.INPUT,manifest)
        report = qa.audit(root,"final")
        self.assertTrue(report["ok"],report)
        manifest["review"]["glyphs"]="未复核 TEST-ONLY"
        write(root/qa.INPUT,manifest)
        self.assertEqual(qa.audit(root,"final")["status"], "REVIEW_REQUIRED")
        manifest["review"]["glyphs"]=self.review_note("glyphs")
        manifest["covers"]["cover-portrait-9x16.png"]["bounds"][0][1]=0
        write(root/qa.INPUT,manifest)
        self.assertFalse(qa.audit(root,"final")["ok"])
        write(work/"_inspect/readback.json", {"project_id":"fixture-only","error":"timeout","tracks":[]})
        self.assertFalse(qa.audit(root,"edit")["ok"])
        self.assertEqual(read_json(work/"qa-final.json")["status"],"STALE")
        (work/"_inspect/readback.json").unlink()
        self.assertFalse(qa.audit(root,"edit")["ok"])

    def test_table_header_is_not_a_storyboard(self):
        token = self.prepared()
        self.assertEqual(state.update(self.root, "status")["submitted"], token)
        write(self.root / PLAN, "## 9. 分镜\n|素材|来源|选用|处理方式|\n")
        with self.assertRaises(ValueError):
            state.update(self.root,"submit")

    def test_user_can_withdraw_after_sample_failure(self):
        self.prepared()
        state.update(self.root,"revise","plan")
        short = self.testdir/"short.mp4"
        generate(short,0.1)
        self.assertFalse(inspect_footage.inspect(self.root,[short])["ok"])
        with self.assertRaises(ValueError):
            state.update(self.root,"submit")
        inspect_footage.inspect(self.root,[], "clip-0003", "用户已确认撤回短片")
        self.assertTrue(state.update(self.root,"submit")["ok"])

    def test_bad_readback(self):
        path = self.testdir/"readback.json"
        for raw in [dict(project_id="p", tracks=[]),dict(project_id="p",tracks=[{"clips":[]}]),
                    dict(project_id="pp",tracks=[{"clips":[1]}]),
                    dict(project_id="p",isError=True,tracks=[{"clips":[1]}])]:
            write(path,raw)
            with self.assertRaises(ValueError):
                qa.timeline.validate_readback(path, dict(projectId="p", timelineId="tl"))

    def test_verified_workspace_copy_survives_offline_source(self):
        self.approve()
        self.clip.unlink()
        self.assertTrue(state.update(self.root,"copy")["reused"])
        (self.root / state.load(self.root)["copies"]["clip-0001"]).write_bytes(b"wrong bytes")
        with self.assertRaises(ValueError):
            state.gate(self.root)

    def test_approval_cannot_be_reused_after_copy_text_changes(self):
        self.approve()
        write(self.root/WORK/"approved-copy.json", {"captions":"","hf":{"HF-END":"新片尾"}})
        with self.assertRaises(ValueError):
            state.gate(self.root)

    def test_cross_track_bounds(self):
        item = {"type":"opacity","from":"V1","to":"V1b","opacity":[0,100]}
        for seconds in (0.4,0.5):
            qa.transition(dict(item,overlap=seconds))
        for seconds in (0.39,0.51,0.8,0.81):
            with self.assertRaises(ValueError):
                qa.transition(dict(item,overlap=seconds))
        with self.assertRaises(ValueError):
            qa.transition(dict(item,overlap=0.5,to="V1"))


if __name__ == "__main__":
    unittest.main()
