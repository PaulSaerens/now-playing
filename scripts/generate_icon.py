#!/usr/bin/env python3
"""Generates the Now Playing app icon into the asset catalog, at every macOS
AppIcon size, plus a preview in dist/. Run it after changing the design: the
generated PNGs are committed."""

import json
import os

from PIL import Image, ImageDraw

REPO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS_DIR = os.path.join(REPO_DIR, "NowPlaying", "Resources", "Assets.xcassets")
PREVIEW_PATH = os.path.join(REPO_DIR, "dist", "icon-preview.png")

NAVY = (11, 31, 58, 255)
TRANSPARENT = (0, 0, 0, 0)

DESIGN_SIZE = 1024
MASTER_SIZE = 2048
SQUIRCLE_RADIUS = 185

ICON_SPECS = [(points, scale) for points in (16, 32, 128, 256, 512) for scale in (1, 2)]
CATALOG_INFO = {"author": "xcode", "version": 1}


def icon_filename(points, scale):
    suffix = "" if scale == 1 else f"@{scale}x"
    return f"icon_{points}x{points}{suffix}.png"


def render_master():
    scale = MASTER_SIZE / DESIGN_SIZE
    master = Image.new("RGBA", (MASTER_SIZE, MASTER_SIZE), TRANSPARENT)
    ImageDraw.Draw(master).rounded_rectangle(
        [0, 0, MASTER_SIZE - 1, MASTER_SIZE - 1], radius=SQUIRCLE_RADIUS * scale, fill=NAVY
    )
    return master


def write_json(path, content):
    with open(path, "w") as file:
        json.dump(content, file, indent=2)
        file.write("\n")


def write_asset_catalog(master, assets_dir):
    appiconset_dir = os.path.join(assets_dir, "AppIcon.appiconset")
    os.makedirs(appiconset_dir, exist_ok=True)
    images = []
    for points, scale in ICON_SPECS:
        filename = icon_filename(points, scale)
        pixel_size = points * scale
        master.resize((pixel_size, pixel_size), Image.LANCZOS).save(os.path.join(appiconset_dir, filename))
        images.append({"idiom": "mac", "scale": f"{scale}x", "size": f"{points}x{points}", "filename": filename})
    write_json(os.path.join(appiconset_dir, "Contents.json"), {"images": images, "info": CATALOG_INFO})
    write_json(os.path.join(assets_dir, "Contents.json"), {"info": CATALOG_INFO})


def write_preview(master, preview_path):
    os.makedirs(os.path.dirname(preview_path), exist_ok=True)
    master.resize((DESIGN_SIZE, DESIGN_SIZE), Image.LANCZOS).save(preview_path)


if __name__ == "__main__":
    master = render_master()
    write_asset_catalog(master, ASSETS_DIR)
    write_preview(master, PREVIEW_PATH)
    print("Done. Preview:", os.path.normpath(PREVIEW_PATH))
