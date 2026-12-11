import importlib.util
import json
import os
import tempfile
import unittest

from PIL import Image

SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "..", "scripts", "generate_icon.py")
PIXEL_SIZE_BY_FILENAME = {
    "icon_16x16.png": 16,
    "icon_16x16@2x.png": 32,
    "icon_32x32.png": 32,
    "icon_32x32@2x.png": 64,
    "icon_128x128.png": 128,
    "icon_128x128@2x.png": 256,
    "icon_256x256.png": 256,
    "icon_256x256@2x.png": 512,
    "icon_512x512.png": 512,
    "icon_512x512@2x.png": 1024,
}


def load_script():
    spec = importlib.util.spec_from_file_location("generate_icon", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def setUpModule():
    global generate_icon, master
    generate_icon = load_script()
    master = generate_icon.render_master()


class AssetCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.assets_dir = os.path.join(cls.temp_dir.name, "missing", "Assets.xcassets")
        cls.appiconset_dir = os.path.join(cls.assets_dir, "AppIcon.appiconset")
        generate_icon.write_asset_catalog(master, cls.assets_dir)

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def read_json(self, *path):
        with open(os.path.join(self.assets_dir, *path)) as file:
            return json.load(file)

    def test_master_is_a_square_rgba_image_larger_than_the_biggest_icon(self):
        self.assertEqual(master.mode, "RGBA")
        self.assertEqual(master.width, master.height)
        self.assertGreater(master.width, 1024)

    def test_each_png_is_written_at_its_pixel_size(self):
        for filename, pixel_size in PIXEL_SIZE_BY_FILENAME.items():
            with self.subTest(filename=filename):
                with Image.open(os.path.join(self.appiconset_dir, filename)) as icon:
                    self.assertEqual(icon.format, "PNG")
                    self.assertEqual(icon.mode, "RGBA")
                    self.assertEqual(icon.size, (pixel_size, pixel_size))

    def test_appiconset_holds_only_the_icons_and_their_contents_json(self):
        self.assertEqual(
            sorted(os.listdir(self.appiconset_dir)),
            sorted([*PIXEL_SIZE_BY_FILENAME, "Contents.json"]),
        )

    def test_appiconset_contents_json_names_each_file_with_size_and_scale(self):
        contents = self.read_json("AppIcon.appiconset", "Contents.json")
        self.assertEqual(contents["info"], {"author": "xcode", "version": 1})
        self.assertEqual(
            contents["images"],
            [
                {"idiom": "mac", "scale": "1x", "size": "16x16", "filename": "icon_16x16.png"},
                {"idiom": "mac", "scale": "2x", "size": "16x16", "filename": "icon_16x16@2x.png"},
                {"idiom": "mac", "scale": "1x", "size": "32x32", "filename": "icon_32x32.png"},
                {"idiom": "mac", "scale": "2x", "size": "32x32", "filename": "icon_32x32@2x.png"},
                {"idiom": "mac", "scale": "1x", "size": "128x128", "filename": "icon_128x128.png"},
                {"idiom": "mac", "scale": "2x", "size": "128x128", "filename": "icon_128x128@2x.png"},
                {"idiom": "mac", "scale": "1x", "size": "256x256", "filename": "icon_256x256.png"},
                {"idiom": "mac", "scale": "2x", "size": "256x256", "filename": "icon_256x256@2x.png"},
                {"idiom": "mac", "scale": "1x", "size": "512x512", "filename": "icon_512x512.png"},
                {"idiom": "mac", "scale": "2x", "size": "512x512", "filename": "icon_512x512@2x.png"},
            ],
        )

    def test_catalog_root_has_its_contents_json(self):
        self.assertEqual(self.read_json("Contents.json"), {"info": {"author": "xcode", "version": 1}})

    def test_writing_again_over_an_existing_catalog_succeeds(self):
        generate_icon.write_asset_catalog(master, self.assets_dir)
        self.test_appiconset_holds_only_the_icons_and_their_contents_json()


class PreviewTest(unittest.TestCase):
    def test_preview_is_a_1024_px_png_written_into_a_missing_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            preview_path = os.path.join(temp_dir, "missing", "icon-preview.png")
            generate_icon.write_preview(master, preview_path)
            with Image.open(preview_path) as preview:
                self.assertEqual(preview.format, "PNG")
                self.assertEqual(preview.size, (1024, 1024))


class LookTest(unittest.TestCase):
    NAVY = (11, 31, 58, 255)

    def white_pixel_mask(self):
        return master.convert("L").point(lambda luminance: 255 if luminance == 255 else 0)

    def design_pixel(self, x, y):
        pixels_per_design_unit = master.width / 1024
        return master.getpixel((int(x * pixels_per_design_unit), int(y * pixels_per_design_unit)))

    def test_glyph_casts_a_shadow_towards_the_bottom_right_only(self):
        below_right_of_last_bar = self.design_pixel(835, 752)
        above_tallest_bar = self.design_pixel(726, 348)
        self.assertEqual(below_right_of_last_bar[3], 255)
        self.assertLess(sum(below_right_of_last_bar[:3]), sum(self.NAVY[:3]))
        self.assertEqual(above_tallest_bar, self.NAVY)

    def test_corners_are_transparent(self):
        last = master.width - 1
        for corner in [(0, 0), (last, 0), (0, last), (last, last)]:
            with self.subTest(corner=corner):
                self.assertEqual(master.getpixel(corner)[3], 0)

    def test_background_is_navy_up_to_the_edges(self):
        middle, near, far = master.width // 2, master.width // 20, master.width - master.width // 20
        for edge_point in [(middle, near), (middle, far), (near, middle), (far, middle)]:
            with self.subTest(edge_point=edge_point):
                self.assertEqual(master.getpixel(edge_point), self.NAVY)

    def test_glyph_is_white_centered_and_inside_the_safe_area(self):
        left, top, right, bottom = self.white_pixel_mask().getbbox()
        size = master.width
        self.assertGreaterEqual(min(left, top), size * 0.15)
        self.assertLessEqual(max(right, bottom), size * 0.85)
        self.assertAlmostEqual((left + right) / 2, size / 2, delta=size * 0.03)
        self.assertAlmostEqual((top + bottom) / 2, size / 2, delta=size * 0.03)

    def test_glyph_covers_a_readable_share_of_the_icon(self):
        white_pixel_count = self.white_pixel_mask().histogram()[255]
        white_share = white_pixel_count / (master.width * master.height)
        self.assertGreater(white_share, 0.06)
        self.assertLess(white_share, 0.25)

    def test_glyph_is_still_visible_at_16_px(self):
        smallest = master.resize((16, 16), Image.LANCZOS)
        brightest_red = smallest.getchannel("R").getextrema()[1]
        self.assertGreater(brightest_red, 200)


if __name__ == "__main__":
    unittest.main()
