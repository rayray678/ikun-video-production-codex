"""Offline regressions for v2.3.1. All MCP captures below are synthetic."""
from copy import deepcopy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_workflow as base
import desktop_fixture as wire
import desktop
from common import PLAN, STATE, WORK, digest, read_json, write
import chatcut
import delivery_qa as qa
import preflight
import project_state as state
import storyboard
import timeline


class Guardrails(unittest.TestCase):
    def setUp(self):
        self.f = base.Workflow()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.addCleanup(self.f.tearDown)
        self.root = self.f.root

    def test_all_twelve_tools_required(self):
        expected = set(("create_project push_asset edit_track edit_item manage_timelines "
                        "target_project read_project get_active_project preview_timeline "
                        "inspect_item read_captions edit_captions").split())
        self.assertEqual(preflight.REQUIRED, expected)
        names = ["mcp__chatcut_desktop__" + k for k in expected]
        self.assertEqual(preflight.check_mcp(names), sorted(expected))
        for missing in expected:
            with self.subTest(tool=missing), self.assertRaisesRegex(ValueError, missing):
                preflight.check_mcp(sorted(expected - {missing}) + ["list_projects"])

    def test_new_failed_attempt_revokes_previous_gate(self):
        self.f.approve()
        previous = read_json(self.root/WORK/"preflight.json")
        with patch("preflight.local_version", return_value="test"), \
                patch("preflight.filters", return_value="test"), \
                patch("preflight.hyperframes", return_value="test"):
            self.assertFalse(preflight.collect(None)["ok"])
        with self.assertRaises(ValueError):
            state.gate(self.root)
        with self.assertRaises(ValueError):
            base.init_project.init(self.root, previous)
        base.init_project.init(self.root, base.mock_checks())
        self.assertTrue(state.gate(self.root)["approval"])

    def test_interrupt_and_failed_resume_invalidate(self):
        self.f.begin()
        valid = read_json(self.root/WORK/"preflight.json")
        preflight.begin_attempt()
        with self.assertRaises(ValueError):
            preflight.validate(valid)
        base.init_project.init(self.root, base.mock_checks())
        with self.assertRaises(ValueError):
            base.init_project.init(self.root, {"ok": False})
        with self.assertRaises(ValueError):
            state.load(self.root)

    def test_session_and_latest_success_only(self):
        first = base.mock_checks()
        with patch.dict(os.environ, CODEX_THREAD_ID="other-session"):
            with self.assertRaises(ValueError):
                preflight.validate(first)
        second = base.mock_checks()
        with self.assertRaises(ValueError):
            preflight.validate(first)
        preflight.validate(second)

    def test_interview_normal_replies_and_choices(self):
        self.f.begin()
        original = state.load(self.root)
        answers = ("和之前不一样，要明快", "默认竖屏不变", "用之前没用过的配色",
                   "跟上次相反，走冷色调", "按上次的节奏，但改成暖色", "不要随便，选暖色")
        for a in answers:
            for reply, choice in ((a, "明快"), ("1", a)):
                with self.subTest(reply=reply, choice=choice):
                    write(self.root/STATE, original)
                    state.interview(self.root, "style", "video", "风格？", reply, choice)
                    self.assertEqual(state.load(self.root)["styles"]["video"]["reply"], reply)

    def test_interview_pure_deferrals(self):
        self.f.begin()
        for a in ("按上次", "同上", "你定", "随便", "看着办", "都行", "无所谓", "照旧", "随你",
                  "四个风格按上次就行", " 随你吧！", "按上次，你定。", "你来决定吧", "默认"):
            for reply, choice in ((a, "暖色"), ("1", a)):
                with self.subTest(reply=reply, choice=choice), self.assertRaises(ValueError):
                    state.interview(self.root, "style", "video", "风格？", reply, choice)
        self.assertFalse(state.load(self.root)["styles"])

    def test_template_and_invalid_storyboard(self):
        self.f.prepared()
        path = self.root/PLAN
        valid = path.read_text("utf8")
        sample = Path(__file__).resolve().parents[1]/"references/storyboard-template.md"
        for bad in (sample.read_text("utf8"), valid.replace("clip-0001", "clip-9999"),
                    valid.replace("00:02", "00:00"), valid.replace("00:02", "00:03"),
                    valid.replace("00:02", "00:60"), valid.replace("色块", "<填入画面>"),
                    valid.replace("clip-0001", "clip-0001[00:02-00:04]"),
                    valid + valid.splitlines()[-1] + "\n"):
            with self.subTest(plan=bad[-100:]), self.assertRaises(ValueError):
                write(path, bad)
                state.update(self.root, "submit")

    def test_slow_motion_and_multi_panel(self):
        rec = [{"id": "clip-0001", "usable_seconds": 2, "media": {"seconds": 3}},
               {"id": "clip-0002", "usable_seconds": 4, "media": {"seconds": 4}}]
        text = ("## 9. 表\n|a|b|c|d|e|f|g|h|i|\n" + "|---"*9 + "|\n"
                "|01|00:00-00:04|分屏|无|大堂|clip-0001[00:01-00:03]@0.5x + clip-0002|自然|无|硬切|\n"
                "|END|00:04-00:06|卡|无|片尾|V2|原色|V2 整屏 HF-END|硬切|\n")
        self.assertEqual(storyboard.parse(text, rec)["01"][2], ["clip-0001", "clip-0002"])
        with self.assertRaises(ValueError):
            storyboard.parse(text.replace("0.5x", "1x"), rec)

    def set_script(self, suffix):
        self.f.prepared()
        state.update(self.root, "revise", "script")
        script = self.f.testdir / ("script" + suffix)
        write(script, "测试，正文")
        state.interview(self.root, "script", str(script))
        for key in state.STYLES:
            state.interview(self.root, "style", key, key+"？", "1", "暖色")
        path = self.root/PLAN
        write(path, path.read_text("utf8").replace("|无|色块|", "|测试，正文|色块|"))
        self.f.pick()
        return script

    def test_verbatim_before_submit(self):
        self.set_script(".txt")
        lock = self.root/WORK/"approved-copy.json"
        data = read_json(lock)
        data["captions"] = "测试,正文"
        write(lock, data)
        with self.assertRaisesRegex(ValueError, "逐字不符"):
            state.update(self.root, "submit")
        data["captions"] = "测试，\n正文"
        write(lock, data)
        self.assertTrue(state.update(self.root, "submit")["ok"])

    def test_approved_script_and_motion_table(self):
        self.set_script(".md")
        lock = self.root/WORK/"approved-copy.json"
        write(lock, dict(captions="测试，正文", hf={"HF-END": "落版原文"}))
        path = self.root/PLAN
        plan = (path.read_text("utf8") + "\n## 10. 动效\n|编号|轨道|时长|文案|动效|文件|\n"
                "|---|---|---|---|---|---|\n|HF-END|V3|4s|落版原文|淡入|end.mov|\n")
        write(path, plan)
        self.assertTrue(state.update(self.root, "submit")["ok"])
        for bad in (plan.replace("测试，正文", "测试,正文"), plan.replace("落版原文", "落版原字")):
            with self.assertRaises(ValueError):
                write(path, bad)
                state.update(self.root, "submit")

    def test_document_source_binding(self):
        src = self.set_script(".docx")
        lock = self.root/WORK/"approved-copy.json"
        data = read_json(lock)
        data["captions"] = "测试，正文"
        write(lock, data)
        with self.assertRaisesRegex(ValueError, "原文档"):
            state.update(self.root, "submit")
        data["transcript_source_sha256"] = digest(src)
        write(lock, data)
        write(self.root/WORK/"script-transcript.txt", "测试，正文")
        token = state.update(self.root, "submit")["revision"]
        write(self.root/WORK/"script-transcript.txt", "另一版")
        with self.assertRaises(ValueError):
            state.update(self.root, "approve", token, "批准")

    def test_chatcut_must_be_empty_and_bound_once(self):
        self.f.approve()
        target = wire.new_target()
        wire.created(self.root/chatcut.CREATED, target)
        with self.assertRaises(ValueError):
            chatcut.prepare(self.root, state.gate(self.root), "03_footage/"+self.f.clip.name)
        for change, frames, more in [({"timelineId": "another"}, 0, False), ({}, 60, False), ({}, 0, True)]:
            wire.capture(self.root/chatcut.EMPTY, {**target, **change}, frames=frames, more=more)
            with self.assertRaises(ValueError):
                chatcut.bind(self.root, state.gate(self.root), 30)
        wire.capture(self.root/chatcut.EMPTY, target, frames=0)
        chatcut.bind(self.root, state.gate(self.root), 30)
        self.assertEqual(state.update(self.root, "gate")["chatcut"], target)
        with self.assertRaises(ValueError):
            chatcut.bind(self.root, state.gate(self.root), 30)
        write(self.root/chatcut.CREATED, {**target, "projectId": "switched"})
        with self.assertRaises(ValueError):
            state.gate(self.root)

    def test_no_implicit_transcription(self):
        self.f.timeline_fixture()
        file = "03_footage/"+self.f.clip.name
        def request(consent=None):
            response = chatcut.prepare(self.root, state.gate(self.root), file, consent)
            wire.push(self.root, response, wire.new_target()["projectId"])
            chatcut.register(self.root, state.gate(self.root))
            return response["push_asset"]
        self.assertIs(request()["skipTranscription"], True)
        with self.assertRaises(ValueError):
            request("批准")
        self.assertIs(request(chatcut.CONSENT)["skipTranscription"], False)
        self.assertIs(request()["skipTranscription"], True)

    def test_failed_import_does_not_lock_project_or_reuse_consent(self):
        self.f.timeline_fixture()
        file = "03_footage/"+self.f.clip.name
        request = chatcut.prepare(self.root, state.gate(self.root), file, chatcut.CONSENT)
        path = self.root/request["save_response"]
        with self.assertRaises(ValueError):
            chatcut.prepare(self.root, state.gate(self.root), file)
        for raw in ({"assetId": "saved"}, {"isError": True, "status": "timeout"}):
            write(path, raw)
            with self.assertRaises(ValueError):
                chatcut.cancel_unimported(self.root, state.gate(self.root), "不得撤销")
        write(path, {"isError": True, "status": "failed"})
        chatcut.cancel_unimported(self.root, state.gate(self.root), "已核实失败没有导入")
        retry = chatcut.prepare(self.root, state.gate(self.root), file)
        self.assertTrue(retry["push_asset"]["skipTranscription"])

    def test_bad_timeline_never_passes(self):
        manifest, raw = self.f.timeline_fixture()
        bound = state.gate(self.root)
        used = {r["id"]: r for r in read_json(self.root/base.REVIEW) if r["used"]}
        path = self.root/manifest["readback"]
        target = chatcut.identity(bound["chatcut"])
        def check(capture):
            wire.capture(path, chatcut.identity(capture), capture["tracks"], more=capture.get("hasMore", False))
            timeline.verify(self.root, bound, manifest, path, used)
        check(raw)
        for change in (dict(projectId="foreign"), dict(timelineId="other"), dict(tracks=[]),
                       dict(tracks=raw["tracks"][2:]), dict(tracks=raw["tracks"][:1]), dict(hasMore=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check({**raw, **change})
        for field, value in (("id","0123456789"), ("trackId","0123456789"), ("assetId","0123456789"),
                             ("startFrame",1), ("durationFrames",0), ("durationFrames",8),
                             ("durationFrames",True), ("timelineId","0123456789")):
            broken = deepcopy(raw)
            broken["tracks"][0]["items"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                check(broken)
        for malformed in (dict(isError=True), dict(tracks=[dict(items=[dict(junk=True)])]),
                          dict(**target, tracks=raw["tracks"])):
            write(path, malformed)
            with self.assertRaises(ValueError):
                timeline.verify(self.root, bound, manifest, path, used)
        broken = deepcopy(raw)
        broken["tracks"][0]["items"][0]["durationFrames"] = 15
        manifest["v1"][0]["duration_frames"] = 15
        with self.assertRaisesRegex(ValueError,"批准分镜"):
            check(broken)

    def test_caption_display_text_and_layers(self):
        data, raw = self.f.timeline_fixture()
        bound = state.gate(self.root)
        used = {r["id"]: r for r in read_json(self.root/base.REVIEW) if r["used"]}
        path = self.root/data["readback"]
        data["captions"] = ["真实，字幕"]
        data["caption_readback"] = "05_work/_inspect/captions.json"
        cap = self.root/data["caption_readback"]
        target = chatcut.identity(bound["chatcut"])
        wire.captions(cap, target, data["captions"])
        timeline.verify(self.root, bound, data, path, used)
        import json
        body = json.loads(read_json(cap)["content"][0]["text"])
        for change in (dict(timelineId="wrong"), dict(page=dict(body["page"], nextOffset=42)),
                       dict(cards=[dict(body["cards"][0], text="真实,字幕")]),
                       dict(cards=[dict(body["cards"][0], hidden=True)])):
            write(cap, wire.response({**body, **change}))
            with self.assertRaises(ValueError):
                timeline.verify(self.root, bound, data, path, used)
        wire.captions(cap, target, data["captions"])
        raw["tracks"][0]["order"], raw["tracks"][1]["order"] = 1, 0
        wire.capture(path, target, raw["tracks"])
        with self.assertRaisesRegex(ValueError, "层级"):
            timeline.verify(self.root, bound, data, path, used)

    def test_import_receipt_cannot_be_swapped(self):
        manifest, raw = self.f.timeline_fixture()
        bound = state.gate(self.root)
        aid = manifest["v1"][0]["asset_id"]
        write(self.root/bound["chatcut"]["assets"][aid]["response"], {"assetId":"other"})
        self.assertFalse(qa.audit(self.root,"edit")["ok"])

    def test_review_requires_resolvable_evidence(self):
        manifest, _ = self.f.timeline_fixture()
        good = self.f.review_note("glyphs")
        self.assertTrue(qa.review_complete(self.root, manifest, good))
        for bad in ("x", True, {}, dict(good, passed=False), dict(good, result="x"), dict(good, object="占位"),
                    dict(good, evidence={"file": "../bad.png"}),
                    dict(good, evidence=dict(good["evidence"], readback="/tracks/99")),
                    dict(good, evidence=dict(good["evidence"], sha256="stale"))):
            with self.subTest(note=bad):
                self.assertFalse(qa.review_complete(self.root, manifest, bad))
        file = "05_work/_inspect/evidence.txt"
        write(self.root/file, "测试文件")
        note = dict(good, evidence={"file":file, "sha256":digest(self.root/file)})
        self.assertTrue(qa.review_complete(self.root, manifest, note))
        write(self.root/file, "变更")
        self.assertFalse(qa.review_complete(self.root, manifest, note))
        manifest["review"] = {key:"x" for key in qa.audit(self.root,"edit")["pending"]}
        write(self.root/qa.INPUT, manifest)
        self.assertEqual(qa.audit(self.root,"edit")["status"], "REVIEW_REQUIRED")

    def test_desktop_creation_first_block_only(self):
        target = wire.new_target()
        raw = wire.response(dict(**target, status="project-created", surface="chatcut-desktop"))
        raw["content"].append({"type": "text", "text": "Additional instructions are not evidence."})
        self.assertEqual(chatcut.identity(desktop.creation(raw)), target)
        for invalid in (target, dict(raw, isError=True), wire.response(dict(**target, status="opened"))):
            with self.assertRaises(ValueError):
                desktop.creation(invalid)

    def test_desktop_short_id_collision(self):
        full = "01234567-89ab-4321-abcd-123456789012"
        self.assertEqual(desktop.short(full), "0123456789")
        with self.assertRaisesRegex(ValueError, "冲突"):
            desktop.index_ids([full, full[:-1] + "3"])
        for invalid in ("123", "0123456789-extra", "id0123456789"):
            with self.assertRaises(ValueError):
                desktop.short(invalid)

    def test_desktop_push_file_and_transcription_proof(self):
        target = wire.new_target()
        source = self.f.testdir/"test.mov"
        write(source, "test")
        args = dict(projectId=target["projectId"], filePath=str(source), skipTranscription=True)
        prep = dict(push_asset=args, save_response="05_work/_inspect/push-test.json")
        wire.push(self.f.testdir, prep, target["timelineId"])
        entry = dict(file="test.mov", response=prep["save_response"], consent=None)
        self.assertEqual(chatcut.imported_asset(self.f.testdir, target, entry), target["timelineId"])
        for change in (dict(skipTranscription=False), dict(projectId="foreign"), dict(filePath="not-this.mov")):
            wire.request(self.f.testdir/prep["save_response"], "push_asset", {**args, **change})
            with self.assertRaises(ValueError):
                chatcut.imported_asset(self.f.testdir, target, entry)
        wire.request(self.f.testdir/prep["save_response"], "push_asset", args)
        raw = read_json(self.f.testdir/prep["save_response"])
        raw["structuredContent"]["failed"] = 1
        write(self.f.testdir/prep["save_response"], raw)
        with self.assertRaises(ValueError):
            chatcut.imported_asset(self.f.testdir, target, entry)

    def test_desktop_gap_is_not_media(self):
        example = ('V1 0123456789 video order=0\n  [0,120) gap\nV3 0987654321 video order=2\n'
                   '  [0,60) gap\n  [60,120) video 1111111111 placed "clip" asset 2222222222 src [0,2)')
        tracks = desktop.timeline_rows(example, 2, 3, 120)
        self.assertEqual(tracks[0]["items"], [])
        self.assertEqual(tracks[1]["items"][0]["durationFrames"], 60)
        for bad in (example.replace("gap", "unrecognized"), example.replace("60,120", "60,121"),
                    example.splitlines()[0]):
            with self.assertRaises(ValueError):
                desktop.timeline_rows(bad, 2, 3, 120)

    def test_desktop_captions_invisible_filtered_or_truncated(self):
        file = self.f.testdir/"caps.json"
        target = wire.new_target()
        wire.captions(file, target, ["一句。"])
        import json
        body = json.loads(read_json(file)["content"][0]["text"])
        body["cards"][0].update(displayText="显示。")
        self.assertEqual(desktop.caption_text(file, wire.response(body), target), ["显示。"])
        for change in (dict(captions=dict(body["captions"], visible=False)),
                       dict(page=dict(body["page"], hasMore=True)),
                       dict(page=dict(body["page"], total=3))):
            with self.assertRaises(ValueError):
                desktop.caption_text(file, wire.response(dict(body, **change)), target)
        wire.request(file, "read_captions", dict(**target, query="只读一条"))
        with self.assertRaises(ValueError):
            desktop.caption_text(file, wire.response(body), target)

    def test_desktop_inspect_batches_and_cross_check(self):
        path = self.f.testdir/"timeline.json"
        target = wire.new_target()
        tid = "4444444444"
        entries = [dict(id=f"{i:010x}", assetId="eeeeeeeeee", startFrame=i,
                        durationFrames=1, trackId=tid) for i in range(11)]
        wire.capture(path, target, [dict(id=tid, order=0, type="video", items=entries)])
        def read():
            return desktop.read_timeline(path, read_json(path), target, 30, [1080,1920], {})
        self.assertEqual(len(read()[0]["tracks"][0]["items"]), 11)
        last = path.with_suffix(".items-2.json")
        response = read_json(last)
        import json
        item = json.loads(response["content"][0]["text"])
        item["item"]["durationFrames"] = 2
        write(last, wire.response(item))
        with self.assertRaisesRegex(ValueError, "详情"):
            read()
        write(last, response)
        wire.request(last, "inspect_item", dict(target, projectId="another", itemIds=["000000000a"]))
        with self.assertRaises(ValueError):
            read()

    def test_desktop_project_and_preview_must_agree(self):
        path = self.f.testdir/"empty.json"
        target = wire.new_target()
        wire.capture(path, target, frames=0)
        raw = read_json(path)
        for change in ("projectId", "timelineId"):
            with self.assertRaises(ValueError):
                desktop.preview(path, raw, {**target, change:"unrelated"}, 30, [1080,1920])
        with self.assertRaises(ValueError):
            desktop.preview(path, raw, target, 24, [1080,1920])
        with self.assertRaises(ValueError):
            desktop.preview(path, raw, target, 30, [1920,1080])
        wire.request(path, "preview_timeline", dict(**target, tracks=["V1"]))
        with self.assertRaises(ValueError):
            desktop.preview(path, raw, target, 30, [1080,1920])
