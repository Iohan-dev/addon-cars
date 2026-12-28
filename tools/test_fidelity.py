import unittest
from pathlib import Path
from unittest.mock import patch

import fidelity


def lines(view, samples, slot="extra", step=0):
    return "\n".join(
        f"[INFO] wheels={slot} step={step} drive {view} {ms} v={speed:.2f} "
        f"at={x:.2f},0.00,-0.570 turn={heading:.4f} rot=0.0000,0.0000,0.0000 hub=1.0000,1.0000"
        for ms, speed, x, heading in samples
    )


class FidelityTests(unittest.TestCase):
    def test_kerb_circle_is_that_of_the_outer_front_tyre(self):
        # 3-4-5: the middle turns at 2.5 m, half the wheelbase is 1.5, so the rear axle turns at 2 m
        self.assertAlmostEqual(fidelity.kerb(5, 3, 4), 10)

    def test_sprint_from_rest_after_landing(self):
        sprint = [(100, 1, 0, 0), (400, 4, 0, 0), (980, 0, 0, 0),
                  (1080, 1, 0.1, 0), (2800, 26.90, 24, 0), (3000, 28.90, 30, 0)]
        parsed = fidelity.read_drive(lines("sprint", sprint) + "\n" +
                                     lines("sprint", sprint[:-1], "extra2"))
        self.assertAlmostEqual(parsed["accel_0_100_s"]["value"], 1.9077778)
        self.assertEqual(fidelity.read_drive(lines("sprint", sprint, "extra2")), {})
        self.assertEqual(fidelity.read_drive(lines("sprint", sprint[:-1])), {})

    def test_complete_braking_and_crawl(self):
        stop = [(3990, 30, 0, 0), (4190, 26, 5.6, 0), (4690, 16, 16.1, 0),
                (5190, 6, 21.6, 0), (5490, 0, 22.5, 0)]
        crawl = [(4500 + 200*i, 4, 0, (6 + 0.16*i) % 6.2831853) for i in range(10)]
        parsed = fidelity.read_drive(lines("stop", stop) + "\n" + lines("crawl", crawl))
        self.assertAlmostEqual(parsed["brake_100_0_m"]["value"], 19.3888889)
        self.assertAlmostEqual(parsed["turning_circle_m"]["value"], 10, places=3)
        self.assertEqual(parsed["turning_circle_m"]["basis"], "chassis path")
        self.assertEqual(fidelity.read_drive(lines("stop", stop[:-1])), {})
        struck = stop[:2] + [(4290, 0, 7, 0)]
        self.assertEqual(fidelity.read_drive(lines("stop", struck)), {})
        self.assertEqual(fidelity.read_drive(lines("circle", crawl)), {})

    def test_named_runs(self):
        sprint = [(990, 0, 0, 0), (1090, 1, 0, 0), (1490, 28, 2, 0)]
        with patch.object(Path, "read_text", return_value=lines("sprint", sprint)) as reader:
            got = fidelity.read_runs(Path("runs"), ["one", "two", "one"])
        self.assertEqual([r["from"] for r in got["accel_0_100_s"]],
                         ["one (extra, sprint, step 0)", "two (extra, sprint, step 0)"])
        self.assertEqual(reader.call_count, 2)
        with self.assertRaisesRegex(ValueError, "run name"):
            fidelity.read_runs(Path("runs"), ["../other"])

    def test_card(self):
        real = {"length_mm": {"value": 100, "unit": "mm", "source": "https://example.org/spec"},
                "power_kw": {"value": 100, "unit": "kW", "source": "https://example.org/spec",
                             "reason": "Different motor"},
                "turning_circle_m": {"value": 10, "unit": "m", "source": "https://example.org/spec"},
                "tyre_front": {"value": "195/50 R20", "unit": "size",
                               "source": "https://example.org/spec"},
                "pictures": [{"view": "Front", "game": "front view.png",
                              "real": "https://example.org/front.jpg"}]}
        game = {"length_mm": [{"value": 112, "from": "a"}, {"value": 101, "from": "b"},
                              {"value": 104, "from": "c"}],
                "power_kw": {"value": 111, "from": "dyno"},
                "turning_circle_m": {"value": 10, "from": "crawl", "basis": "chassis path"}}
        card = fidelity.card("Test car", real, game)
        for fragment in ("104 mm", "spread 11 mm", "+4 mm (+4.0 %)", "differs, no reason given",
                         "differs, Different motor", "different methods", "not measured",
                         "195 mm", "703 mm", "195/50 R20", "front%20view.png",
                         "https://example.org/front.jpg"):
            self.assertIn(fragment, card)

    def test_inclusive_limits_and_rollout(self):
        source = "https://example.org/spec"
        real = {"length_mm": {"value": 100, "unit": "mm", "source": source},
                "top_speed_kmh": {"value": 100, "unit": "km/h", "source": source},
                "accel_0_100_s": {"value": 4, "unit": "s", "source": source,
                                  "basis": "one-foot rollout"}}
        game = {key: {"value": value, "from": "tool"} for key, value in
                (("length_mm", 98), ("top_speed_kmh", 110), ("accel_0_100_s", 4))}
        card = fidelity.card("Test car", real, game)
        self.assertEqual(card.count("within limit"), 2)
        self.assertIn("different methods", card)

    def test_missing_source_returns_one(self):
        with patch.object(fidelity, "read_toml", return_value={"length_mm": {"value": 5, "unit": "mm"}}):
            with patch("sys.stderr") as stderr:
                self.assertEqual(fidelity.main(["--real", "made-up.toml"]), 1)
        self.assertIn("source", stderr.write.call_args_list[0].args[0])
        with self.assertRaisesRegex(ValueError, "from"):
            fidelity.card("Test car", {}, {"length_mm": {"value": 5}})


if __name__ == "__main__":
    unittest.main()
