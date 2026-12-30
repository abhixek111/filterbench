import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class CLITests(unittest.TestCase):
    def invoke(self,*args):
        return subprocess.run([sys.executable,"-m","filterbench",*args],capture_output=True,text=True)
    def test_analyze(self):
        r=self.invoke("analyze","lowpass","--r","1000","--c","1e-6","--freq","10","100")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertAlmostEqual(json.loads(r.stdout)["cutoff_hz"],159.154943,places=5)
    def test_select(self):
        r=self.invoke("select","highpass","--target","1000","--count","2")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(json.loads(r.stdout)),2)
    def test_exports_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/"test.csv"; n=Path(d)/"test.cir"
            for cmd,path in (("sweep",c),("spice",n)):
                args=(cmd,"lowpass","--r","1000","--c","1e-6","--start","10","--stop","1000","--points","10","--out",str(path))
                r=self.invoke(*args); self.assertEqual(r.returncode,0,r.stderr)
                self.assertNotEqual(self.invoke(*args).returncode,0)
            with c.open() as file: self.assertEqual(len(list(csv.DictReader(file))),10)
            self.assertIn("R1 in out 1000",n.read_text())
    def test_bad_input(self):
        r=self.invoke("analyze","lowpass","--r","0","--c","1e-6")
        self.assertNotEqual(r.returncode,0)
        self.assertIn("positive",r.stderr)
