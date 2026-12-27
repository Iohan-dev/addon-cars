"""Tests for the handling of saves in run.py: python3 -B tools/test_run.py"""
import tempfile
import unittest
from pathlib import Path

import run


class Saves(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = Path(self.tmp.name).resolve()
        self.real, self.source = self.dir/"real", self.dir/"source"
        for d in (self.real, self.source):
            (d/"a").mkdir(parents=True); (d/"a/save").write_text(d.name)

    def tearDown(self):
        for p in self.dir.rglob("*"):
            if p.is_dir():
                p.chmod(0o700)
        self.tmp.cleanup()

    def test_copy_is_writable_and_the_source_stays(self):
        before = run.fingerprint(self.source)
        (self.source/"a/save").chmod(0o400); (self.source/"a").chmod(0o500)
        run.copy_saves(self.source, self.dir/"scratch", self.real)
        (self.dir/"scratch/a/save").write_text("played"); (self.dir/"scratch/a/new").write_text("x")
        self.assertEqual(run.fingerprint(self.source), before)

    def test_real_saves_are_refused(self):
        (self.dir/"link").symlink_to(self.real)
        for scratch in (self.real, self.real/"a/x", self.dir, self.dir/"link", self.dir/"link/x"):
            with self.assertRaises(RuntimeError):
                run.copy_saves(self.source, scratch, self.real)
        self.assertEqual((self.real/"a/save").read_text(), "real")

    def test_links_are_refused(self):
        (self.source/"b").symlink_to(self.real)
        with self.assertRaises(RuntimeError):
            run.copy_saves(self.source, self.dir/"scratch", self.real)

    def test_fingerprint_sees_a_change(self):
        before = run.fingerprint(self.real); (self.real/"a/save").write_text("Real")
        self.assertNotEqual(run.fingerprint(self.real), before)


if __name__ == "__main__":
    unittest.main()
