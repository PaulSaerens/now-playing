#!/usr/bin/env python3
"""Generates the Now Playing app icon into the asset catalog, at every macOS
AppIcon size, plus a preview in dist/. The navy shape follows Apple's macOS
icon grid (824 px in a 1024 px canvas), except in the 16 px icon where it
fills the canvas: macOS 27 draws an inset 16 px icon shrunk on a gray tile.
The glyph is laid out on a 1024 grid over the shape. Run it after changing
the design: the generated PNGs are committed. Needs Pillow >= 8.2."""

import json
import os

from PIL import Image, ImageDraw, ImageFilter

REPO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS_DIR = os.path.join(REPO_DIR, "NowPlaying", "Resources", "Assets.xcassets")
PREVIEW_PATH = os.path.join(REPO_DIR, "dist", "icon-preview.png")

NAVY = (11, 31, 58, 255)
WHITE = (255, 255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)

DESIGN_SIZE = 1024
MASTER_SIZE = 4096
SQUIRCLE_SIZE = 824
SQUIRCLE_RADIUS = 185
FULL_BLEED_PIXEL_SIZES = {16}
GLYPH_GRID_SIZE = 1024

NOTE_HEAD_CENTERS = [(279, 682), (499, 632)]
NOTE_HEAD_RADII = (78, 56)
NOTE_HEAD_TILT_DEGREES = 20
STEM_LEFT_FROM_HEAD_CENTER, STEM_RIGHT_FROM_HEAD_CENTER = 42, 76
STEM_FOOT_ABOVE_HEAD_CENTER = 12
BEAM_TOP_ABOVE_HEAD_CENTER = 346
BEAM_THICKNESS = 92

EQUALIZER_BARS = [(627, 210), (699, 330), (771, 150)]
EQUALIZER_BAR_WIDTH = 54
EQUALIZER_BASELINE = 738

SHADOW_BLUR = 16
SHADOW_OFFSET = (8, 12)
SHADOW_OPACITY = 110

ICON_SPECS = [(points, retina_scale) for points in (16, 32, 128, 256, 512) for retina_scale in (1, 2)]
CATALOG_INFO = {"author": "xcode", "version": 1}


def icon_filename(points, retina_scale):
    suffix = "" if retina_scale == 1 else f"@{retina_scale}x"
    return f"icon_{points}x{points}{suffix}.png"


def draw_note_head(glyph, center, scale):
    long_radius, short_radius = (radius * scale for radius in NOTE_HEAD_RADII)
    box_size = int(2 * long_radius)
    head = Image.new("RGBA", (box_size, box_size), TRANSPARENT)
    ImageDraw.Draw(head).ellipse(
        [0, long_radius - short_radius, box_size - 1, long_radius + short_radius], fill=WHITE
    )
    head = head.rotate(NOTE_HEAD_TILT_DEGREES, resample=Image.BICUBIC)
    glyph.alpha_composite(head, (int(center[0] * scale - long_radius), int(center[1] * scale - long_radius)))


def draw_beamed_note(glyph, scale):
    draw = ImageDraw.Draw(glyph)
    for center_x, center_y in NOTE_HEAD_CENTERS:
        draw_note_head(glyph, (center_x, center_y), scale)
        stem = [
            center_x + STEM_LEFT_FROM_HEAD_CENTER,
            center_y - BEAM_TOP_ABOVE_HEAD_CENTER + BEAM_THICKNESS / 2,
            center_x + STEM_RIGHT_FROM_HEAD_CENTER,
            center_y - STEM_FOOT_ABOVE_HEAD_CENTER,
        ]
        draw.rectangle([value * scale for value in stem], fill=WHITE)
    (left_x, left_y), (right_x, right_y) = NOTE_HEAD_CENTERS
    beam_left = left_x + STEM_LEFT_FROM_HEAD_CENTER
    beam_right = right_x + STEM_RIGHT_FROM_HEAD_CENTER
    left_top, right_top = left_y - BEAM_TOP_ABOVE_HEAD_CENTER, right_y - BEAM_TOP_ABOVE_HEAD_CENTER
    beam = [
        (beam_left, left_top),
        (beam_right, right_top),
        (beam_right, right_top + BEAM_THICKNESS),
        (beam_left, left_top + BEAM_THICKNESS),
    ]
    draw.polygon([(x * scale, y * scale) for x, y in beam], fill=WHITE)


def draw_equalizer_bars(glyph, scale):
    draw = ImageDraw.Draw(glyph)
    for left, height in EQUALIZER_BARS:
        draw.rounded_rectangle(
            [
                left * scale,
                (EQUALIZER_BASELINE - height) * scale,
                (left + EQUALIZER_BAR_WIDTH) * scale,
                EQUALIZER_BASELINE * scale,
            ],
            radius=EQUALIZER_BAR_WIDTH * scale / 2,
            fill=WHITE,
        )


def drop_shadow(glyph, scale):
    silhouette = Image.new("RGBA", glyph.size, TRANSPARENT)
    silhouette.putalpha(glyph.getchannel("A").point(lambda alpha: alpha * SHADOW_OPACITY // 255))
    blurred = silhouette.filter(ImageFilter.GaussianBlur(SHADOW_BLUR * scale))
    shadow = Image.new("RGBA", glyph.size, TRANSPARENT)
    shadow.alpha_composite(blurred, (int(SHADOW_OFFSET[0] * scale), int(SHADOW_OFFSET[1] * scale)))
    return shadow


def render_master(squircle_size=SQUIRCLE_SIZE):
    pixels_per_design_unit = MASTER_SIZE // DESIGN_SIZE
    squircle_pixels = squircle_size * pixels_per_design_unit
    margin = (MASTER_SIZE - squircle_pixels) // 2
    master = Image.new("RGBA", (MASTER_SIZE, MASTER_SIZE), TRANSPARENT)
    ImageDraw.Draw(master).rounded_rectangle(
        [margin, margin, margin + squircle_pixels - 1, margin + squircle_pixels - 1],
        radius=SQUIRCLE_RADIUS * pixels_per_design_unit,
        fill=NAVY,
    )
    glyph = Image.new("RGBA", (squircle_pixels, squircle_pixels), TRANSPARENT)
    glyph_scale = squircle_pixels / GLYPH_GRID_SIZE
    draw_beamed_note(glyph, glyph_scale)
    draw_equalizer_bars(glyph, glyph_scale)
    master.alpha_composite(drop_shadow(glyph, glyph_scale), (margin, margin))
    master.alpha_composite(glyph, (margin, margin))
    return master


def write_asset_catalog(master, full_bleed_master, assets_dir):
    appiconset_dir = os.path.join(assets_dir, "AppIcon.appiconset")
    os.makedirs(appiconset_dir, exist_ok=True)
    images = []
    for points, retina_scale in ICON_SPECS:
        filename = icon_filename(points, retina_scale)
        pixel_size = points * retina_scale
        source = full_bleed_master if pixel_size in FULL_BLEED_PIXEL_SIZES else master
        source.resize((pixel_size, pixel_size), Image.LANCZOS).save(os.path.join(appiconset_dir, filename))
        images.append(
            {"idiom": "mac", "scale": f"{retina_scale}x", "size": f"{points}x{points}", "filename": filename}
        )
    with open(os.path.join(appiconset_dir, "Contents.json"), "w") as file:
        json.dump({"images": images, "info": CATALOG_INFO}, file, indent=2)
    with open(os.path.join(assets_dir, "Contents.json"), "w") as file:
        json.dump({"info": CATALOG_INFO}, file, indent=2)


def write_preview(master, preview_path):
    os.makedirs(os.path.dirname(preview_path), exist_ok=True)
    master.resize((DESIGN_SIZE, DESIGN_SIZE), Image.LANCZOS).save(preview_path)


if __name__ == "__main__":
    master = render_master()
    write_asset_catalog(master, render_master(squircle_size=DESIGN_SIZE), ASSETS_DIR)
    write_preview(master, PREVIEW_PATH)
    print("Done. Preview:", os.path.normpath(PREVIEW_PATH))
