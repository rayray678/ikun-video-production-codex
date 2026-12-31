"""Synthetic fixtures only. No network, model downloads or Desktop interaction."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import aesthetic
import check_alpha
import picture_qa
import preflight
import project_state
import quality
import selection
import storyboard
import test_workflow as base
from common import PLAN, REVIEW, read_json, write


class Quality(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_tags_and_no_lift_of_bright(self):
        for name, vf, tag in [("good","null",None), ("dark","eq=brightness=-0.28","偏暗"),
                              ("bright","eq=brightness=0.42","过曝"), ("grey","hue=s=0.05","发灰"),
                              ("soft","gblur=sigma=14","发虚")]:
            with self.subTest(name=name):
                path = self.root/(name+".mp4")
                base.ff("-f","lavfi","-i","testsrc2=s=540x960:d=0.5:r=20","-vf",vf,path)
                q = quality.analyze(path,self.root/name,grade=True)["shots"][0]
                self.assertEqual(q["tags"], [tag] if tag else [])
                score = selection.rank(q, dict(composition="A",stability=20,match=10))
                if name == "dark":
                    self.assertGreater(q["after"]["y"],q["y"])
                    self.assertIn("偏暗",q["after"]["tags"])
                    self.assertTrue((self.root/name/q["compare"]).exists())
                else:
                    self.assertNotIn("after", q)
                if name in ("dark","soft","bright"):
                    self.assertFalse(score["eligible"])
                self.assertFalse(selection.rank(q, dict(composition="C",stability=20,match=10))["eligible"])

    def test_interview_and_floor(self):
        def check(style, y):
            state = dict(styles=dict(video=dict(choice=style)))
            return picture_qa.allowed(145, y, state, quality.config())
        self.assertFalse(check("电影感",115))
        self.assertFalse(check("不要电影感暗调",115))
        self.assertTrue(check("电影感暗调",115))
        self.assertFalse(check("电影感暗调",85))

    def test_cut_and_lift_windows(self):
        path = self.root/"cut.mp4"
        base.ff("-f","lavfi","-i","color=c=black:s=320x180:d=0.6:r=10",
                "-f","lavfi","-i","color=c=white:s=320x180:d=0.6:r=10",
                "-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0",path)
        shots = quality.analyze(path,self.root,grade=True)["shots"]
        self.assertEqual([q["frames"] for q in shots],[6,6])
        self.assertAlmostEqual(shots[1]["after"]["y"],shots[1]["y"],delta=.5)

    def test_model_optional_and_fallback(self):
        with patch("aesthetic.backends",return_value=[]):
            self.assertIn("仅客观",aesthetic.score([])["status"])
        with patch("aesthetic.backends",return_value=["LAION","NIMA"]), \
             patch("aesthetic.subprocess.run",side_effect=[OSError(),Mock(stdout=b"[4,5,9]")]):
            result = aesthetic.score(["a","b","c"])
            self.assertEqual((result["mean"], result["peak"],result["status"]),(6,9,"NIMA"))

    def test_preflight_order_and_duplicate(self):
        with patch("preflight.Path.home",return_value=self.root), \
             patch.dict(os.environ,CODEX_HOME=str(self.root/"custom")):
            for i, name in enumerate(("custom",".codex",".agents")):
                path = self.root/name/"skills/hyperframes/SKILL.md"
                write(path,"---\nname: hyperframes\n---\nbody")
                found = preflight.hyperframes()
                self.assertEqual(found["path"],str(path.resolve()))
                self.assertEqual(bool(found["warnings"]),i>0)

    def test_border_black_green_and_one_bad_frame(self):
        c = quality.config()
        for shade in (16,42):
            frame = (bytes([shade])*10+bytes([140])*80+bytes([shade])*10)*100
            self.assertEqual(picture_qa.border(frame,100,c),["左","右"])
        path = self.root/"bars.mp4"
        base.ff("-f","lavfi","-i","testsrc2=s=288x162:d=1:r=10","-vf",
                "drawbox=x=0:y=0:w=40:h=ih:color=black:t=fill:enable='eq(n,4)'",path)
        ys, issues = picture_qa.scan(path,288,162,c)
        self.assertEqual(len(ys),10)
        self.assertEqual(issues,[(4,["左"])])

    def test_composite_too_dark(self):
        path = self.root/"dark.mp4"
        base.ff("-f","lavfi","-i","testsrc2=s=288x162:d=1:r=10","-vf","eq=brightness=-0.3",path)
        data = dict(canvas=[288,162],hf=[],v1=[dict(shot="01",start_frame=0,duration_frames=10)])
        results = {}
        with self.assertRaisesRegex(ValueError,"偏暗"):
            picture_qa.composite(path,data,10,quality.config(),results)
        self.assertLess(results["composite"]["shot_y"]["01"],100)

    def test_actual_overlap(self):
        t = {"type":"opacity","from":"V1","to":"V1b","opacity":[0,100],"overlap":.5}
        a = dict(shot="01",start_frame=0,duration_frames=60,transition="cut",track="V1")
        b = dict(shot="02",start_frame=45,duration_frames=60,transition=t,track="V1b")
        picture_qa.transitions([a,b],30)
        for bad in (dict(b,start_frame=44),dict(b,transition="cut")):
            with self.assertRaises(ValueError):
                picture_qa.transitions([a,bad],30)

    def test_v2_limit_and_no_overlap(self):
        plan = ("## 9. 表\n|a|b|c|d|e|f|g|h|i|\n" + "|---"*9 + "|\n"
                "|01|00:00-00:02|卡|无|片尾|V2|原色|V2 整屏 HF-END|硬切|\n")
        storyboard.parse(plan,[])
        for bad in (plan.replace("00:02","00:03"),plan.replace("整屏","")):
            with self.assertRaises(ValueError):
                storyboard.parse(bad,[])

    def test_approved_card(self):
        path = self.root/"card.mov"
        base.alpha(path,style="opaque")
        self.assertEqual(check_alpha.check(path,320,180,card=True)["alpha_frames"],3)
        transparent = self.root/"transparent.mov"
        base.alpha(transparent)
        with self.assertRaises(ValueError):
            check_alpha.check(transparent,320,180,card=True)

    def test_one_opaque_frame(self):
        path = self.root/"overlay.mov"
        base.ff("-f","lavfi","-i","color=black@0:s=320x180:d=0.4:r=10,format=yuva444p10le,"
                "drawbox=w=80:h=60:x=0:y=0:c=white:t=fill:replace=1,"
                "drawbox=w=iw:h=ih:x=0:y=0:c=white:t=fill:replace=1:enable='eq(n,1)'",
                "-c:v","prores_ks","-profile:v","4","-pix_fmt","yuva444p10le",path)
        with self.assertRaisesRegex(ValueError,"整屏"):
            check_alpha.check(path,320,180)


class WebGate(unittest.TestCase):
    def setUp(self):
        f = base.Workflow()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.addCleanup(f.tearDown)
        f.prepared()
        self.root = f.root
        project_state.update(self.root,"revise","plan")

    def test_submit_without_web_result(self):
        (self.root/selection.RESULT).unlink()
        with self.assertRaisesRegex(ValueError,"网页选片"):
            project_state.update(self.root,"submit")

    def test_stale_missing_and_rejected(self):
        result = read_json(self.root/selection.RESULT)
        for bad in (dict(result,version="old"),dict(result,picks=[]),
                    dict(result,picks=[dict(code="01-1",note="",reject=["01-1"])])):
            write(self.root/selection.RESULT,bad)
            with self.assertRaises(ValueError):
                project_state.update(self.root,"submit")

    def test_changed_candidate_page_and_wrong_segment(self):
        book = read_json(self.root/selection.BOOK)
        book["slots"][0]["cards"][0]["reason"] = "changed"
        write(self.root/selection.BOOK, book)
        with self.assertRaisesRegex(ValueError,"过期"):
            project_state.update(self.root,"submit")
        book["slots"][0]["cards"][0]["start"] = .5
        book["version"] = selection.version(book)
        write(self.root/selection.BOOK, book)
        result = read_json(self.root/selection.RESULT)
        result["version"] = book["version"]
        write(self.root/selection.RESULT,result)
        plan = (self.root/PLAN).read_text("utf8").replace("clip-0001","clip-0001[00:00-00:02]")
        write(self.root/PLAN,plan)
        with self.assertRaisesRegex(ValueError,"超出选定镜头"):
            project_state.update(self.root,"submit")

    def test_user_choice_beats_score(self):
        result = read_json(self.root/selection.RESULT)
        result["picks"][0].update(code="01-2",note="用户选择第二条")
        selection.accept(self.root,project_state.load(self.root),read_json(self.root/REVIEW),result)
        with self.assertRaises(ValueError):
            project_state.update(self.root,"submit")
        plan = (self.root/PLAN).read_text("utf8").replace("0001","0002").replace("00:02","00:01")
        write(self.root/PLAN,plan)
        self.assertTrue(project_state.update(self.root,"submit")["ok"])
