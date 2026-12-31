import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import generate as g

ROOT = Path(g.__file__).resolve().parent


class Cases(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "sweep.json").read_text())

    def test_order(self):
        rows = g.plan(self.config)
        self.assertEqual([r["expected_V_m"] for r in rows], [750000, 500000]*2)
        self.assertEqual(len(set(r["model"] for r in rows)), 4)

    def test_signed_positions(self):
        self.config["centre_x_um"] = [-.4, .4]
        rows = g.plan(self.config)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[0]["centre_x_um"], -rows[1]["centre_x_um"])

    def test_field_scaling(self):
        self.config["field_MV_m"] = [2]
        self.assertEqual(g.plan(self.config)[0]["expected_V_m"], 1500000)

    def test_invalid_axis(self):
        for v in [[], [False], [1, 1.0], [float("inf")], [float("nan")], ["1"], [-1], [2]]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                g.plan(dict(self.config, radius_um=v))

    def test_extra_key(self):
        with self.assertRaises(ValueError):
            g.plan(dict(self.config, typo=[1]))

    def test_large_plan(self):
        with self.assertRaises(ValueError):
            g.plan(dict(self.config, centre_x_um=[j/1000 for j in range(100)]))

    def test_command(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "new folder"
            cmd = [sys.executable, str(ROOT / "generate.py"), "plan", "--out", str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            report = out / "manifest.csv"
            before = report.read_bytes()
            with report.open(newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 4)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(before, report.read_bytes())


class Collection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        (self.out / "blank").mkdir()
        (self.out / "work").mkdir()
        self.rows = g.plan(json.loads((ROOT / "sweep.json").read_text()))[:1]
        self.model = self.out / "work/case_1.mph"
        self.model.write_bytes(b"synthetic")
        self.marker = self.model.with_suffix(".check")

    def test_build(self):
        self.marker.write_text("OK")
        g.collect(self.out, self.rows, False)
        self.assertEqual(self.rows[0]["status"], "generated")
        self.assertEqual(self.rows[0]["sha256"], hashlib.sha256(b"synthetic").hexdigest())

    def test_verify(self):
        self.marker.write_text("751000")
        g.collect(self.out, self.rows, True)
        self.assertEqual(self.rows[0]["status"], "verified")

    def test_no_marker(self):
        with self.assertRaises(RuntimeError):
            g.collect(self.out, self.rows, False)
        self.assertTrue(self.model.exists())

    def test_empty_model(self):
        self.marker.write_text("OK")
        self.model.write_bytes(b"")
        with self.assertRaises(RuntimeError):
            g.collect(self.out, self.rows, False)

    def test_bad_result(self):
        for value in ["OK", "NaN", "0", "900000"]:
            self.marker.write_text(value)
            with self.assertRaises(RuntimeError):
                g.collect(self.out, self.rows, True)
            self.assertEqual(self.rows[0]["status"], "review")
            self.assertTrue(self.model.exists())

    def test_destination_exists(self):
        self.marker.write_text("OK")
        dest = self.out / self.rows[0]["model"]
        dest.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            g.collect(self.out, self.rows, False)
        self.assertEqual(dest.read_bytes(), b"existing")
