"""Tests for the handling of saves in run.py: python3 -B tools/test_run.py"""
import contextlib
import errno
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run


class Saves(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = Path(self.tmp.name).resolve()
        self.real, self.source = self.dir/"real", self.dir/"source"
        for d in (self.real, self.source):
            (d/"a").mkdir(parents=True); (d/"a/save").write_text(d.name)

    def tearDown(self):
        for p in self.dir.rglob("*"):
            if not p.is_symlink() and p.is_dir():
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


class PlaySaves(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.build = Path(self.tmp.name)
        self.real, self.clean = self.build/"real", self.build/"saves-clean"
        self.garage, self.progress = self.build/"saves-garage", self.build/"saves-play"
        self.backup, self.scratch = self.build/"saves-play.before", self.build/"scratch"
        self.put(self.real, "real")

    def put(self, folder, value, name="save"):
        folder.mkdir(exist_ok=True)
        (folder/name).write_text(value)

    def source(self, stage="play", saves=None, fresh=False, launch=True):
        return run.save_source(stage, saves, self.build, self.clean, self.real, fresh, launch)

    def keep(self, count=1):
        return run.keep_play_saves(self.scratch, self.progress, count, self.real)

    def test_play_initializes_from_garage_and_resumes_progress(self):
        self.put(self.clean, "clean"); self.put(self.garage, "garage")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.source(), self.progress)
        self.assertIn(str(self.garage), out.getvalue())
        self.assertIn(str(self.progress), out.getvalue())
        self.assertEqual((self.progress/"save").read_text(), "garage")
        self.put(self.scratch, "played")
        with contextlib.redirect_stdout(out):
            self.assertTrue(self.keep())
        self.assertEqual(self.source(), self.progress)
        self.assertEqual((self.progress/"save").read_text(), "played")
        self.assertEqual((self.backup/"save").read_text(), "garage")
        self.put(self.scratch, "later")
        self.assertTrue(self.keep())
        self.assertEqual((self.backup/"save").read_text(), "played")
        self.assertEqual(sorted(self.build.glob("*saves-play*")), sorted((self.progress, self.backup)))

    def test_play_uses_clean_when_garage_is_missing_and_dry_run_keeps_it_clean(self):
        self.put(self.clean, "clean")
        self.assertEqual(self.source(launch=False), self.clean)
        self.assertFalse(self.progress.exists())
        self.assertEqual(self.source(), self.progress)
        self.assertEqual((self.progress/"save").read_text(), "clean")

    def test_fresh_uses_garage_then_clean_and_preserves_previous_progress(self):
        self.put(self.progress, "played"); self.put(self.backup, "older")
        self.put(self.clean, "clean"); self.put(self.garage, "garage")
        self.assertEqual(self.source(fresh=True), self.garage)
        self.assertEqual((self.progress/"save").read_text(), "played")
        run.copy_saves(self.garage, self.scratch, self.real)
        self.assertTrue(self.keep())
        self.assertEqual((self.progress/"save").read_text(), "garage")
        self.assertEqual((self.backup/"save").read_text(), "played")
        (self.garage/"save").unlink(); self.garage.rmdir()
        self.assertEqual(self.source(fresh=True), self.clean)

    def test_explicit_play_saves_and_other_stages_keep_their_sources(self):
        self.put(self.progress, "played")
        self.put(self.backup, "older")
        self.put(self.garage, "garage")
        explicit = self.build/"explicit"; self.put(explicit, "explicit")
        self.assertEqual(self.source(saves=explicit), explicit)
        alias = self.build/"explicit-link"; alias.symlink_to(explicit)
        self.assertEqual(self.source(saves=alias), explicit)
        progress = run.play_progress("play", explicit, self.build)
        self.assertIsNone(progress)
        self.assertIsNone(run.play_progress("stage4", None, self.build))
        run.copy_saves(explicit, self.scratch, self.real)
        self.put(self.scratch, "played explicitly")
        archive = self.build/"saves-after"
        run.keep_run_saves("play", self.scratch, archive, progress, 0, self.real)
        self.assertEqual((archive/"save").read_text(), "played explicitly")
        self.assertEqual((explicit/"save").read_text(), "explicit")
        self.assertEqual((self.progress/"save").read_text(), "played")
        self.assertEqual((self.backup/"save").read_text(), "older")
        for stage in ("stage1", "stage4", "save-make", "stage6-look"):
            with self.subTest(stage=stage):
                self.assertEqual(self.source(stage), self.real)
                self.assertEqual(self.source(stage, explicit), explicit)
        self.put(self.clean, "clean")
        self.assertEqual(self.source("stage1"), self.clean)
        self.assertEqual(self.source("save-load", explicit), explicit)

    def test_fresh_requires_play_without_an_explicit_source(self):
        for stage, saves in (("stage1", None), ("play", self.clean)):
            with self.subTest(stage=stage, saves=saves), self.assertRaisesRegex(RuntimeError, "--fresh"):
                self.source(stage, saves, fresh=True)

    def test_run_with_empty_or_fewer_files_keeps_progress(self):
        self.put(self.progress, "played"); self.put(self.backup, "older")
        self.scratch.mkdir()
        self.put(self.scratch, "not a save", "game.log")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertFalse(self.keep(0))
            self.put(self.scratch, "only one")
            self.assertFalse(self.keep(2))
        self.assertIn(f"Keeping previous saves in {self.progress}", out.getvalue())
        self.assertEqual((self.progress/"save").read_text(), "played")
        self.assertEqual((self.backup/"save").read_text(), "older")

    def test_failed_copy_and_failed_verification_keep_progress(self):
        self.put(self.progress, "played"); self.put(self.backup, "older")
        self.put(self.scratch, "new")

        def fail_copy(source, target, real):
            self.put(target, "partial")
            raise OSError(errno.ENOSPC, "Disk full")

        with patch.object(run, "copy_saves", side_effect=fail_copy), self.assertRaises(OSError):
            self.keep()
        self.assertEqual((self.progress/"save").read_text(), "played")
        self.assertEqual(self.source(), self.progress)
        with patch.object(run, "copy_saves", side_effect=lambda source, target, real: self.put(target, "corrupt")):
            with self.assertRaisesRegex(RuntimeError, "verify"):
                self.keep()
        self.assertEqual((self.progress/"save").read_text(), "played")
        self.assertEqual((self.backup/"save").read_text(), "older")
        self.assertEqual(self.source(), self.progress)
        self.assertTrue(self.keep())

    def test_stop_between_renames_keeps_complete_progress_and_recovers_backup(self):
        for prior_backup in (False, True):
            with self.subTest(prior_backup=prior_backup):
                if prior_backup:
                    self.put(self.backup, "older")
                self.put(self.progress, "played"); self.put(self.scratch, "new")
                self.put(self.scratch, "second", "second")
                with patch.object(run, "finish_play_swap", side_effect=KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        self.keep()
                self.assertEqual((self.progress/"save").read_text(), "new")
                self.assertEqual((self.progress/"second").read_text(), "second")
                self.assertEqual(self.source(), self.progress)
                self.assertEqual((self.backup/"save").read_text(), "played")
                self.assertEqual(list(self.build.glob(".*saves-play*")), [])

    def test_play_lock_refuses_second_run_and_releases_after_error(self):
        with self.assertRaises(KeyboardInterrupt):
            with run.play_lock(self.build, self.real):
                with self.assertRaisesRegex(RuntimeError, "play run is already"):
                    with run.play_lock(self.build, self.real):
                        self.fail("second run held the lock")
                raise KeyboardInterrupt
        with run.play_lock(self.build, self.real):
            pass

    def test_play_refuses_real_saves_and_links_to_them(self):
        real = self.real/"child"; real.mkdir()
        (self.build/"link").symlink_to(self.real)
        for path in (self.real, real, self.build, self.build/"link", self.build/"link/child"):
            with self.subTest(path=path):
                with self.assertRaisesRegex(RuntimeError, "Refusing"):
                    self.source(saves=path)
                with self.assertRaisesRegex(RuntimeError, "Refusing"):
                    run.replace_play_saves(path, self.progress, self.real)
                with self.assertRaisesRegex(RuntimeError, "Refusing"):
                    run.replace_play_saves(self.clean, path, self.real)
        with self.assertRaisesRegex(RuntimeError, "No test saves"):
            self.source()
        self.assertEqual((self.real/"save").read_text(), "real")

    def test_play_refuses_symlink_folders_and_links_inside_trees(self):
        self.put(self.clean, "clean")
        pending = self.build/".saves-play.pending"
        for path in (self.garage, self.progress, self.backup, pending):
            with self.subTest(path=path):
                path.symlink_to(self.real)
                with self.assertRaisesRegex(RuntimeError, "Refusing"):
                    self.source()
                path.unlink()
        for path in (self.clean, self.garage, self.progress, self.backup, pending, self.scratch):
            with self.subTest(path=path):
                self.put(path, "test")
                (path/"link").symlink_to(self.real/"save")
                with self.assertRaisesRegex(RuntimeError, "Links in"):
                    self.keep() if path == self.scratch else self.source()
                (path/"link").unlink(); (path/"save").unlink(); path.rmdir()
        lock = self.build/".play.lock"
        lock.symlink_to(self.real/"save")
        with self.assertRaisesRegex(RuntimeError, "Refusing"):
            with run.play_lock(self.build, self.real):
                pass
        self.assertEqual((self.real/"save").read_text(), "real")


if __name__ == "__main__":
    unittest.main()
