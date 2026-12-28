import struct
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

try:
    import addparts
except ModuleNotFoundError as e:   # Vehicle Forge's modules and numpy come with tools/setup.sh and settings.toml
    print(f"skipped: {e.name} is missing; set up Vehicle Forge first (settings.example.toml, tools/setup.sh)"); raise SystemExit(0)
from checkcar import bumper_joints, has_workshop_page, joaat, packed_room, part_key_conflicts, shop_keys, stock_item_keys
from metadata_append import pad_deflate


class PartChecks(unittest.TestCase):
    def test_unique_keys(self):
        self.assertEqual(part_key_conflicts([("name", 1, "Furai"), ("item", 2, "i8"), ("label", 3, "i8")], {4}), [])

    def test_stock_collision_for_each_key(self):
        for kind in ("name", "item", "label"):
            with self.subTest(kind=kind):
                self.assertEqual(part_key_conflicts([(kind, 12, "own flare")], {12}), [f"own flare {kind} 0000000c already exists"])

    def test_keys_collide_across_cars_and_fields(self):
        for kind in ("name", "item", "label"):
            with self.subTest(kind=kind):
                self.assertEqual(part_key_conflicts([("name", 1, "Furai"), (kind, 1, "i8")], set()),
                                 [f"i8 {kind} 00000001 also used by Furai name 00000001"])

    def test_addparts_refuses_stock_item_collision_early(self):
        part = {"id": "wing", "name": "Wing", "price": 100}
        item, _ = shop_keys("car_wing")
        with patch.object(addparts, "stock_item_keys", return_value={item}), \
             patch.object(addparts, "mod_rows", return_value=[]):
            with self.assertRaisesRegex(SystemExit, f"car_wing item {item:08x} already exists"):
                addparts.check_part_keys(Path(__file__).parent, None, "car", [part])

    def test_catalog_reserves_text_labels_and_item_numbers(self):
        body = bytearray(0x90)
        struct.pack_into("<QH", body, 0x10, 1, 1)
        struct.pack_into("<QH", body, 0x48, 2, 2)
        struct.pack_into("<II", body, 0x80, 13, 14)
        items = SimpleNamespace(maps={"50b297c8": (0, 0x30, {10: 0})},
                                u=lambda fmt, at: struct.unpack_from("<"+fmt, body, at),
                                target={1: (0, "", 0x40), 2: (0, "", 0x80)}.get)
        prices = SimpleNamespace(maps={"11f28028": (0, 0x28, {11: 0}), "77378909": (0, 0x40, {12: 0})})
        with patch("catalog.Items", side_effect=[items, prices]):
            self.assertEqual(stock_item_keys(), {10, 11, 12, 13, 14})

    def test_pages_need_same_slot_category_and_a_euroform_kind(self):
        pages = [(13, 17, (1 << 7) | (1 << 11))]
        self.assertTrue(has_workshop_page(13, 17, (1 << 11) | (1 << 16), pages))
        self.assertFalse(has_workshop_page(12, 17, 1 << 11, pages))
        self.assertFalse(has_workshop_page(13, 18, 1 << 11, pages))
        self.assertFalse(has_workshop_page(13, 17, 1 << 7, pages))
        self.assertFalse(has_workshop_page(13, 17, 1 << 2, pages))

    def test_full_livery_and_shared_decals(self):
        livery, decals = joaat("livery"), 0xae6293fd
        shops = (1 << 2) | (1 << 7) | (1 << 10) | (1 << 11)
        pages = [(livery, 0x6c98d5bd, 1 << 2), (livery, 0xb20a72b0, 1 << 10)]
        self.assertFalse(has_workshop_page(livery, 0xb20a72b0, shops, pages))
        self.assertTrue(has_workshop_page(decals, 0, shops, pages))
        self.assertFalse(has_workshop_page(decals, 0xb20a72b0, shops, pages))
        self.assertFalse(has_workshop_page(decals, 0, 1 << 10, pages))

    def test_bumper_warning_includes_any_piece(self):
        self.assertEqual(bumper_joints([joaat("chassis"), 0]), [])
        self.assertEqual(bumper_joints(map(joaat, ("bumper_r", "chassis", "bumper_f", "bumper_r"))), ["bumper_f", "bumper_r"])

    def test_packed_room_removes_both_kinds_of_padding(self):
        raw = b"vehicle table" * 4
        compressed = zlib.compress(raw)
        stored = len(compressed) + 41
        packed = pad_deflate(compressed, stored)
        self.assertEqual(zlib.decompress(packed), raw)
        self.assertEqual(packed_room(packed, stored), packed_room(compressed, stored))
        self.assertEqual(packed_room(packed, stored)[0], 16)

    def test_room_boundary_is_five_percent_after_reserve(self):
        stored = 125
        self.assertEqual(packed_room(bytes(95), stored), (5, 5.0))
        self.assertEqual(packed_room(bytes(96), stored), (4, 4.0))
        self.assertEqual(packed_room(bytes(101), stored), (-1, -1.0))


class Windscreens(unittest.TestCase):
    def test_places_like_a_stock_windscreen(self):
        import numpy as np
        from glassmarks import frame, places
        x = np.array([[-.8, .5, .7], [.8, .5, .7], [-.8, 1.4, .4], [.8, 1.4, .4], [0, .5, .7]])
        uv = places(x, False, *frame(x))[31]
        self.assertTrue((uv > 0).all() and (uv[:, 0] < .5).all() and (uv[:, 1] < .25).all())
        self.assertAlmostEqual(uv[4, 0], .25); self.assertAlmostEqual(uv[4, 1], .01)      # middle of the upper edge
        self.assertGreater(uv[0, 0], uv[1, 0]); self.assertGreater(uv[2, 1], uv[0, 1])    # left half further along, lower edge further down
        self.assertAlmostEqual(places(x, True, *frame(x))[31][4, 0], .75)


if __name__ == "__main__":
    unittest.main()
