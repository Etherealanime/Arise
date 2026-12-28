#!/usr/bin/env python3
"""Generate all Arise pixel-art textures from the locked palette.

No image-generation models and no external art are used: every pixel is painted
procedurally from the palette / silhouettes the user supplied in the reference
sheets.

Outputs:
  src/main/resources/assets/allinonemod/textures/entity/*.png  (64x64 skins)
  src/main/resources/assets/allinonemod/textures/item/*.png    (16x16 weapon icons)
  assets_src/blender/baked_textures/tex_arise_atlas.png        (material UV atlas)
  assets_src/blender/baked_textures/tex_<weapon>.png           (per-weapon 64x64 atlases)

Run from the repository root:
    python assets_src/blender/scripts/generate_pixel_textures.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from arise_palette import ENTITY_TEX_DIR as ENTITY_DIR, ITEM_TEX_DIR as ITEM_DIR, BAKED_TEX_DIR  # noqa: E402


def main() -> None:
    import pixel_skin_jinwoo
    import pixel_skin_igris
    import pixel_skin_kasaka
    import pixel_skins_extra
    import pixel_items
    import arise_atlas

    for d in (ENTITY_DIR, ITEM_DIR, BAKED_TEX_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("Entity skins (64x64):")
    pixel_skin_jinwoo.build(ENTITY_DIR)
    pixel_skin_igris.build(ENTITY_DIR)
    pixel_skin_kasaka.build(ENTITY_DIR)
    pixel_skins_extra.build_all(ENTITY_DIR)

    print("Weapon icons (16x16):")
    pixel_items.build_all(ITEM_DIR)

    print("Blender baked UV atlases:")
    atlas = arise_atlas.build_atlas(BAKED_TEX_DIR / "tex_arise_atlas.png")
    print(f"  atlas  {atlas.name:28s} {arise_atlas.ATLAS_W}x{arise_atlas.ATLAS_H}")
    for key, path in arise_atlas.build_weapon_atlases(BAKED_TEX_DIR).items():
        print(f"  weapon {path.name:28s} 64x64  ({key})")
    print("Done.")


if __name__ == "__main__":
    main()
