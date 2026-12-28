"""Run from the repository root with python -m unittest discover -s tests."""
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(tool, *args, success=True):
    proc = subprocess.run([sys.executable, ROOT / "scripts" / (tool + ".py"), *args],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)
    if (proc.returncode == 0) != success or "Traceback" in proc.stderr:
        raise AssertionError(proc.stdout + proc.stderr)
    return proc.stdout + proc.stderr


class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "my show"
        run("setup_check", self.home, "ep01")
        self.out = self.home / "ep01"
        self.file = self.out / "episode.json"
        self.data = json.loads(self.file.read_text(encoding="utf8"))
        self.first = self.data["segments"][0]["shots"][0]

    def make(self, *args, success=True):
        self.file.write_text(json.dumps(self.data), encoding="utf8")
        return run("make_prompts", self.home, "ep01", *args, success=success)

    def test_export(self):
        self.make("all", "--strict")
        for name in ("剧本.md", "提示词.md", "试映.html", "字幕.srt", "剪辑表.csv"):
            self.assertEqual((self.out / name).read_bytes(), (ROOT / "examples/wheel/ep01" / name).read_bytes())
        rows = list(csv.reader(io.StringIO((self.out / "剪辑表.csv").read_text(encoding="utf-8-sig"))))
        self.assertEqual((len(rows), rows[-1][3]), (15, "00:00:45,000"))
        self.assertTrue(all(a[3] == b[2] for a,b in zip(rows[1:], rows[2:])))
        text = (self.out / "提示词.md").read_text(encoding="utf8").split("## 第 2 段")[1].split("## 第 3 段")[0]
        self.assertIn("仅有画外音", text)
        self.assertNotIn("refs/阿禾.jpg", text)
        self.assertIn("故事板 @图2", text)
        run("setup_check", self.home, "ep01")
        self.assertEqual(json.loads(self.file.read_text(encoding="utf8")), self.data)

    def test_retake(self):
        self.assertIn("--rows 2 --cols 3", self.make("panel", "5", "--seg", "2"))
        self.assertIn("6 12 补拍", self.make("patch", "4-4", "--seg", "2"))
        for args in [("patch","4-1"), ("panel","0"), ("patch","0-2")]:
            self.make(*args, "--seg", "1", success=False)

    def test_warnings(self):
        self.data["facts"][0]["checked"] = False
        self.first["lines"][0]["text"] = "不可靠的结论增加了90%，" * 5
        self.make("check")
        log = self.make("all","--strict",success=False)
        for warning in ["语速过快", "待核查", "没有关联证据"]:
            self.assertIn(warning, log)
        self.assertFalse((self.out / "剧本.md").exists())

    def test_invalid_input(self):
        for field, value in [("dur", 0), ("dur", 2.999), ("dur", float("nan")),
                             ("cast", []), ("cast", ["who"]), ("link", "推近")]:
            saved = self.first.copy()
            self.first[field] = value
            self.make("check", success=False)
            self.first.clear()
            self.first.update(saved)
        self.data["segments"][1]["entry"]="不同方位"
        self.assertIn("不一致",self.make("check",success=False))

    def test_multi_line_and_escaping(self):
        self.first["lines"] = [{"who":"hero","text":"甲甲"}, {"who":"guide","vo":True,"text":"乙"}]
        self.first["desc"] = "=2+3</script><img>"
        self.make("all", "--strict")
        self.assertIn("00:00:02,000 --> 00:00:03,000", (self.out / "字幕.srt").read_text(encoding="utf8"))
        self.assertNotIn("</script><img>", (self.out / "试映.html").read_text(encoding="utf8"))
        self.assertIn("'=2+3", (self.out / "剪辑表.csv").read_text(encoding="utf8"))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_media(self):
        clip = self.out / "clips/第1段.mp4"
        subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i","color=c=blue:s=160x90:r=30:d=1",
                        "-c:v","libx264",clip],check=True)
        merged = self.out / "merged.mp4"
        run("compile","concat",merged,clip,clip)
        for t in ["0","1"]:
            out = self.out / ("retake"+t+".mp4")
            run("compile","replace",merged,t,str(int(t)+1),clip,out)
            dur = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                                           "-of","csv=p=0",out])
            self.assertAlmostEqual(float(dur), 2, delta=.18)
        run("compile","replace",merged,"0","2",clip,out.with_name("bad.mp4"),success=False)
        self.assertIn("需要复核时长",run("review_clip",self.home,"ep01"))
        self.assertTrue((self.out / "review/第1段_帧.jpg").stat().st_size > 100)

