"""Build the four Arise Blender scenes from the shared spec and export GLBs.

Run one phase per fresh Blender process:

    blender --background --factory-startup --python build_scenes.py -- combat
    blender --background --factory-startup --python build_scenes.py -- weapons
    blender --background --factory-startup --python build_scenes.py -- boss
    blender --background --factory-startup --python build_scenes.py -- training
    blender --background --factory-startup --python build_scenes.py -- all

Outputs (paths from arise_palette.py):
    assets_src/blender/scenes/jinwoo_combat_rig.blend   + exports/jinwoo_combat_rig.glb
    assets_src/blender/weapons/arise_weapons.blend      + weapons/arise_weapons.glb
    assets_src/blender/boss_fights/arise_boss_fights.blend + boss_fights/arise_boss_fights.glb
    assets_src/blender/daily_training/arise_daily_training.blend + daily_training/arise_daily_training.glb
"""
from __future__ import annotations

import math
import sys
import time
import traceback
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from arise_palette import (  # noqa: E402
    COMBAT_BLEND, COMBAT_GLB, WEAPONS_BLEND, WEAPONS_GLB,
    BOSS_BLEND, BOSS_GLB, TRAINING_BLEND, TRAINING_GLB,
)
from arise_atlas_layout import WEAPONS  # noqa: E402
from blender_arise_lib import (  # noqa: E402
    MatLib, GeoBuilder, clear_scene, ensure_collection, build_actions,
    attach_action, add_text, add_camera, add_area_light, add_point_light,
    add_sun, setup_world, configure_scene, save_and_export, verify_glb,
)
import arise_anim_spec as spec  # noqa: E402
from arise_characters import (  # noqa: E402
    build_jinwoo, build_igris, build_kasaka, build_weapon_geo,
)
from arise_stage import (  # noqa: E402
    block_wall, add_pillar, add_brazier, add_portal, add_banner, add_crystal,
    add_lantern_post, add_shadow_soldier, add_frost_giant, add_horned_giant,
    add_system_panel,
)

BOSS_JINWOO = ["boss_combo_1", "boss_combo_2", "lunge_stab", "dodge_roll",
               "stagger_recovery", "arise_command_stance"]
BOSS_IGRIS = [a for a in spec.SCENE_EXPORTS["boss_fights"] if a.startswith("igris_")]
BOSS_KASAKA = [a for a in spec.SCENE_EXPORTS["boss_fights"] if a.startswith("kasaka_")]
assert BOSS_JINWOO + BOSS_IGRIS + BOSS_KASAKA == spec.SCENE_EXPORTS["boss_fights"]


# ---------------------------------------------------------------------------
# Shared stage helpers
# ---------------------------------------------------------------------------
def checker_floor(gb: GeoBuilder, x0, x1, y0, y1, z_top, tile, thick, mat_a, mat_b,
                  gap=0.045, grout="solid:grout"):
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    gb.add_box((cx, cy, z_top - 0.02 - 0.05), (x1 - x0 + 0.08, y1 - y0 + 0.08, 0.10), grout)
    nx = max(1, int(round((x1 - x0) / tile)))
    ny = max(1, int(round((y1 - y0) / tile)))
    tw, td = (x1 - x0) / nx, (y1 - y0) / ny
    for ix in range(nx):
        for iy in range(ny):
            m = mat_a if (ix + iy) % 2 == 0 else mat_b
            gb.add_box((x0 + (ix + 0.5) * tw, y0 + (iy + 0.5) * td, z_top - thick * 0.5),
                       (tw - gap, td - gap, thick), m)


def add_circle_magic(gb: GeoBuilder, cx, cy, z, r_out, r_in, r_core,
                     m_out="solid:glow_violet", m_in="solid:glow_cyan", m_core="solid:shadow_void"):
    """Flat summoning circle lying on the floor at z (top of the floor)."""
    gb.add_disc((cx, cy, z + 0.004), r_out - 0.04, m_core, axis="Z", segments=36)
    gb.add_torus((cx, cy, z + 0.014), r_out, 0.030, m_out, major_seg=36, minor_seg=6, axis="Z")
    gb.add_torus((cx, cy, z + 0.012), r_in, 0.020, m_in, major_seg=30, minor_seg=6, axis="Z")
    gb.add_torus((cx, cy, z + 0.010), r_core, 0.014, m_out, major_seg=24, minor_seg=5, axis="Z")
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        rr = r_out - 0.22
        gb.add_box((cx + rr * math.cos(a), cy + rr * math.sin(a), z + 0.020),
                   (0.085, 0.085, 0.016), m_in, rot=(0, 0, 45))
    for k in range(4):
        a = math.radians(90 * k)
        rr = r_out + 0.20
        gb.add_box((cx + rr * math.cos(a), cy + rr * math.sin(a), z + 0.018),
                   (0.12, 0.12, 0.014), m_out, rot=(0, 0, 45))


def add_motes(gb: GeoBuilder, pts, mat, base=0.085):
    for x, y, z, s in pts:
        gb.add_box((x, y, z), (base * s, base * s, base * s), mat, rot=(45, 45, 0))


def add_crenellations(gb: GeoBuilder, x0, x1, y, z_top, step=1.6, w=0.9, depth=0.72,
                      height=0.58, mat="atlas:stage_stone_light"):
    n = int(round((x1 - x0) / step))
    for i in range(n):
        if i % 2 == 0:
            cx = x0 + (i + 0.5) * step
            gb.add_box((cx, y, z_top + height * 0.5), (w, depth, height), mat)


def add_tablet(st: GeoBuilder, coll, matlib: MatLib, key: str, cx, y, z0, w, h,
               heading, lines):
    cz = z0 + h * 0.5
    st.add_box((cx, y, cz), (w, 0.24, h), "atlas:stage_stone_light")
    st.add_box((cx, y - 0.13, cz), (w - 0.26, 0.05, h - 0.26), "atlas:stage_stone")
    # stepped plinth
    st.add_box((cx, y, z0 - 0.08), (w + 0.36, 0.62, 0.16), "atlas:stage_stone")
    st.add_box((cx, y, z0 + 0.015), (w + 0.18, 0.48, 0.06), "atlas:stage_stone_light")
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            st.add_box((cx + sx * (w * 0.5 - 0.17), y - 0.148, cz + sz * (h * 0.5 - 0.17)),
                       (0.10, 0.05, 0.10), "atlas:text_cyan_glow", rot=(0, 45, 0))
            st.add_box((cx + sx * (w * 0.5 - 0.02), y - 0.10, cz + sz * (h * 0.5 - 0.02)),
                       (0.05, 0.05, 0.34), "atlas:stage_stone_light")
    ty = y - 0.168
    hs = min(0.17, (w - 0.56) / (0.64 * max(1, len(heading))), h * 0.115)
    add_text(coll, matlib, f"{key}_heading", heading, (cx, ty, z0 + h * 0.80), size=hs,
             mat_key="solid:text_cyan", extrude=0.008)
    st.add_box((cx, y - 0.15, z0 + h * 0.685), (w - 0.58, 0.028, 0.022), "solid:glow_cyan")
    st.add_box((cx, y - 0.15, z0 + h * 0.67), (w - 1.05, 0.028, 0.012), "atlas:stage_stone_light")
    n = max(1, len(lines))
    ls = min(0.15, (w - 0.60) / (0.62 * max(1, max(len(l) for l in lines))))
    for i, line in enumerate(lines):
        z = z0 + h * (0.575 - i * (0.45 / n))
        add_text(coll, matlib, f"{key}_line_{i}", line, (cx, ty, z), size=ls,
                 mat_key="solid:text_white", extrude=0.006)


# ===========================================================================
# 1. JINWOO COMBAT RIG  (shadow-monarch arena)
# ===========================================================================
def build_combat():
    scene = clear_scene()
    configure_scene(scene, res=(960, 640), samples=24)
    rig_coll = ensure_collection("Collection")
    stage_coll = ensure_collection("Stage")
    matlib = MatLib()
    matlib.add_solid("grout", "#04050a", 0.0)
    matlib.add_solid("red_haze", "#5a1016", 0.9)
    matlib.add_solid("sky_red_dark", "#3a0c14", 0.85)

    arm, objs = build_jinwoo(rig_coll, matlib, rig_key="jinwoo", arm_name="jinwoo_rig")
    build_actions(arm, "jinwoo", spec.SCENE_EXPORTS["combat_rig"])
    attach_action(arm, bpy.data.actions["jinwoo_arise_command"])
    scene.frame_set(14)

    st = GeoBuilder("stage_arena", None)
    # ---- floor + wall ----
    checker_floor(st, -8.4, 8.4, -5.6, 6.95, 0.0, 1.4, 0.10,
                  "atlas:stage_floor_obsidian", "atlas:stage_stone", gap=0.05)
    # central runner strip of obsidian tiles leading to the camera
    for iy in range(4):
        cy = -0.55 - iy * 1.25
        st.add_box((0.0, cy, 0.006), (3.3, 1.05, 0.014), "atlas:stage_floor_obsidian")
        st.add_box((-1.72, cy, 0.010), (0.06, 1.05, 0.018), "atlas:text_cyan_glow")
        st.add_box((1.72, cy, 0.010), (0.06, 1.05, 0.018), "atlas:text_cyan_glow")
    add_circle_magic(st, 0.0, 0.0, 0.0, 1.72, 1.34, 0.82)
    add_circle_magic(st, 3.15, 3.05, 0.0, 1.05, 0.74, 0.34,
                     "solid:glow_cyan", "solid:glow_violet", "solid:shadow_void")

    block_wall(st, -8.4, 8.4, 6.65, 0.22, 5.35, 12, 6,
               "atlas:stage_stone", "atlas:stage_stone_light", thick=0.6)
    st.add_box((0.0, 6.65, 5.43), (17.1, 0.78, 0.14), "atlas:stage_stone_light")
    add_crenellations(st, -8.4, 8.4, 6.65, 5.50, step=1.4, w=0.86, depth=0.72, height=0.52)
    st.add_box((0.0, 6.32, 0.26), (17.0, 0.10, 0.52), "atlas:stage_floor_obsidian")
    st.add_box((0.0, 6.30, 0.56), (17.0, 0.09, 0.05), "atlas:text_cyan_glow")
    # top of wall sky haze
    st.add_box((0.0, 10.4, 7.4), (36.0, 0.2, 6.6), "solid:sky_red_dark")
    st.add_box((0.0, 10.2, 6.15), (36.0, 0.2, 0.7), "solid:red_haze")

    # ---- red portal gate (back-left) ----
    add_portal(st, -5.35, 5.20, 1.2 + 0.69, 1.2,
               frame="atlas:portal_dark", disc="solid:glow_red", ring="solid:glow_violet",
               ring2="solid:glow_red", rim="atlas:portal_purple", core="solid:glow_violet_hi",
               rune="solid:glow_red")
    # ---- ARISE text on the wall ----
    add_text(stage_coll, matlib, "Text_ARISE", "ARISE", (1.95, 6.18, 3.62), size=1.42,
             mat_key="solid:text_cyan", extrude=0.055)
    add_text(stage_coll, matlib, "Text_ARISE_sub", "THE SHADOW MONARCH AWAKENS", (1.95, 6.20, 2.66),
             size=0.23, mat_key="solid:text_white", extrude=0.012)
    st.add_box((1.95, 6.14, 2.95), (3.4, 0.05, 0.035), "solid:glow_cyan")
    # ---- THREE COMMANDMENTS tablet (back-right) ----
    add_tablet(st, stage_coll, matlib, "Tablet_Commandments", 5.55, 6.12, 0.0, 2.65, 2.65,
               "THREE COMMANDMENTS",
               ["I.   SLAY THE ENEMY", "II.  GUARD THE WEAK", "III. RISE AGAIN"])

    # ---- pillars with cyan flames ----
    add_pillar(st, -2.35, 5.86, 0.0, 3.75, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    add_pillar(st, 8.02, 5.86, 0.0, 3.85, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    # braziers in front
    add_brazier(st, -6.9, -1.7, 0.0, 1.0, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
                bowl="atlas:weapon_gunmetal", ember="atlas:stage_stone_light")
    add_brazier(st, 6.9, -1.3, 0.0, 1.0, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
                bowl="atlas:weapon_gunmetal", ember="atlas:stage_stone_light")
    add_lantern_post(st, -7.85, 1.9, 0.0, 2.3)
    add_lantern_post(st, 7.85, 2.0, 0.0, 2.3)

    # ---- shadow army ----
    add_shadow_soldier(st, 3.15, 3.05, kind="knight", rot_z=-8.0, scale=1.16)
    add_shadow_soldier(st, 7.45, 2.55, kind="brute", rot_z=-28.0, scale=0.92)
    add_shadow_soldier(st, -1.55, 3.55, kind="ant", rot_z=14.0, scale=0.96)
    add_shadow_soldier(st, -3.45, 2.95, kind="ant", rot_z=24.0, scale=0.86)
    add_shadow_soldier(st, 0.70, 4.55, kind="ant", rot_z=-6.0, scale=1.0)
    add_shadow_soldier(st, 3.80, 4.30, kind="ant", rot_z=-16.0, scale=0.9)
    # floating soul motes / violet shards
    add_motes(st, [(-3.5, 1.6, 2.55, 1.0), (-2.7, 3.0, 3.4, 0.8), (0.9, 2.3, 3.05, 0.9),
                   (3.9, 1.7, 2.65, 0.85), (5.2, 2.5, 3.35, 0.9), (-6.2, 2.4, 3.6, 1.0),
                   (1.8, 4.4, 4.5, 0.8), (-0.6, 4.9, 4.75, 1.0), (-4.4, 4.2, 4.35, 0.85),
                   (4.0, 5.0, 4.65, 0.7), (-7.4, -0.4, 2.9, 0.8), (7.3, 0.6, 3.0, 0.75)],
              "solid:glow_violet")
    add_motes(st, [(-2.1, 1.9, 2.1, 0.7), (1.4, 1.2, 2.3, 0.65), (4.6, 2.9, 1.95, 0.6),
                   (-5.9, 3.1, 2.45, 0.65), (2.9, 2.1, 3.75, 0.6), (0.3, 3.3, 2.55, 0.55)],
              "solid:glow_cyan", base=0.075)
    stage_obj = st.finalize(stage_coll, matlib, recalc_normals=False)

    # ---- lights + world + camera ----
    setup_world(scene, "#05060f", 0.5)
    add_area_light(stage_coll, "Key_Light", (-4.2, -6.0, 5.6), (0.0, 0.4, 1.15), 1500, "#e8f0ff", 5.0)
    add_area_light(stage_coll, "Fill_Light", (5.0, -5.2, 3.6), (0.4, 0.6, 1.2), 650, "#8fb4ff", 5.0)
    add_area_light(stage_coll, "Rim_Cyan", (0.8, 5.0, 4.9), (0.0, 0.2, 1.3), 900, "#00d9ff", 3.0)
    add_point_light(stage_coll, "Rim_Violet", (2.2, 2.6, 2.2), 420, "#7b2cff", 0.5)
    add_point_light(stage_coll, "Portal_Light", (-5.35, 3.7, 2.0), 560, "#ff3a3a", 0.6)
    add_point_light(stage_coll, "Pillar_A_Glow", (-2.35, 5.1, 5.1), 260, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Pillar_B_Glow", (8.02, 5.1, 5.2), 260, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Arise_Text_Glow", (2.0, 4.7, 3.5), 240, "#4fe3ff", 0.7)
    add_point_light(stage_coll, "Brazier_Glow_L", (-6.9, -1.2, 2.2), 140, "#00d9ff", 0.4)
    add_point_light(stage_coll, "Brazier_Glow_R", (6.9, -0.8, 2.2), 140, "#00d9ff", 0.4)
    add_sun(stage_coll, "Moon_Sun", (52, 0, -30), 0.8, "#9db8ff")

    cam = add_camera(stage_coll, "Camera", loc=(5.3, -9.6, 3.15), target=(0.45, 0.85, 1.55), lens=38)
    scene.camera = cam

    export_objs = [arm] + list(objs.values())
    save_and_export(COMBAT_BLEND, COMBAT_GLB, animated=True, export_objects=export_objs)
    info = verify_glb(COMBAT_GLB, spec.SCENE_EXPORTS["combat_rig"])
    print("combat stage faces:", len(stage_obj.data.polygons), "glb:", info)


# ===========================================================================
# 2. WEAPONS LINEUP
# ===========================================================================
WEAPON_ORDER = ["jinwoo_dagger", "kasaka_fang", "knight_killer",
                "demon_king_daggers", "kamish_wrath", "igris_longsword"]
WEAPON_ACCENTS = {
    "jinwoo_dagger": ("solid:glow_cyan", "atlas:text_cyan_glow", "#00d9ff"),
    "kasaka_fang": ("solid:glow_venom", "atlas:venom_glow", "#0fffc4"),
    "knight_killer": ("solid:glow_cyan", "atlas:weapon_electric_cyan", "#4fe3ff"),
    "demon_king_daggers": ("solid:glow_violet", "atlas:weapon_violet_glow", "#b14cff"),
    "kamish_wrath": ("solid:glow_orange", "atlas:stage_ember", "#ff5a1e"),
    "igris_longsword": ("solid:glow_cyan", "atlas:weapon_electric_cyan", "#4fe3ff"),
}


def build_weapons():
    scene = clear_scene()
    configure_scene(scene, res=(960, 600), samples=24)
    weapons_coll = ensure_collection("Collection")
    stage_coll = ensure_collection("Stage")
    matlib = MatLib()
    matlib.add_solid("grout", "#04050a", 0.0)

    PED_TOP = 0.46
    spacing = 1.36
    n = len(WEAPON_ORDER)
    xs = [(i - (n - 1) * 0.5) * spacing for i in range(n)]

    st = GeoBuilder("stage_weapon_hall", None)
    checker_floor(st, -5.6, 5.6, -2.6, 2.6, 0.0, 1.4, 0.10,
                  "atlas:stage_floor_obsidian", "atlas:stage_stone", gap=0.05)
    # back wall + trims
    block_wall(st, -5.6, 5.6, 2.45, 0.0, 3.8, 8, 4,
               "atlas:stage_stone", "atlas:stage_floor_obsidian", thick=0.4)
    st.add_box((0.0, 2.45, 3.86), (11.3, 0.55, 0.12), "atlas:stage_stone_light")
    st.add_box((0.0, 2.22, 0.16), (11.2, 0.06, 0.055), "atlas:text_cyan_glow")
    st.add_box((0.0, 2.22, 3.62), (11.2, 0.06, 0.035), "atlas:portal_purple")
    # wall sigil: shadow-monarch diamond
    st.add_box((0.0, 2.22, 2.92), (0.72, 0.06, 0.72), "atlas:weapon_violet_glow", rot=(0, 45, 0))
    st.add_box((0.0, 2.19, 2.92), (0.42, 0.06, 0.42), "atlas:text_cyan_glow", rot=(0, 45, 0))
    st.add_box((0.0, 2.16, 2.92), (0.20, 0.06, 0.20), "atlas:stage_floor_obsidian", rot=(0, 45, 0))
    # hanging banners on the wall flanks
    add_banner(st, -4.78, 2.16, 3.42, 0.82, 2.15, cloth="atlas:mantle_cloth",
               trim="atlas:text_cyan_glow", emblem="atlas:text_cyan_glow", dark="atlas:weapon_dark_steel")
    add_banner(st, 4.78, 2.16, 3.42, 0.82, 2.15, cloth="atlas:weapon_deep_crimson",
               trim="atlas:gold_trim", emblem="atlas:text_cyan_glow", dark="atlas:weapon_obsidian")

    weapon_objs = []
    for i, key in enumerate(WEAPON_ORDER):
        x = xs[i]
        accent_solid, accent_atlas, accent_hex = WEAPON_ACCENTS[key]
        gb = build_weapon_geo(key)
        zmin = min(v[2] for v in gb.verts)
        zmax = max(v[2] for v in gb.verts)
        origin_z = PED_TOP + 0.05 - zmin
        mat_order = [f"weapon:{key}:{s}" for s in range(4)]
        obj = gb.finalize(weapons_coll, matlib, location=(x, 0.0, origin_z),
                          recalc_normals=True, mat_order=mat_order)
        obj["weapon_key"] = key
        weapon_objs.append(obj)
        # pedestal
        st.add_box((x, 0.0, 0.055), (0.98, 0.98, 0.11), "atlas:stage_stone_light")
        st.add_box((x, 0.0, 0.26), (0.60, 0.60, 0.30), "atlas:stage_stone")
        st.add_box((x, 0.0, 0.335), (0.625, 0.625, 0.036), accent_atlas)
        st.add_box((x, 0.0, PED_TOP - 0.025), (0.80, 0.80, 0.05), "atlas:stage_stone_light")
        st.add_box((x, 0.0, PED_TOP + 0.004), (0.64, 0.64, 0.012), accent_atlas)
        # plaque + label
        st.add_box((x, -0.325, 0.215), (0.82, 0.035, 0.215), "solid:black")
        st.add_box((x, -0.332, 0.322), (0.86, 0.040, 0.022), accent_solid)
        st.add_box((x, -0.332, 0.108), (0.86, 0.040, 0.022), accent_solid)
        label = WEAPONS[key]["label"]
        ls = min(0.085, 0.72 / (0.62 * max(1, len(label))))
        add_text(stage_coll, matlib, f"Label_{key}", label, (x, -0.348, 0.212),
                 size=ls, mat_key="solid:text_cyan", extrude=0.006)
        # floating halo ring + shards
        h = zmax - zmin
        ring_z = 1.10 + 0.13 * h
        tilt = (14 if i % 2 == 0 else -12, 9 if i % 2 == 0 else -8, 0)
        st.add_torus((x, 0.0, ring_z), 0.335, 0.016, accent_solid, major_seg=24, minor_seg=5,
                     axis="Z", rot=tilt)
        st.add_box((x - 0.44, -0.02, ring_z + 0.30), (0.075, 0.075, 0.10), accent_solid, rot=(0, 35, 45))
        st.add_box((x + 0.43, 0.0, ring_z - 0.24), (0.065, 0.065, 0.09), accent_solid, rot=(0, 35, 45))
        st.add_box((x + 0.32, -0.03, ring_z + 0.42), (0.05, 0.05, 0.075), "solid:glow_violet", rot=(0, 35, 45))

    # floor edge crystals + motes
    for cx, cy, hh, rr, tilt in ((-5.05, 0.75, 1.25, 0.17, (8, 10, 0)),
                                 (5.05, 0.80, 1.15, 0.16, (-8, -10, 0)),
                                 (-4.9, -1.3, 0.75, 0.12, (-6, 12, 0)),
                                 (4.95, -1.25, 0.85, 0.13, (6, -12, 0))):
        add_crystal(st, cx, cy, 0.0, hh, rr, mat="atlas:ice_shadow", glow="atlas:ice_block", tilt=tilt)
    add_motes(st, [(-2.72, 0.4, 2.35, 1.0), (0.0, 0.6, 2.55, 0.85), (2.72, 0.5, 2.35, 0.9),
                   (-4.0, 0.3, 2.0, 0.7), (4.05, 0.35, 1.95, 0.7), (-1.36, 0.2, 1.65, 0.55),
                   (1.36, 0.25, 1.75, 0.55)], "solid:glow_violet")
    add_motes(st, [(-3.4, -0.2, 1.45, 0.55), (0.0, -0.3, 1.15, 0.5), (3.4, -0.15, 1.5, 0.55)],
              "solid:glow_cyan", base=0.07)

    stage_obj = st.finalize(stage_coll, matlib, recalc_normals=False)

    setup_world(scene, "#05060f", 0.45)
    add_area_light(stage_coll, "Key_Light", (-3.0, -5.2, 4.8), (0.0, 0.0, 1.25), 1200, "#fff1e0", 4.0)
    add_area_light(stage_coll, "Fill_Light", (4.2, -4.6, 2.8), (0.3, 0.0, 1.15), 650, "#86b6ff", 4.5)
    add_point_light(stage_coll, "Back_Cyan_L", (-2.72, 1.3, 2.5), 230, "#00d9ff", 0.4)
    add_point_light(stage_coll, "Back_Violet", (0.0, 1.4, 2.8), 260, "#b14cff", 0.4)
    add_point_light(stage_coll, "Back_Cyan_R", (2.72, 1.3, 2.5), 230, "#00d9ff", 0.4)
    for i, key in enumerate(WEAPON_ORDER):
        hex_c = WEAPON_ACCENTS[key][2]
        add_point_light(stage_coll, f"Plinth_{key}", (xs[i], -1.05, 0.85), 42, hex_c, 0.3)
    add_sun(stage_coll, "Sun", (48, 0, -25), 0.7, "#cfe0ff")

    cam = add_camera(stage_coll, "weapon_cam", loc=(0.0, -8.2, 2.05), target=(0.0, 0.0, 1.12), lens=33)
    scene.camera = cam

    save_and_export(WEAPONS_BLEND, WEAPONS_GLB, animated=False, export_objects=weapon_objs)
    info = verify_glb(WEAPONS_GLB, [])
    print("weapons stage faces:", len(stage_obj.data.polygons), "glb:", info)


# ===========================================================================
# 3. BOSS FIGHTS  (Jinwoo vs Igris & Kasaka, crimson gate arena)
# ===========================================================================
def build_boss():
    scene = clear_scene()
    configure_scene(scene, res=(960, 640), samples=24)
    rig_coll = ensure_collection("Collection")
    stage_coll = ensure_collection("Stage")
    matlib = MatLib()
    matlib.add_solid("grout", "#05060c", 0.0)
    matlib.add_solid("sky_red_dark", "#3a0c14", 0.9)
    matlib.add_solid("red_haze", "#6a1218", 1.1)
    matlib.add_solid("frost_ground", "#7a98b8", 0.0)

    JIN_POS, JIN_ROT = (-3.05, -0.15, 0.0), (0.0, 0.0, 10.0)
    IGR_POS, IGR_ROT = (0.0, 0.35, 0.0), (0.0, 0.0, 0.0)
    KAS_POS, KAS_ROT = (3.15, 0.25, 0.0), (0.0, 0.0, -12.0)

    jin_arm, jin_objs = build_jinwoo(rig_coll, matlib, rig_key="jinwoo", arm_name="jinwoo_rig",
                                     location=JIN_POS, rotation=JIN_ROT)
    ig_arm, ig_objs = build_igris(rig_coll, matlib, arm_name="igris_rig",
                                  location=IGR_POS, rotation=IGR_ROT)
    ka_arm, ka_objs = build_kasaka(rig_coll, matlib, arm_name="kasaka_rig",
                                   location=KAS_POS, rotation=KAS_ROT)

    build_actions(jin_arm, "jinwoo", BOSS_JINWOO)
    build_actions(ig_arm, "igris", BOSS_IGRIS)
    build_actions(ka_arm, "kasaka", BOSS_KASAKA)
    attach_action(jin_arm, bpy.data.actions["arise_command_stance"])
    attach_action(ig_arm, bpy.data.actions["igris_overhead_cleave"])
    attach_action(ka_arm, bpy.data.actions["kasaka_coil_telegraph"])
    scene.frame_set(14)

    st = GeoBuilder("stage_boss_arena", None)
    checker_floor(st, -8.6, 8.6, -5.8, 7.05, 0.0, 1.45, 0.10,
                  "atlas:stage_floor_obsidian", "atlas:stage_stone", gap=0.05)
    # arena ring inlay
    st.add_torus((0.0, 0.45, 0.014), 4.85, 0.036, "atlas:portal_red", major_seg=44, minor_seg=6, axis="Z")
    st.add_torus((0.0, 0.45, 0.012), 4.05, 0.030, "atlas:stage_stone_light", major_seg=40, minor_seg=6, axis="Z")
    st.add_torus((0.0, 0.45, 0.010), 2.6, 0.020, "atlas:portal_red", major_seg=32, minor_seg=5, axis="Z")
    for k in range(12):
        a = math.radians(15 + 30 * k)
        rr = 4.45
        st.add_box((rr * math.cos(a), 0.45 + rr * math.sin(a), 0.018), (0.11, 0.11, 0.016),
                   "atlas:portal_red" if k % 2 == 0 else "atlas:stage_stone_light", rot=(0, 0, 45))
    # foreground hazard strip
    for k in range(9):
        cx = -7.2 + k * 1.8
        st.add_box((cx, -4.75, 0.008), (0.9, 0.16, 0.018), "atlas:portal_red" if k % 2 == 0 else "atlas:stage_stone_light")

    # ---- back wall with battlements + red sky ----
    block_wall(st, -8.6, 8.6, 6.78, 0.25, 4.35, 12, 5,
               "atlas:stage_stone", "atlas:stage_stone_light", thick=0.6)
    st.add_box((0.0, 6.78, 4.42), (17.3, 0.78, 0.14), "atlas:stage_stone_light")
    add_crenellations(st, -8.6, 8.6, 6.78, 4.49, step=1.45, w=0.86, depth=0.72, height=0.52)
    st.add_box((0.0, 6.45, 0.3), (17.2, 0.10, 0.6), "atlas:stage_floor_obsidian")
    st.add_box((0.0, 6.42, 0.64), (17.2, 0.10, 0.05), "atlas:portal_red")
    # crimson sky dome strip + haze band above the battlements
    st.add_box((0.0, 10.6, 7.6), (38.0, 0.2, 6.6), "solid:sky_red_dark")
    st.add_box((0.0, 10.4, 5.45), (38.0, 0.2, 0.9), "solid:red_haze")
    st.add_box((0.0, 10.3, 4.95), (38.0, 0.2, 0.35), "solid:glow_red")
    # banners on the wall
    add_banner(st, 0.0, 6.30, 4.55, 1.70, 3.0, cloth="atlas:igris_crimson_plume",
               trim="atlas:gold_trim", emblem="atlas:igris_eye_glow", dark="atlas:weapon_deep_crimson")
    add_banner(st, -2.95, 6.28, 4.35, 1.05, 2.4, cloth="atlas:igris_crimson_plume",
               trim="atlas:gold_trim", emblem="atlas:igris_eye_glow", dark="atlas:weapon_deep_crimson")
    add_banner(st, 2.95, 6.28, 4.35, 1.05, 2.4, cloth="atlas:igris_crimson_plume",
               trim="atlas:gold_trim", emblem="atlas:igris_eye_glow", dark="atlas:weapon_deep_crimson")
    # blue-flame pillars (right side + far edges)
    add_pillar(st, 5.55, 5.95, 0.0, 3.25, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    add_pillar(st, 7.95, 5.95, 0.0, 4.0, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    add_pillar(st, -8.0, 5.95, 0.0, 4.0, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    # ---- red portal gate (left-back) ----
    R = 1.12
    add_portal(st, -5.3, 5.45, R + 0.69, R,
               frame="atlas:portal_dark", disc="solid:glow_red", ring="solid:glow_orange",
               ring2="solid:glow_red", rim="atlas:portal_red", core="solid:glow_ember",
               rune="solid:glow_red")
    # braziers
    add_brazier(st, -4.9, 1.9, 0.0, 0.95, flame="solid:glow_orange", flame_hi="solid:glow_ember")
    add_brazier(st, 4.9, 1.9, 0.0, 0.95, flame="solid:glow_orange", flame_hi="solid:glow_ember")
    add_brazier(st, -7.55, -1.35, 0.0, 0.95, flame="solid:glow_orange", flame_hi="solid:glow_ember")
    add_brazier(st, 7.55, -1.35, 0.0, 0.95, flame="solid:glow_orange", flame_hi="solid:glow_ember")

    # ---- frost giants, horned shadow giant, ice crystals, shadow ants ----
    add_frost_giant(st, -7.15, 3.65, rot_z=22.0, scale=0.62)
    add_horned_giant(st, 7.12, 3.95, rot_z=-20.0, scale=0.60)
    for cx, cy, hh, rr, tilt, mat, glow in (
        (-8.05, 2.55, 1.55, 0.20, (8, 10, 0), "atlas:ice_block", "atlas:ice_shadow"),
        (-7.45, 2.95, 0.95, 0.15, (-6, -14, 0), "atlas:ice_shadow", "atlas:ice_block"),
        (-8.15, 3.3, 0.75, 0.13, (10, 4, 0), "atlas:ice_block", "atlas:ice_shadow"),
        (8.05, 2.75, 1.4, 0.18, (-8, -10, 0), "atlas:ice_block", "atlas:ice_shadow"),
        (7.5, 3.35, 0.85, 0.14, (6, 16, 0), "atlas:ice_shadow", "atlas:ice_block"),
        (-8.05, -2.35, 1.05, 0.15, (6, -10, 0), "atlas:ice_block", "atlas:ice_shadow"),
        (8.1, -2.15, 1.15, 0.16, (-6, 10, 0), "atlas:ice_block", "atlas:ice_shadow"),
        (7.0, -2.6, 0.55, 0.10, (8, -14, 0), "atlas:ice_shadow", "atlas:ice_block"),
        (-6.95, -2.7, 0.65, 0.11, (-8, 12, 0), "atlas:ice_block", "atlas:ice_shadow"),
    ):
        add_crystal(st, cx, cy, 0.0, hh, rr, mat=mat, glow=glow, tilt=tilt)
    add_shadow_soldier(st, -5.2, -0.35, kind="ant", rot_z=-22.0, scale=0.78)
    add_shadow_soldier(st, -5.62, 1.05, kind="ant", rot_z=-32.0, scale=0.74)

    # floating embers & motes
    add_motes(st, [(-4.55, 1.55, 2.1, 0.8), (-5.25, 1.45, 2.45, 0.7), (4.55, 1.6, 2.15, 0.75),
                   (5.25, 1.5, 2.5, 0.65), (-7.2, -1.0, 2.15, 0.7), (7.2, -1.0, 2.2, 0.7),
                   (-5.9, 4.6, 3.3, 0.75), (-4.6, 4.9, 3.55, 0.65), (4.7, 4.8, 3.5, 0.7)],
              "solid:glow_orange", base=0.08)
    add_motes(st, [(-2.2, 1.3, 2.6, 0.9), (-1.4, 2.2, 3.15, 0.7), (1.3, 1.8, 2.9, 0.8),
                   (2.2, 2.6, 2.35, 0.7), (3.9, -0.4, 1.9, 0.6), (4.4, 0.6, 2.5, 0.65),
                   (-3.9, 1.9, 3.0, 0.75), (0.2, 3.3, 3.4, 0.6)], "solid:glow_violet")
    add_motes(st, [(-6.6, 2.2, 1.8, 0.6), (-7.3, 1.6, 2.2, 0.5), (6.6, 2.4, 1.7, 0.55),
                   (7.2, 1.4, 2.3, 0.5)], "solid:glow_ice", base=0.075)
    stage_obj = st.finalize(stage_coll, matlib, recalc_normals=False)

    setup_world(scene, "#1a070b", 0.42)
    add_area_light(stage_coll, "Key_Light", (-5.0, -6.5, 5.8), (0.0, 0.2, 1.2), 1750, "#ffe6d0", 5.5)
    add_area_light(stage_coll, "Fill_Light", (5.5, -5.8, 4.0), (0.5, 0.2, 1.2), 800, "#9db8ff", 5.5)
    add_area_light(stage_coll, "Rim_Warm", (0.0, 5.3, 5.3), (0.0, -0.6, 1.0), 1350, "#ff6a3a", 4.0)
    add_point_light(stage_coll, "Pillar_Cyan_A", (5.55, 5.2, 4.5), 300, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Pillar_Cyan_B", (7.95, 5.2, 5.2), 300, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Pillar_Cyan_C", (-8.0, 5.2, 5.2), 260, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Portal_Light", (-5.3, 3.8, 2.0), 620, "#ff2a3a", 0.6)
    add_point_light(stage_coll, "Brazier_L", (-4.9, 1.45, 2.1), 230, "#ff8a3a", 0.4)
    add_point_light(stage_coll, "Brazier_R", (4.9, 1.45, 2.1), 230, "#ff8a3a", 0.4)
    add_point_light(stage_coll, "Brazier_FL", (-7.55, -0.9, 2.1), 180, "#ff8a3a", 0.4)
    add_point_light(stage_coll, "Brazier_FR", (7.55, -0.9, 2.1), 180, "#ff8a3a", 0.4)
    add_point_light(stage_coll, "Kasaka_Venom_Glow", (3.25, -0.85, 1.0), 150, "#b14cff", 0.4)
    add_point_light(stage_coll, "Ice_Glow_L", (-7.3, 2.4, 1.6), 170, "#6fb7ff", 0.4)
    add_sun(stage_coll, "Boss_Sun", (55, 0, 15), 0.75, "#ffb090")

    cam = add_camera(stage_coll, "Camera", loc=(0.15, -11.2, 3.55), target=(0.0, 0.5, 1.5), lens=35)
    scene.camera = cam

    export_objs = ([jin_arm] + list(jin_objs.values()) +
                   [ig_arm] + list(ig_objs.values()) +
                   [ka_arm] + list(ka_objs.values()))
    save_and_export(BOSS_BLEND, BOSS_GLB, animated=True, export_objects=export_objs)
    info = verify_glb(BOSS_GLB, spec.SCENE_EXPORTS["boss_fights"])
    print("boss stage faces:", len(stage_obj.data.polygons), "glb:", info)


# ===========================================================================
# 4. DAILY TRAINING  (10 km run, 100 push-ups, 100 sit-ups)
# ===========================================================================
def build_training():
    scene = clear_scene()
    configure_scene(scene, res=(960, 640), samples=24)
    rig_coll = ensure_collection("Collection")
    stage_coll = ensure_collection("Stage")
    matlib = MatLib()
    matlib.add_solid("grout", "#04050a", 0.0)
    matlib.add_solid("mat_border", "#263d73", 0.10)
    matlib.add_solid("mat_border_hi", "#3b5b9e", 0.10)
    matlib.add_solid("track_line", "#2e6f9e", 1.1)
    matlib.add_solid("white", "#e8f0fa", 0.35)

    MAT_TOP = 0.02
    arm, objs = build_jinwoo(rig_coll, matlib, rig_key="daily", arm_name="jinwoo_rig",
                             location=(0.0, 0.0, MAT_TOP), with_dagger=False)
    build_actions(arm, "daily", spec.SCENE_EXPORTS["daily_training"])
    attach_action(arm, bpy.data.actions["daily_run_cycle"])
    scene.frame_set(5)

    st = GeoBuilder("stage_training_grounds", None)
    checker_floor(st, -8.4, 8.4, -5.8, 6.7, 0.0, 1.4, 0.10,
                  "atlas:stage_floor_obsidian", "atlas:stage_stone", gap=0.05)

    # ---- training mat ----
    st.add_box((0.0, 0.0, 0.008), (6.5, 4.3, 0.016), "solid:mat_border")      # top 0.016
    st.add_box((0.0, 0.0, 0.011), (5.86, 3.66, 0.018), "atlas:stage_mat_training")  # top 0.020
    st.add_box((0.0, 0.0, 0.017), (5.6, 3.4, 0.008), "solid:mat_border")       # inner lane line top 0.021
    st.add_box((0.0, 0.0, 0.019), (5.42, 3.22, 0.006), "atlas:stage_mat_training")  # top 0.022
    # corner brackets
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            st.add_box((sx * 3.05, sy * 1.98, 0.019), (0.44, 0.10, 0.018), "atlas:text_cyan_glow")
            st.add_box((sx * 3.05 + sx * 0.17, sy * 1.98, 0.019), (0.10, 0.44, 0.018), "atlas:text_cyan_glow")
    # center exercise ring + corner sigils
    st.add_torus((0.0, 0.0, 0.024), 1.62, 0.014, "atlas:stage_floor_ice", major_seg=36, minor_seg=5, axis="Z")
    st.add_torus((0.0, 0.0, 0.024), 1.42, 0.010, "atlas:text_cyan_glow", major_seg=36, minor_seg=5, axis="Z")
    for sx in (-1.0, 1.0):
        st.add_box((sx * 2.62, 1.52, 0.0245), (0.20, 0.20, 0.007), "atlas:text_cyan_glow", rot=(0, 0, 45))
        st.add_box((sx * 2.62, 1.52, 0.0255), (0.10, 0.10, 0.007), "atlas:stage_mat_training", rot=(0, 0, 45))
        st.add_box((sx * 2.62, -1.52, 0.0245), (0.20, 0.20, 0.007), "atlas:text_cyan_glow", rot=(0, 0, 45))
        st.add_box((sx * 2.62, -1.52, 0.0255), (0.10, 0.10, 0.007), "atlas:stage_mat_training", rot=(0, 0, 45))

    # ---- 10 km run lane (back) ----
    st.add_box((0.0, 3.55, 0.020), (15.8, 1.56, 0.04), "atlas:stage_floor_obsidian")  # top 0.04
    st.add_box((0.0, 2.84, 0.044), (15.6, 0.045, 0.012), "solid:track_line")
    st.add_box((0.0, 4.26, 0.044), (15.6, 0.045, 0.012), "solid:track_line")
    for k in range(16):
        cx = -7.2 + k * 0.96
        st.add_box((cx, 3.55, 0.044), (0.48, 0.04, 0.012), "solid:track_line")
    st.add_box((-6.75, 3.55, 0.046), (0.09, 1.34, 0.014), "solid:glow_cyan")   # start line
    # finish checker bar
    for k in range(7):
        st.add_box((6.55, 2.98 + k * 0.19, 0.045), (0.16, 0.17, 0.014),
                   "atlas:text_cyan_glow" if k % 2 == 0 else "solid:white")
    # run direction chevrons
    for cx in (-4.6, -2.3, 0.0, 2.3, 4.6):
        st.add_box((cx, 3.40, 0.046), (0.26, 0.05, 0.012), "atlas:text_cyan_glow", rot=(0, 0, 30))
        st.add_box((cx, 3.70, 0.046), (0.26, 0.05, 0.012), "atlas:text_cyan_glow", rot=(0, 0, -30))

    # distance marker boards along the lane
    for mx, label in ((-6.15, "START"), (-2.15, "3 KM"), (1.85, "7 KM"), (5.85, "10 KM")):
        st.add_box((mx, 4.72, 0.42), (0.09, 0.09, 0.84), "atlas:weapon_gunmetal")
        st.add_box((mx, 4.72, 0.06), (0.32, 0.32, 0.12), "atlas:stage_stone_light")
        st.add_box((mx, 4.70, 1.02), (1.22, 0.07, 0.40), "atlas:stage_stone")
        st.add_box((mx, 4.655, 1.215), (1.26, 0.05, 0.03), "solid:glow_cyan")
        st.add_box((mx, 4.655, 0.825), (1.26, 0.05, 0.03), "solid:glow_cyan")
        add_text(stage_coll, matlib, f"LaneBoard_{label.replace(' ', '_')}", label, (mx, 4.648, 1.015),
                 size=0.185, mat_key="solid:text_cyan", extrude=0.008)

    # ---- back wall, banner, pillars ----
    block_wall(st, -8.4, 8.4, 6.48, 0.0, 3.95, 12, 4,
               "atlas:stage_stone", "atlas:stage_stone_light", thick=0.5)
    st.add_box((0.0, 6.48, 4.0), (16.9, 0.66, 0.12), "atlas:stage_stone_light")
    st.add_box((0.0, 6.20, 0.2), (16.8, 0.08, 0.4), "atlas:stage_floor_obsidian")
    add_banner(st, 0.0, 6.14, 3.72, 1.35, 2.3, cloth="atlas:shadow_plate",
               trim="atlas:text_cyan_glow", emblem="atlas:text_cyan_glow", dark="atlas:shadow_void")
    add_pillar(st, -7.55, 5.85, 0.0, 3.05, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")
    add_pillar(st, 7.55, 5.85, 0.0, 3.05, flame="solid:glow_cyan", flame_hi="solid:glow_cyan_hi",
               glow="solid:glow_cyan")

    # ---- System UI windows ----
    add_system_panel(st, stage_coll, matlib, 4.38, 5.86, 2.18, w=3.15, h=3.0, rot_z=-7.0,
                     title="DAILY QUEST", subtitle="< PREPARATION TO BECOME STRONG >",
                     lines=["RUN 10 KM", "100 PUSH-UPS", "100 SIT-UPS", "REWARD: +3 ALL STATS"],
                     row_marks=["check", "empty", "empty", None],
                     text_size=0.165, title_size=0.24, name_prefix="UI_Daily")
    add_system_panel(st, stage_coll, matlib, -4.42, 5.80, 1.96, w=2.75, h=1.66, rot_z=7.0,
                     title="SECRET QUEST", subtitle="",
                     lines=["BECOME A PLAYER?", "[ ACCEPT ]     [ DECLINE ]"],
                     text_size=0.155, title_size=0.215, name_prefix="UI_Secret")
    add_system_panel(st, stage_coll, matlib, -4.32, 5.72, 3.30, w=2.55, h=0.62, rot_z=7.0,
                     title="QUEST ACCEPTED!", lines=(), title_size=0.21,
                     name_prefix="UI_Accepted")

    # ---- gym props on the mat ----
    # dumbbell (right-front)
    dx, dy = 2.35, -1.15
    st.add_box((dx, dy, 0.145), (0.62, 0.075, 0.075), "atlas:weapon_gunmetal")
    for sx in (-1.0, 1.0):
        st.add_box((dx + sx * 0.27, dy, 0.145), (0.105, 0.26, 0.26), "atlas:weapon_dark_steel")
        st.add_box((dx + sx * 0.355, dy, 0.145), (0.062, 0.20, 0.20), "atlas:weapon_gunmetal")
        st.add_box((dx + sx * 0.27, dy - 0.132, 0.145), (0.06, 0.012, 0.06), "atlas:text_cyan_glow")
    # kettlebell (left-front)
    kx, ky = -2.42, -1.12
    st.add_sphere((kx, ky, 0.165), 0.145, "atlas:weapon_gunmetal", segments=10, rings=6, scale=(1.0, 1.0, 1.05))
    st.add_torus((kx, ky, 0.345), 0.088, 0.026, "atlas:weapon_dark_steel", major_seg=12, minor_seg=6, axis="Y")
    st.add_box((kx, ky, 0.088), (0.19, 0.19, 0.022), "atlas:weapon_dark_steel")
    # water bottle + towel roll
    st.add_box((-2.05, -1.42, 0.125), (0.075, 0.075, 0.21), "atlas:stage_floor_ice")
    st.add_box((-2.05, -1.42, 0.245), (0.06, 0.06, 0.045), "atlas:text_cyan_glow")
    st.add_box((2.02, -1.40, 0.085), (0.40, 0.15, 0.13), "atlas:mantle_cloth")
    st.add_box((2.02, -1.40, 0.085), (0.41, 0.06, 0.135), "atlas:text_cyan_glow")

    # floating motes
    add_motes(st, [(-2.7, 4.5, 2.95, 0.8), (-5.8, 4.4, 2.4, 0.7), (1.9, 4.8, 3.35, 0.75),
                   (6.4, 4.6, 2.95, 0.65), (0.9, 5.0, 3.55, 0.6), (-1.0, 4.4, 3.05, 0.55)],
              "solid:glow_cyan", base=0.08)
    add_motes(st, [(-3.2, 2.2, 1.5, 0.55), (3.1, 2.0, 1.45, 0.5), (-2.9, -0.5, 1.7, 0.45)],
              "solid:text_white", base=0.06)
    stage_obj = st.finalize(stage_coll, matlib, recalc_normals=False)

    setup_world(scene, "#05060f", 0.5)
    add_area_light(stage_coll, "Key_Light", (-4.4, -5.8, 5.6), (0.0, 0.0, 1.1), 1500, "#f0f4ff", 5.0)
    add_area_light(stage_coll, "Fill_Light", (5.0, -4.8, 3.6), (0.2, 0.2, 1.2), 700, "#9fc4ff", 5.0)
    add_area_light(stage_coll, "Rim_Cyan", (0.4, 5.0, 5.0), (0.0, 0.0, 1.2), 850, "#7fe6ff", 3.5)
    add_point_light(stage_coll, "UI_Glow_R", (4.1, 5.0, 2.3), 170, "#00d9ff", 0.5)
    add_point_light(stage_coll, "UI_Glow_L", (-4.3, 5.0, 2.3), 150, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Pillar_Glow_L", (-7.55, 5.1, 4.45), 220, "#00d9ff", 0.5)
    add_point_light(stage_coll, "Pillar_Glow_R", (7.55, 5.1, 4.45), 220, "#00d9ff", 0.5)
    add_sun(stage_coll, "Training_Sun", (50, 0, -25), 0.9, "#dfe9ff")

    cam = add_camera(stage_coll, "Camera", loc=(0.25, -8.8, 2.9), target=(0.0, 0.9, 1.5), lens=33)
    scene.camera = cam

    export_objs = [arm] + list(objs.values())
    save_and_export(TRAINING_BLEND, TRAINING_GLB, animated=True, export_objects=export_objs)
    info = verify_glb(TRAINING_GLB, spec.SCENE_EXPORTS["daily_training"])
    print("training stage faces:", len(stage_obj.data.polygons), "glb:", info)


BUILDERS = {
    "combat": build_combat,
    "weapons": build_weapons,
    "boss": build_boss,
    "training": build_training,
}


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    modes = args if args else ["all"]
    if modes == ["all"]:
        modes = ["combat", "weapons", "boss", "training"]
    failed = []
    for mode in modes:
        if mode not in BUILDERS:
            print("unknown mode", mode)
            failed.append(mode)
            continue
        t0 = time.time()
        print(f"\n===== BUILD {mode} =====")
        try:
            BUILDERS[mode]()
            print(f"===== DONE {mode} in {time.time() - t0:.1f}s =====")
        except Exception:
            traceback.print_exc()
            failed.append(mode)
    if failed:
        print("FAILED:", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
