"""Tests of the two checks: python3 checks/test_checks.py"""
import tempfile
import unittest
from pathlib import Path

import check_findings as cf
import check_public as cp

GOOD = dict(claim="x", system="wheels", build="1.0.2.1", vehicles=["vitello"], scope="cars")


class Public(unittest.TestCase):
    def rejects(self, name, data):
        self.assertTrue(cp.problems(name, data, ["secretname"]), name)

    def test_private_material_is_rejected(self):
        self.rejects("a.md", b"see /home/someone/x")
        self.rejects("a.md", b"mail someone@example.com")
        self.rejects("a.md", b"mail someone@example.invalid.com")
        self.assertEqual(cp.problems("a.md", b"by gta6-addon-cars@example.invalid", []), [])   # author of the published commits, no real address
        self.rejects("a.md", b"by SecretName")
        self.rejects("secretname.md", b"x")
        self.rejects("car.zft", b"RSC8")
        self.rejects("a.md", b"\0\1")
        self.rejects("a.md", b"void FUN_140c3f5d0(void)")
        self.rejects("a.md", b"0a 1b " * 200)

    def test_pictures_and_models(self):
        import io, json, struct, zipfile
        png = b"\x89PNG\r\n\x1a\n"+struct.pack(">I4s", 0, b"IHDR")+b"0000"
        self.assertEqual([p for p in cp.picture("a.png", png) if "extra" in p], [])
        self.rejects("a.png", png)                                                       # not listed
        self.assertTrue([p for p in cp.picture("a.png", png+struct.pack(">I4s", 1, b"tEXt")+b"x0000") if "extra" in p])
        self.rejects("a.jpg", b"\xff\xd8")
        glb = lambda doc: b"glTF"+bytes(8)+struct.pack("<I", len(doc))+b"JSON"+doc+bytes(8)
        good, bad = (glb(json.dumps({"nodes": [{"name": n}]}).encode()) for n in ("door", "SecretName"))
        self.assertEqual(cp.problems("a.glb", good, ["secretname"]), [])
        self.rejects("a.glb", bad)
        box = io.BytesIO()
        with zipfile.ZipFile(box, "w") as z:
            z.writestr("a.glb", bad)
        self.rejects("a.vadd", box.getvalue())

    def test_ordinary_text_passes(self):
        self.assertEqual(cp.problems("a.md", b"The hinge sits at 1.26 m, offset 0x140.", ["secretname"]), [])


class Findings(unittest.TestCase):
    def bad(self, all_=(), **f):
        return cf.check("WHE-001", {**GOOD, **f}, {"WHE-001", *all_})

    def test_levels_need_their_evidence(self):
        cmd = dict(kind="command", run="true", expect="")
        self.assertEqual(self.bad(level="consistent", evidence=[cmd]), [])
        self.assertTrue(self.bad(level="verified", evidence=[cmd]))
        self.assertTrue(self.bad(level="consistent", evidence=[dict(kind="record", source="x")]))
        self.assertTrue(self.bad(level="unknown"))
        self.assertEqual(self.bad(level="unknown", unknown=["why"]), [])

    def test_links_must_exist(self):
        self.assertTrue(self.bad(level="inferred", depends_on=["ABC-001"]))
        self.assertEqual(self.bad(["ABC-001"], level="inferred", depends_on=["ABC-001"]), [])

    def test_verified_with_two_runs(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"experiments").mkdir()
            (Path(d)/"experiments/e.md").write_text("x")
            ev = [dict(kind="game", experiment="e.md", runs=2)]
            f = {**GOOD, "level": "verified", "evidence": ev}
            self.assertEqual(cf.check("WHE-001", f, {"WHE-001"}, Path(d)), [])
            ev[0]["runs"] = 1
            self.assertTrue(cf.check("WHE-001", f, {"WHE-001"}, Path(d)))


if __name__ == "__main__":
    unittest.main()
