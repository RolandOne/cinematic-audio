import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import subprocess

from analyze import analyze
from cinema import pcm, voice
from library import library, score
from quality import inspect_audio
from revise import identity, revise


class Studio(unittest.TestCase):
    def test_recipes(self):
        recipes = library()["recipes"]
        self.assertGreaterEqual(len(recipes), 50)
        rng = np.random.default_rng(8)
        for name, layers in recipes.items():
            self.assertGreaterEqual(len(layers), 2)
            for layer in layers:
                wave = voice(layer, rng, ROOT)
                self.assertTrue(
                    np.isfinite(wave).all() and np.max(abs(wave)) > 0.01, name
                )

    def test_variations(self):
        sheet = json.loads((ROOT / "references/points.json").read_text())
        for style in library()["styles"]:
            takes = [score(sheet, style, k) for k in range(3)]
            self.assertEqual(len({json.dumps(t["events"]) for t in takes}), 3)
            self.assertEqual(takes[0], score(sheet, style))
            for t in takes:
                self.assertEqual([m[0] for m in t["marks"]], [1.25, 3.5, 5.75])

    def test_quality(self):
        a = np.sin(np.arange(48000) * 2 * np.pi * 440 / 48000)
        a[:12000] = 0
        qc = inspect_audio(np.stack([a, -a], axis=1))
        self.assertLess(qc["phase_correlation"], -0.99)
        self.assertGreater(qc["low_mid_high_fraction"][1], 0.99)
        self.assertEqual(qc["quiet_seconds"], [[0, 0.25]])

    def test_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cuts.mkv"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=black:s=96x54:r=24:d=1",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=white:s=96x54:r=24:d=1",
                    "-filter_complex",
                    "concat=n=2:v=1:a=0",
                    "-c:v",
                    "ffv1",
                    str(path),
                ],
                check=True,
            )
            sheet = analyze(path)
            self.assertEqual(sheet["frames"], 48)
            self.assertEqual(
                [(p["kind"], p["frame"], p["at"]) for p in sheet["points"]],
                [("cut", 24, 1.0)],
            )

    def test_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            path = ROOT / "references/example.json"
            spec = json.loads(path.read_text())
            times = [e["at"] for e in spec["events"]]
            times[1] += 0.125
            session = d / "session.json"
            session.write_text(
                json.dumps(
                    [
                        dict(
                            notes=[],
                            tracks=[
                                dict(name=t["name"], shift=0.01) for t in spec["tracks"]
                            ],
                            edits=[dict(id=identity(path), times=times)],
                        )
                    ]
                )
            )
            report = revise(path, session, d / "new")
            self.assertLess(report["max_sum_error"], 2e-6)
            self.assertEqual(len(pcm(d / "new/mix.wav")), 240000)
            self.assertAlmostEqual(
                json.loads((d / "new/score.json").read_text())["events"][1]["at"], 0.265
            )
