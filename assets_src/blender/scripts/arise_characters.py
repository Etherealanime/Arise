"""Character / weapon geometry builders for the fresh Arise rigs.

Every builder works on the armature created by blender_arise_lib.build_armature
so that render geometry, the shared animation spec and the exported JSON stay
in lock-step.  Skinned parts are grouped into per-bone mesh objects
(``mesh_head``, ``mesh_body`` ...) exactly like the previous scene layout.
"""
from __future__ import annotations

import math

import bpy

from blender_arise_lib import (
    GeoBuilder, MatLib, add_text, build_armature, PX,
)

JINWOO_STEM = "sung_jinwoo"
IGRIS_STEM = "blood_red_igris"
KASAKA_STEM = "kasaka_venom_fang"


def _gb(groups: dict[str, GeoBuilder], name: str, bone: str) -> GeoBuilder:
    if name not in groups:
        groups[name] = GeoBuilder(name, bone)
    return groups[name]


# ===========================================================================
# SUNG JINWOO
# ===========================================================================
def build_jinwoo_meshes(groups_override: dict[str, GeoBuilder] | None, arm, matlib: MatLib,
                        *, with_dagger: bool = True, eye_color: str = "solid:eye_cyan",
                        scale_hair: float = 1.0):
    groups: dict[str, GeoBuilder] = groups_override if groups_override is not None else {}
    stem = JINWOO_STEM
    coat = "atlas:coat"
    lining = "atlas:coat_lining"
    mantle = "atlas:mantle_cloth"
    hair = "atlas:hair_gloss"
    blood = "atlas:blood_stain"

    # ---------------- head ----------------
    h = _gb(groups, "mesh_head", "head")
    h.add_skin_box((0, 0, 1.75), (0.5, 0.5, 0.5), stem, "head",
                   overlay_part="hat", overlay_grow=(0.04, 0.04, 0.04))
    # messy black hair spikes around the hat layer
    s = scale_hair
    h.add_box((0.035, 0.03, 2.045), (0.17 * s, 0.27 * s, 0.16 * s), hair, rot=(12, 9, 6))
    h.add_box((-0.14, 0.07, 2.03), (0.14 * s, 0.23 * s, 0.17 * s), hair, rot=(-9, -20, 8))
    h.add_box((0.145, -0.06, 2.025), (0.14 * s, 0.18 * s, 0.15 * s), hair, rot=(22, 16, -6))
    h.add_box((0.0, 0.20, 2.02), (0.20 * s, 0.17 * s, 0.13 * s), hair, rot=(-18, 0, 0))
    # bangs/fringe over the forehead
    h.add_box((-0.085, -0.272, 1.93), (0.15, 0.055, 0.17), hair, rot=(8, 10, -4))
    h.add_box((0.085, -0.272, 1.945), (0.13, 0.055, 0.13), hair, rot=(6, -13, 4))
    h.add_box((0.0, -0.268, 1.975), (0.16, 0.05, 0.08), hair, rot=(14, 0, 0))
    # sideburn spikes
    h.add_box((0.275, 0.015, 1.89), (0.075, 0.17, 0.19), hair, rot=(0, 16, 0))
    h.add_box((-0.275, 0.015, 1.89), (0.075, 0.17, 0.19), hair, rot=(0, -16, 0))
    # back hair / nape spikes
    h.add_box((0.0, 0.272, 1.74), (0.38, 0.075, 0.32), hair)
    h.add_box((0.10, 0.286, 1.585), (0.13, 0.06, 0.17), hair, rot=(14, 10, 0))
    h.add_box((-0.10, 0.286, 1.585), (0.13, 0.06, 0.17), hair, rot=(14, -10, 0))
    h.add_box((0.0, 0.29, 1.56), (0.12, 0.06, 0.15), hair, rot=(16, 0, 0))
    # glowing monarch eyes aligned with the painted eye pixels (cols 2 & 5, row 4)
    for ex in (-0.09375, 0.09375):
        h.add_box((ex, -0.279, 1.719), (0.046, 0.012, 0.03), eye_color)

    # ---------------- body ----------------
    b = _gb(groups, "mesh_body", "body")
    b.add_skin_box((0, 0, 1.125), (0.5, 0.25, 0.75), stem, "body",
                   overlay_part="body_overlay", overlay_grow=(0.04, 0.04, 0.03))
    # long charcoal coat tails
    b.add_box((0.278, 0.03, 0.83), (0.06, 0.36, 0.66), coat, top_scale=(1.0, 0.9), bottom_scale=(1.0, 1.14))
    b.add_box((-0.278, 0.03, 0.83), (0.06, 0.36, 0.66), coat, top_scale=(1.0, 0.9), bottom_scale=(1.0, 1.14))
    b.add_box((0.0, 0.175, 0.82), (0.56, 0.055, 0.70), coat, top_scale=(0.88, 1.0), bottom_scale=(1.08, 1.0))
    b.add_box((0.0, 0.205, 0.82), (0.30, 0.014, 0.64), lining, top_scale=(0.70, 1.0), bottom_scale=(0.95, 1.0))
    # front coat flaps with crimson lining edge
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.165, -0.148, 0.86), (0.16, 0.03, 0.46), coat, top_scale=(1.0, 1.0), bottom_scale=(0.86, 1.0))
        b.add_box((sx * 0.088, -0.166, 0.86), (0.028, 0.012, 0.44), lining, bottom_scale=(0.8, 1.0))
    # blood stain splatter on right front flap + coat tail
    b.add_box((0.175, -0.168, 1.03), (0.085, 0.012, 0.10), blood)
    b.add_box((0.205, -0.168, 0.955), (0.05, 0.012, 0.075), blood)
    b.add_box((0.14, -0.168, 0.93), (0.04, 0.012, 0.055), blood)
    b.add_box((0.311, 0.06, 0.72), (0.012, 0.10, 0.15), blood)
    b.add_box((0.311, 0.02, 0.60), (0.012, 0.055, 0.075), blood)
    # high collar + chest yoke
    b.add_box((0.0, 0.148, 1.53), (0.36, 0.075, 0.18), mantle)
    b.add_box((0.0, 0.186, 1.53), (0.26, 0.014, 0.13), lining)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.215, 0.055, 1.535), (0.07, 0.24, 0.17), mantle, rot=(0, sx * 12, sx * -14))
    b.add_box((0.0, -0.148, 1.468), (0.50, 0.036, 0.075), mantle)
    b.add_box((0.0, -0.155, 1.555), (0.34, 0.05, 0.10), coat)  # hood/collar roll behind neck front
    # cyan collar clasp (left chest)
    b.add_box((-0.155, -0.172, 1.455), (0.06, 0.014, 0.06), "atlas:shadow_cyan_glow", rot=(0, 45, 0))
    # monarch sigil on the back panel
    b.add_box((0.0, 0.212, 1.27), (0.21, 0.014, 0.21), "atlas:weapon_violet_glow", rot=(45, 0, 0))
    b.add_box((0.0, 0.222, 1.27), (0.10, 0.014, 0.10), "atlas:shadow_cyan_glow", rot=(45, 0, 0))

    # ---------------- right arm ----------------
    ra = _gb(groups, "mesh_right_arm", "right_arm")
    ra.add_skin_box((0.375, 0, 1.125), (0.25, 0.25, 0.75), stem, "right_arm",
                    overlay_part="right_arm_overlay", overlay_grow=(0.03, 0.03, 0.03))
    ra.add_box((0.395, 0.0, 1.462), (0.34, 0.32, 0.085), mantle, rot=(0, 12, 0))
    ra.add_box((0.532, 0.0, 1.432), (0.036, 0.33, 0.032), lining, rot=(0, 12, 0))
    ra.add_box((0.375, 0.0, 0.79), (0.305, 0.305, 0.055), coat)
    ra.add_box((0.375, 0.0, 0.822), (0.315, 0.315, 0.018), lining)

    # ---------------- left arm ----------------
    la = _gb(groups, "mesh_left_arm", "left_arm")
    la.add_skin_box((-0.375, 0, 1.125), (0.25, 0.25, 0.75), stem, "left_arm",
                    overlay_part="left_arm_overlay", overlay_grow=(0.03, 0.03, 0.03))
    la.add_box((-0.395, 0.0, 1.462), (0.34, 0.32, 0.085), mantle, rot=(0, -12, 0))
    la.add_box((-0.532, 0.0, 1.432), (0.036, 0.33, 0.032), lining, rot=(0, -12, 0))
    # shadow-runner forearm gauntlet with cyan rune slits
    la.add_box((-0.375, 0.0, 0.94), (0.30, 0.30, 0.21), "atlas:shadow_plate")
    la.add_box((-0.375, -0.153, 0.972), (0.15, 0.012, 0.034), "atlas:shadow_cyan_glow")
    la.add_box((-0.375, -0.153, 0.922), (0.15, 0.012, 0.024), "atlas:shadow_cyan_glow")
    la.add_box((-0.375, 0.0, 0.79), (0.305, 0.305, 0.055), coat)
    la.add_box((-0.375, 0.0, 0.822), (0.315, 0.315, 0.018), lining)

    # ---------------- legs ----------------
    for sx, bone, name, part, ov in (
        (1.0, "right_leg", "mesh_right_leg", "right_leg", "right_leg_overlay"),
        (-1.0, "left_leg", "mesh_left_leg", "left_leg", "left_leg_overlay"),
    ):
        lg = _gb(groups, name, bone)
        lg.add_skin_box((sx * 0.125, 0, 0.375), (0.25, 0.25, 0.75), stem, part,
                        overlay_part=ov, overlay_grow=(0.03, 0.03, 0.02))
        if sx > 0:
            # asymmetric thigh strap + buckle
            lg.add_box((0.125, 0.0, 0.60), (0.292, 0.292, 0.042), "atlas:weapon_dark_steel")
            lg.add_box((0.125, -0.152, 0.60), (0.062, 0.022, 0.055), "atlas:igris_silver")
            lg.add_box((0.278, 0.0, 0.52), (0.045, 0.11, 0.13), coat)

    # ---------------- dagger ----------------
    if with_dagger:
        d = _gb(groups, "mesh_dagger", "dagger_pivot")
        dy = -0.185
        W = "weapon:jinwoo_dagger:"
        # blade + tapered tip
        d.add_box((0.375, dy, 0.50), (0.085, 0.026, 0.40), W + "0")
        d.add_box((0.375, dy, 0.25), (0.085, 0.026, 0.10), W + "0", top_scale=(1, 1), bottom_scale=(0.08, 0.5))
        # silver/cyan venom edges
        d.add_box((0.375 + 0.049, dy, 0.50), (0.016, 0.03, 0.40), W + "1")
        d.add_box((0.375 - 0.049, dy, 0.50), (0.016, 0.03, 0.40), W + "1")
        # venom core fuller on both faces
        d.add_box((0.375, dy - 0.017, 0.51), (0.022, 0.008, 0.34), W + "3")
        d.add_box((0.375, dy + 0.017, 0.51), (0.022, 0.008, 0.34), W + "3")
        # guard + swept wings
        d.add_box((0.375, dy, 0.715), (0.19, 0.06, 0.04), W + "2")
        d.add_box((0.375 + 0.09, dy, 0.738), (0.042, 0.065, 0.08), W + "2")
        d.add_box((0.375 - 0.09, dy, 0.738), (0.042, 0.065, 0.08), W + "2")
        # grip + glowing venom pommel
        d.add_box((0.375, dy, 0.80), (0.05, 0.05, 0.13), W + "2")
        d.add_box((0.375, dy, 0.878), (0.07, 0.06, 0.032), W + "3")

    return groups


def build_jinwoo(collection, matlib: MatLib, *, rig_key="jinwoo", arm_name="jinwoo_rig",
                 location=(0, 0, 0), rotation=(0, 0, 0), with_dagger=True):
    arm = build_armature(rig_key, arm_name, collection, location=location, rotation=rotation)
    groups = build_jinwoo_meshes(None, arm, matlib, with_dagger=with_dagger)
    objs = {name: gb.finalize(collection, matlib, armature=arm) for name, gb in groups.items()}
    return arm, objs


# ===========================================================================
# BLOOD-RED COMMANDER IGRIS
# ===========================================================================
def build_igris_meshes(arm, matlib: MatLib):
    groups: dict[str, GeoBuilder] = {}
    stem = IGRIS_STEM
    stone = "atlas:igris_stone"
    silver = "atlas:igris_silver"
    plume = "atlas:igris_crimson_plume"
    gun = "atlas:weapon_gunmetal"
    gold = "atlas:gold_trim"
    deep = "atlas:weapon_deep_crimson"
    eye = "atlas:igris_eye_glow"

    # ---------------- head / helm ----------------
    h = _gb(groups, "mesh_head", "head")
    h.add_skin_box((0, 0, 1.75), (0.5, 0.5, 0.5), stem, "head",
                   overlay_part="hat", overlay_grow=(0.045, 0.045, 0.045))
    # steel brow + cheek plates
    h.add_box((0.0, -0.262, 1.845), (0.38, 0.035, 0.055), silver)
    h.add_box((0.0, -0.262, 1.665), (0.24, 0.035, 0.085), stone)
    for sx in (-1.0, 1.0):
        h.add_box((sx * 0.215, -0.255, 1.70), (0.065, 0.04, 0.22), stone, rot=(0, sx * 6, 0))
        # curved steel horns sweeping up and out from the helm
        h.add_box((sx * 0.30, 0.02, 1.93), (0.10, 0.12, 0.22), stone, rot=(0, sx * 32, 0))
        h.add_box((sx * 0.395, 0.02, 2.065), (0.085, 0.10, 0.24), silver, rot=(0, sx * 18, 0),
                  top_scale=(0.25, 0.35), bottom_scale=(1.0, 1.0))
        h.add_box((sx * 0.44, 0.02, 2.20), (0.05, 0.06, 0.10), stone, rot=(0, sx * 4, 0),
                  top_scale=(0.1, 0.2))
    # glowing cyan eyes (aligned with the painted eye rows on the helm)
    for ex in (-0.09375, 0.09375):
        h.add_box((ex, -0.286, 1.757), (0.075, 0.016, 0.095), eye)
    # crimson horsehair plume arcing back from the crest
    h.add_box((0.0, 0.0, 2.095), (0.11, 0.30, 0.15), plume, rot=(-10, 0, 0))
    h.add_box((0.0, 0.145, 2.07), (0.11, 0.26, 0.15), plume, rot=(-34, 0, 0))
    h.add_box((0.0, 0.29, 1.975), (0.105, 0.26, 0.14), plume, rot=(-62, 0, 0))
    h.add_box((0.0, 0.365, 1.82), (0.10, 0.24, 0.13), plume, rot=(-82, 0, 0))
    h.add_box((0.0, 0.385, 1.63), (0.095, 0.22, 0.12), plume, rot=(-96, 0, 0))
    h.add_box((0.0, 0.385, 1.47), (0.09, 0.17, 0.11), deep, rot=(-100, 0, 0))
    # bright plume spine highlight
    h.add_box((0.0, 0.02, 2.175), (0.045, 0.28, 0.035), "solid:igris_plume_bright", rot=(-10, 0, 0))
    h.add_box((0.0, 0.24, 2.065), (0.04, 0.22, 0.032), "solid:igris_plume_bright", rot=(-48, 0, 0))
    # crest fin
    h.add_box((0.0, -0.20, 2.07), (0.06, 0.14, 0.15), silver, rot=(24, 0, 0))

    # ---------------- body ----------------
    b = _gb(groups, "mesh_body", "body")
    b.add_skin_box((0, 0, 1.125), (0.5, 0.25, 0.75), stem, "body",
                   overlay_part="body_overlay", overlay_grow=(0.045, 0.045, 0.035))
    # gorget, cuirass, abs plate, belt
    b.add_box((0.0, 0.0, 1.475), (0.40, 0.32, 0.09), stone)
    b.add_box((0.0, -0.148, 1.28), (0.54, 0.075, 0.44), stone)
    b.add_box((0.0, -0.195, 1.30), (0.095, 0.035, 0.36), silver)
    b.add_box((0.0, -0.20, 1.36), (0.30, 0.03, 0.055), silver)
    b.add_box((0.0, -0.148, 0.995), (0.44, 0.06, 0.16), stone)
    b.add_box((0.0, -0.155, 1.10), (0.30, 0.05, 0.055), gun)
    b.add_box((0.0, 0.0, 0.90), (0.56, 0.32, 0.075), gun)
    b.add_box((0.0, -0.168, 0.90), (0.11, 0.035, 0.095), gold)
    b.add_box((0.0, -0.18, 0.90), (0.05, 0.02, 0.05), "atlas:igris_eye_glow", rot=(0, 45, 0))
    # layered pauldrons on both shoulders (attached to body so they stay broad)
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.40, 0.0, 1.495), (0.38, 0.40, 0.11), stone, rot=(0, sx * -10, 0))
        b.add_box((sx * 0.475, 0.0, 1.405), (0.30, 0.38, 0.11), stone, rot=(0, sx * -26, 0))
        b.add_box((sx * 0.40, -0.10, 1.535), (0.30, 0.11, 0.045), silver, rot=(0, sx * -10, 0))
        b.add_box((sx * 0.535, 0.0, 1.45), (0.09, 0.36, 0.05), silver, rot=(0, sx * -30, 0))
        # outward shoulder spikes
        b.add_box((sx * 0.605, 0.0, 1.545), (0.075, 0.09, 0.20), silver, rot=(0, sx * 48, 0),
                  top_scale=(0.15, 0.25), bottom_scale=(1, 1))
        # side cape curtains
        b.add_box((sx * 0.34, 0.205, 0.80), (0.14, 0.06, 0.98), plume, rot=(0, 0, sx * 5),
                  top_scale=(0.8, 1), bottom_scale=(1.15, 1))
        b.add_box((sx * 0.375, 0.225, 0.34), (0.11, 0.035, 0.07), deep)
    # long crimson cape with silver trim and emblem
    b.add_box((0.0, 0.21, 0.90), (0.68, 0.06, 1.24), plume, top_scale=(0.84, 1.0), bottom_scale=(1.12, 1.0))
    b.add_box((0.0, 0.246, 0.30), (0.74, 0.035, 0.065), deep, top_scale=(0.98, 1), bottom_scale=(1.0, 1))
    b.add_box((0.0, 0.25, 1.26), (0.19, 0.016, 0.19), silver, rot=(45, 0, 0))
    b.add_box((0.0, 0.26, 1.26), (0.10, 0.016, 0.10), eye, rot=(45, 0, 0))
    b.add_box((0.0, 0.262, 0.80), (0.055, 0.012, 0.72), deep, top_scale=(1, 1), bottom_scale=(0.5, 1))
    # front tabard (crimson with silver spear stripe)
    b.add_box((0.0, -0.165, 0.71), (0.26, 0.04, 0.54), plume, top_scale=(1.0, 1.0), bottom_scale=(0.16, 1.0))
    b.add_box((0.0, -0.19, 0.82), (0.055, 0.016, 0.30), silver, bottom_scale=(0.5, 1.0))
    b.add_box((0.0, -0.196, 0.96), (0.10, 0.02, 0.065), gun)

    # ---------------- right arm ----------------
    ra = _gb(groups, "mesh_right_arm", "right_arm")
    ra.add_skin_box((0.375, 0, 1.125), (0.25, 0.25, 0.75), stem, "right_arm",
                    overlay_part="right_arm_overlay", overlay_grow=(0.035, 0.035, 0.035))
    ra.add_box((0.375, 0.0, 0.955), (0.31, 0.31, 0.27), stone)
    ra.add_box((0.375, 0.0, 1.085), (0.335, 0.335, 0.05), silver)
    ra.add_box((0.375, -0.16, 1.00), (0.15, 0.03, 0.035), eye)
    ra.add_box((0.375, 0.175, 1.08), (0.075, 0.085, 0.11), silver, rot=(28, 0, 0), top_scale=(0.3, 0.3))
    ra.add_box((0.375, 0.0, 0.775), (0.275, 0.275, 0.10), gun)

    # ---------------- left arm + shield ----------------
    la = _gb(groups, "mesh_left_arm", "left_arm")
    la.add_skin_box((-0.375, 0, 1.125), (0.25, 0.25, 0.75), stem, "left_arm",
                    overlay_part="left_arm_overlay", overlay_grow=(0.035, 0.035, 0.035))
    la.add_box((-0.375, 0.0, 0.955), (0.31, 0.31, 0.27), stone)
    la.add_box((-0.375, 0.0, 1.085), (0.335, 0.335, 0.05), silver)
    la.add_box((-0.375, 0.175, 1.08), (0.075, 0.085, 0.11), silver, rot=(28, 0, 0), top_scale=(0.3, 0.3))
    la.add_box((-0.375, 0.0, 0.775), (0.275, 0.275, 0.10), gun)
    # kite-ish tower shield carried on the left forearm, facing forward
    sx, sy, sz = -0.55, -0.265, 1.045
    la.add_box((sx, sy, sz), (0.46, 0.075, 0.72), stone)
    la.add_box((sx, sy - 0.05, sz), (0.37, 0.035, 0.60), gun)
    la.add_box((sx, sy - 0.04, sz + 0.345), (0.48, 0.06, 0.06), silver)
    la.add_box((sx, sy - 0.04, sz - 0.345), (0.46, 0.06, 0.06), silver, top_scale=(1, 1), bottom_scale=(0.72, 1))
    la.add_box((sx - 0.215, sy - 0.04, sz), (0.055, 0.06, 0.66), silver)
    la.add_box((sx + 0.215, sy - 0.04, sz), (0.055, 0.06, 0.66), silver)
    la.add_box((sx, sy - 0.07, sz + 0.075), (0.20, 0.035, 0.20), eye, rot=(0, 45, 0))
    la.add_box((sx, sy - 0.08, sz + 0.075), (0.095, 0.035, 0.095), silver, rot=(0, 45, 0))
    la.add_box((sx, sy - 0.075, sz - 0.18), (0.055, 0.035, 0.26), eye)
    la.add_box((sx, sy - 0.075, sz + 0.29), (0.22, 0.035, 0.045), eye)

    # ---------------- legs ----------------
    for sx, bone, name, part, ov in (
        (1.0, "right_leg", "mesh_right_leg", "right_leg", "right_leg_overlay"),
        (-1.0, "left_leg", "mesh_left_leg", "left_leg", "left_leg_overlay"),
    ):
        lg = _gb(groups, name, bone)
        lg.add_skin_box((sx * 0.125, 0, 0.375), (0.25, 0.25, 0.75), stem, part,
                        overlay_part=ov, overlay_grow=(0.035, 0.035, 0.025))
        lg.add_box((sx * 0.125, -0.14, 0.545), (0.27, 0.065, 0.34), stone)
        lg.add_box((sx * 0.125, -0.16, 0.355), (0.23, 0.085, 0.15), silver)
        lg.add_box((sx * 0.125, -0.205, 0.37), (0.075, 0.055, 0.20), silver, rot=(28, 0, 0), top_scale=(0.3, 0.4))
        lg.add_box((sx * 0.125, -0.15, 0.17), (0.27, 0.065, 0.26), stone)
        lg.add_box((sx * 0.125, -0.155, 0.155), (0.085, 0.04, 0.23), silver)
        lg.add_box((sx * 0.125, -0.03, 0.045), (0.29, 0.35, 0.09), gun)
        lg.add_box((sx * 0.125, -0.14, 0.085), (0.295, 0.16, 0.05), silver)

    # ---------------- greatsword ----------------
    d = _gb(groups, "mesh_sword", "igris_sword")
    W = "weapon:igris_longsword:"
    dy = -0.185
    d.add_box((0.375, dy, 0.38), (0.15, 0.045, 0.64), W + "0")            # blade z 0.06..0.70
    d.add_box((0.375, dy, 0.035), (0.15, 0.045, 0.06), W + "0", top_scale=(1, 1), bottom_scale=(0.06, 0.45))
    d.add_box((0.375 + 0.083, dy, 0.38), (0.018, 0.052, 0.64), W + "1")   # cyan edges
    d.add_box((0.375 - 0.083, dy, 0.38), (0.018, 0.052, 0.64), W + "1")
    d.add_box((0.375, dy - 0.027, 0.40), (0.036, 0.012, 0.52), W + "3")   # rune fuller
    d.add_box((0.375, dy + 0.027, 0.40), (0.036, 0.012, 0.52), W + "3")
    d.add_box((0.375, dy, 0.715), (0.34, 0.075, 0.055), W + "2")          # guard
    d.add_box((0.375 + 0.165, dy, 0.725), (0.062, 0.082, 0.11), W + "2")
    d.add_box((0.375 - 0.165, dy, 0.725), (0.062, 0.082, 0.11), W + "2")
    d.add_box((0.375, dy, 0.80), (0.055, 0.055, 0.15), W + "2")           # grip
    d.add_box((0.375, dy, 0.887), (0.085, 0.075, 0.05), W + "2")          # pommel
    d.add_box((0.375, dy, 0.917), (0.05, 0.05, 0.035), W + "3")

    return groups


def build_igris(collection, matlib: MatLib, *, arm_name="igris_rig", location=(0, 0, 0),
                rotation=(0, 0, 0)):
    arm = build_armature("igris", arm_name, collection, location=location, rotation=rotation)
    groups = build_igris_meshes(arm, matlib)
    objs = {name: gb.finalize(collection, matlib, armature=arm) for name, gb in groups.items()}
    return arm, objs


# ===========================================================================
# KASAKA, THE VENOM-FANGED
# ===========================================================================
def build_kasaka_meshes(arm, matlib: MatLib):
    groups: dict[str, GeoBuilder] = {}
    stem = KASAKA_STEM
    scale_a = "atlas:kasaka_scale"
    cyan = "atlas:kasaka_cyan"
    venom = "atlas:kasaka_venom"
    fang = "atlas:kasaka_fang"
    silver = "atlas:weapon_silver"
    dark = "atlas:weapon_dark_steel"
    obsidian = "atlas:weapon_obsidian"

    # ---------------- root: coiled base rings ----------------
    r = _gb(groups, "mesh_body", "root")
    r.add_torus((0.0, 0.10, 0.21), 0.54, 0.185, scale_a, major_seg=20, minor_seg=8, axis="Z")
    r.add_torus((0.0, 0.10, 0.045), 0.66, 0.032, venom, major_seg=24, minor_seg=6, axis="Z")
    r.add_torus((0.0, 0.10, 0.075), 0.61, 0.020, cyan, major_seg=24, minor_seg=6, axis="Z")
    # belly scutes showing at the front of the bottom coil
    for i, a in enumerate((-0.55, 0.0, 0.55)):
        x = 0.54 * math.sin(a)
        y = 0.10 - 0.54 * math.cos(a) - 0.185
        r.add_box((x, y, 0.21), (0.21, 0.05, 0.19), silver, rot=(0, 0, math.degrees(a) * 0.9))
    # scale bridge between the base coil and the rising torso
    r.add_box((0.0, 0.02, 0.37), (0.58, 0.54, 0.17), scale_a, top_scale=(0.9, 0.9))

    # ---------------- body: second coil + rising torso + hood (bone: body) ----------------
    b = _gb(groups, "mesh_body", "body")
    b.add_torus((0.0, 0.08, 0.49), 0.42, 0.16, scale_a, major_seg=18, minor_seg=8, axis="Z")
    b.add_skin_box((0.0, 0.0, 0.86), (0.48, 0.44, 0.56), stem, "body",
                   overlay_part="body_overlay", overlay_grow=(0.035, 0.035, 0.03))
    for sx in (-1.0, 1.0):
        b.add_cylinder((sx * 0.29, 0.06, 0.86), 0.15, 0.50, scale_a, segments=10, radius_top=0.11)
        b.add_box((sx * 0.29, -0.075, 0.66), (0.16, 0.11, 0.22), dark, rot=(14, 0, 0))
    # pale belly scutes up the front
    for z, w in ((0.62, 0.34), (0.715, 0.36), (0.81, 0.36), (0.905, 0.33), (1.0, 0.28)):
        b.add_box((0.0, -0.235, z), (w, 0.05, 0.068), silver)
    # cyan neck ring just under the head
    b.add_box((0.0, -0.01, 1.115), (0.54, 0.50, 0.045), cyan)
    # flared cobra hood with cyan rims and venom markings
    for sx in (-1.0, 1.0):
        b.add_box((sx * 0.36, 0.08, 1.04), (0.26, 0.46, 0.50), scale_a, rot=(0, sx * 24, 0))
        b.add_box((sx * 0.555, 0.09, 1.09), (0.10, 0.43, 0.52), cyan, rot=(0, sx * 30, 0))
        b.add_box((sx * 0.52, 0.10, 1.375), (0.075, 0.13, 0.21), venom, rot=(0, sx * 24, 0),
                  top_scale=(0.15, 0.3))
        # venom "eye" markings on the front of the hood
        b.add_box((sx * 0.415, -0.158, 1.075), (0.11, 0.02, 0.17), venom, rot=(0, sx * 24, 0))
        b.add_box((sx * 0.418, -0.172, 1.075), (0.048, 0.02, 0.085), cyan, rot=(0, sx * 24, 0))
    # dorsal venom spines
    b.add_box((0.0, 0.27, 0.62), (0.10, 0.14, 0.24), venom, rot=(-36, 0, 0),
              top_scale=(0.15, 0.3), bottom_scale=(1, 1))
    b.add_box((0.0, 0.285, 0.80), (0.10, 0.14, 0.26), venom, rot=(-42, 0, 0),
              top_scale=(0.15, 0.3), bottom_scale=(1, 1))
    b.add_box((0.0, 0.29, 0.98), (0.09, 0.13, 0.22), cyan, rot=(-48, 0, 0),
              top_scale=(0.15, 0.3), bottom_scale=(1, 1))
    b.add_box((0.0, 0.235, 1.10), (0.11, 0.08, 0.14), venom, rot=(-56, 0, 0),
              top_scale=(0.2, 0.4), bottom_scale=(1, 1))

    # ---------------- head (bone: head) ----------------
    h = _gb(groups, "mesh_head", "head")
    h.add_skin_box((0.0, -0.03, 1.34), (0.60, 0.54, 0.44), stem, "head",
                   overlay_part="hat", overlay_grow=(0.04, 0.04, 0.04))
    # upper snout
    h.add_box((0.0, -0.45, 1.205), (0.46, 0.36, 0.17), scale_a)
    h.add_box((0.0, -0.46, 1.30), (0.30, 0.30, 0.035), cyan)
    h.add_box((0.0, -0.455, 1.33), (0.14, 0.18, 0.03), venom)
    for sx in (-1.0, 1.0):
        h.add_box((sx * 0.125, -0.612, 1.222), (0.06, 0.03, 0.05), obsidian)
        h.add_box((sx * 0.125, -0.630, 1.222), (0.04, 0.014, 0.035), venom)
    # brow ridges + backswept horns
    for sx in (-1.0, 1.0):
        h.add_box((sx * 0.19, -0.315, 1.475), (0.24, 0.09, 0.075), scale_a, rot=(0, sx * 15, 0))
        h.add_box((sx * 0.245, 0.14, 1.54), (0.11, 0.17, 0.22), dark, rot=(-36, sx * 14, 0),
                  top_scale=(0.3, 0.4))
        h.add_box((sx * 0.30, 0.29, 1.67), (0.085, 0.15, 0.24), dark, rot=(-60, sx * 18, 0),
                  top_scale=(0.12, 0.2))
        h.add_box((sx * 0.335, 0.42, 1.80), (0.065, 0.11, 0.18), cyan, rot=(-76, sx * 16, 0),
                  top_scale=(0.1, 0.2))
    # glowing cyan snake eyes (dark socket -> glow -> bright vertical slit)
    for ex in (-0.125, 0.125):
        h.add_box((ex, -0.328, 1.385), (0.14, 0.02, 0.10), obsidian)
        h.add_box((ex, -0.340, 1.385), (0.10, 0.014, 0.070), "solid:eye_cyan")
        h.add_box((ex, -0.350, 1.385), (0.032, 0.012, 0.078), "solid:eye_cyan_hi")
    h.add_box((0.0, 0.30, 1.50), (0.10, 0.16, 0.24), venom, rot=(-42, 0, 0), top_scale=(0.15, 0.3))
    h.add_box((0.0, 0.40, 1.62), (0.08, 0.13, 0.20), cyan, rot=(-60, 0, 0), top_scale=(0.15, 0.3))
    # upper fangs hanging from the snout front, tipped with venom glow
    for sx in (-1.0, 1.0):
        h.add_box((sx * 0.185, -0.60, 1.005), (0.075, 0.075, 0.26), fang,
                  top_scale=(1, 1), bottom_scale=(0.10, 0.10))
        h.add_box((sx * 0.185, -0.60, 0.862), (0.034, 0.034, 0.06), "atlas:venom_glow",
                  top_scale=(0.6, 0.6), bottom_scale=(0.1, 0.1))
        h.add_box((sx * 0.07, -0.61, 1.055), (0.05, 0.05, 0.15), fang,
                  top_scale=(1, 1), bottom_scale=(0.12, 0.12))

    # ---------------- jaw (bone: kasaka_jaw) ----------------
    j = _gb(groups, "mesh_jaw", "kasaka_jaw")
    j.add_box((0.0, -0.42, 0.985), (0.40, 0.36, 0.10), scale_a)
    j.add_box((0.0, -0.44, 1.04), (0.30, 0.30, 0.028), venom)
    j.add_box((0.0, -0.605, 0.985), (0.28, 0.05, 0.085), dark)
    for sx in (-1.0, 1.0):
        # lower fangs pointing up from the front lip (in front of the snout)
        j.add_box((sx * 0.10, -0.652, 1.085), (0.054, 0.054, 0.11), fang,
                  top_scale=(0.10, 0.10), bottom_scale=(1, 1))
        j.add_box((sx * 0.10, -0.652, 1.152), (0.028, 0.028, 0.04), "atlas:venom_glow",
                  top_scale=(0.1, 0.1), bottom_scale=(0.7, 0.7))
    # venom drool strand under the chin
    j.add_box((0.0, -0.645, 0.90), (0.06, 0.045, 0.15), "atlas:venom_glow",
              top_scale=(1, 1), bottom_scale=(0.25, 0.4))

    # ---------------- tail (bone: kasaka_tail) ----------------
    t = _gb(groups, "mesh_tail", "kasaka_tail")
    t.add_box((0.0, 0.52, 0.31), (0.36, 0.34, 0.30), scale_a)
    t.add_box((0.0, 0.68, 0.41), (0.31, 0.29, 0.27), scale_a, rot=(-16, 0, 0))
    t.add_box((0.0, 0.85, 0.55), (0.27, 0.26, 0.24), scale_a, rot=(-26, 0, 0))
    t.add_box((0.0, 1.00, 0.72), (0.23, 0.23, 0.22), scale_a, rot=(-36, 0, 0))
    t.add_box((0.0, 1.12, 0.90), (0.19, 0.19, 0.20), scale_a, rot=(-46, 0, 0))
    # venom glow spines + cyan rattle tip
    t.add_box((0.0, 0.66, 0.60), (0.08, 0.11, 0.20), venom, rot=(-40, 0, 0), top_scale=(0.12, 0.3))
    t.add_box((0.0, 0.85, 0.74), (0.075, 0.10, 0.19), venom, rot=(-48, 0, 0), top_scale=(0.12, 0.3))
    t.add_box((0.0, 1.02, 0.90), (0.065, 0.09, 0.18), cyan, rot=(-56, 0, 0), top_scale=(0.12, 0.3))
    t.add_box((0.0, 1.27, 1.24), (0.14, 0.14, 0.20), venom, rot=(-48, 0, 0), top_scale=(0.2, 0.25))
    t.add_box((0.0, 1.335, 1.355), (0.08, 0.08, 0.13), cyan, rot=(-48, 0, 0), top_scale=(0.08, 0.12))
    # pale underside scutes
    for cy, cz, w in ((0.52, 0.155, 0.26), (0.70, 0.275, 0.23), (0.88, 0.425, 0.20), (1.05, 0.59, 0.17)):
        t.add_box((0.0, cy, cz), (w, 0.17, 0.045), silver, rot=(-25, 0, 0))

    # ---------------- splayed legs (bones: right_leg / left_leg) ----------------
    for sx, bone, name, part, ov in (
        (1.0, "right_leg", "mesh_right_leg", "right_leg", "right_leg_overlay"),
        (-1.0, "left_leg", "mesh_left_leg", "left_leg", "left_leg_overlay"),
    ):
        lg = _gb(groups, name, bone)
        lg.add_skin_box((sx * 0.63, -0.12, 0.20), (0.22, 0.28, 0.38), stem, part,
                        overlay_part=ov, overlay_grow=(0.025, 0.025, 0.02))
        # shoulder scale plate joining the limb to the coil
        lg.add_box((sx * 0.54, -0.10, 0.36), (0.24, 0.30, 0.14), scale_a, rot=(0, sx * -14, 0))
        # white toe claws
        for dx in (-0.07, 0.0, 0.07):
            lg.add_box((sx * 0.63 + dx, -0.305, 0.045), (0.055, 0.12, 0.08), fang,
                       rot=(0, 0, dx * -180), top_scale=(0.9, 1.0), bottom_scale=(0.7, 1.0))
        lg.add_box((sx * 0.72, -0.185, 0.27), (0.055, 0.10, 0.11), venom, rot=(-30, 0, 0),
                   top_scale=(0.15, 0.3))

    return groups


def build_kasaka(collection, matlib: MatLib, *, arm_name="kasaka_rig", location=(0, 0, 0),
                 rotation=(0, 0, 0)):
    arm = build_armature("kasaka", arm_name, collection, location=location, rotation=rotation)
    groups = build_kasaka_meshes(arm, matlib)
    objs = {name: gb.finalize(collection, matlib, armature=arm) for name, gb in groups.items()}
    return arm, objs


# ===========================================================================
# SHOWCASE WEAPONS (origin at guard, blade along +Z, front faces -Y)
# ===========================================================================
def _wkey(weapon: str, slot: int) -> str:
    return f"weapon:{weapon}:{slot}"


def _dagger_jinwoo(g: GeoBuilder):
    W = "weapon:jinwoo_dagger:"
    g.add_box((0, 0, -0.11), (0.055, 0.05, 0.16), W + "2")
    g.add_box((0, 0, -0.205), (0.08, 0.065, 0.035), W + "3")
    g.add_box((0, 0, -0.015), (0.22, 0.07, 0.045), W + "2")
    for sx in (-1, 1):
        g.add_box((sx * 0.105, 0, 0.012), (0.042, 0.075, 0.085), W + "2")
    g.add_box((0, 0, 0.31), (0.10, 0.032, 0.60), W + "0")
    g.add_box((0, 0, 0.70), (0.10, 0.032, 0.18), W + "0", top_scale=(0.06, 0.4))
    for sx in (-1, 1):
        g.add_box((sx * 0.058, 0, 0.31), (0.016, 0.036, 0.60), W + "1")
        g.add_box((sx * 0.030, 0, 0.70), (0.014, 0.036, 0.15), W + "1", rot=(0, sx * -6, 0), top_scale=(0.5, 0.6))
        g.add_box((0, sx * 0.021, 0.33), (0.026, 0.010, 0.52), W + "3")
        g.add_box((0, sx * 0.021, 0.70), (0.020, 0.010, 0.15), W + "3", top_scale=(0.4, 1))


def _dagger_kasaka(g: GeoBuilder):
    W = "weapon:kasaka_fang:"
    g.add_box((0, 0, -0.09), (0.06, 0.055, 0.16), W + "2")
    g.add_box((0, 0, -0.18), (0.085, 0.07, 0.035), W + "3")
    g.add_box((0, 0, 0.0), (0.24, 0.075, 0.05), W + "2")
    for sx in (-1, 1):
        g.add_box((sx * 0.105, 0, -0.035), (0.045, 0.06, 0.12), W + "2",
                  top_scale=(1, 1), bottom_scale=(0.12, 0.55))
    # curved venom-fang blade in three segments
    g.add_box((0.015, 0, 0.27), (0.11, 0.034, 0.48), W + "0", rot=(0, 8, 0))
    g.add_box((0.03, 0, 0.62), (0.09, 0.034, 0.24), W + "0", rot=(0, -12, 0))
    g.add_box((-0.005, 0, 0.82), (0.085, 0.034, 0.20), W + "0", rot=(0, -26, 0), top_scale=(0.05, 0.4))
    g.add_box((0.082, 0, 0.27), (0.018, 0.038, 0.48), W + "1", rot=(0, 8, 0))
    g.add_box((0.086, 0, 0.62), (0.018, 0.038, 0.24), W + "1", rot=(0, -12, 0))
    g.add_box((-0.040, 0, 0.82), (0.016, 0.038, 0.16), W + "1", rot=(0, -26, 0), top_scale=(0.5, 0.6))
    for sy in (-1, 1):
        g.add_box((0.015, sy * 0.022, 0.27), (0.030, 0.010, 0.40), W + "3", rot=(0, 8, 0))
        g.add_box((0.03, sy * 0.022, 0.62), (0.026, 0.010, 0.18), W + "3", rot=(0, -12, 0))
        g.add_box((-0.005, sy * 0.022, 0.82), (0.022, 0.010, 0.15), W + "3", rot=(0, -26, 0))


def _sword_knight_killer(g: GeoBuilder):
    W = "weapon:knight_killer:"
    g.add_box((0, 0, -0.13), (0.065, 0.06, 0.20), W + "2")
    g.add_box((0, 0, -0.25), (0.09, 0.075, 0.04), W + "3")
    g.add_box((0, 0, -0.01), (0.30, 0.08, 0.05), W + "2")
    for sx in (-1, 1):
        g.add_box((sx * 0.165, 0, 0.025), (0.07, 0.08, 0.13), W + "2", rot=(0, sx * 20, 0), top_scale=(0.3, 0.7))
        g.add_box((0, sx * 0.045, 0.0), (0.06, 0.02, 0.06), W + "3", rot=(0, 45, 0))
        g.add_box((sx * 0.074, 0, 0.42), (0.018, 0.042, 0.82), W + "1")
        g.add_box((sx * 0.034, 0, 0.925), (0.016, 0.042, 0.15), W + "1", rot=(0, sx * -9, 0), top_scale=(0.45, 0.6))
        g.add_box((0, sx * 0.025, 0.44), (0.032, 0.012, 0.64), W + "3")
    g.add_box((0, 0, 0.42), (0.13, 0.038, 0.82), W + "0")
    g.add_box((0, 0, 0.925), (0.13, 0.038, 0.18), W + "0", top_scale=(0.05, 0.35))


def _daggers_demon_king(g: GeoBuilder):
    W = "weapon:demon_king_daggers:"

    # Angle each dagger inward so the pair crosses, with each box rotated about
    # its own centre after the centre has been rotated around the origin.
    def tb(x, y, z, sx, sy, sz, slot, extra_rot=0.0, top_scale=(1, 1), bottom_scale=(1, 1)):
        for side in (-1, 1):
            ang = math.radians(-side * 14.0)
            ca, sa = math.cos(ang), math.sin(ang)
            # box centers rotate around origin in XZ, then translate along X
            cx = x * ca + z * sa + side * -0.13
            cz = -x * sa + z * ca
            g.add_box((cx, y, cz), (sx, sy, sz), W + str(slot),
                      rot=(0, math.degrees(ang) + extra_rot, 0), top_scale=top_scale, bottom_scale=bottom_scale)

    tb(0, 0, -0.13, 0.055, 0.05, 0.17, 2)
    tb(0, 0, -0.225, 0.08, 0.065, 0.035, 3)
    tb(0, 0, -0.025, 0.20, 0.065, 0.04, 2)
    tb(0.10, 0, 0.0, 0.04, 0.07, 0.08, 2, extra_rot=25)
    tb(-0.10, 0, 0.0, 0.04, 0.07, 0.08, 2, extra_rot=-25)
    tb(0, 0, 0.20, 0.095, 0.032, 0.40, 0)
    tb(0.03, 0, 0.52, 0.085, 0.032, 0.26, 0, extra_rot=-14)
    tb(-0.015, 0, 0.74, 0.08, 0.032, 0.20, 0, extra_rot=12, top_scale=(0.05, 0.35))
    for sx in (-1, 1):
        tb(sx * 0.055, 0, 0.20, 0.014, 0.036, 0.40, 1)
        tb(0.03 + 0.05, 0, 0.52, 0.014, 0.036, 0.26, 1, extra_rot=-14)
        tb(-0.015 - 0.032, 0, 0.74, 0.014, 0.036, 0.16, 1, extra_rot=12, top_scale=(0.5, 0.6))
        tb(0.03, sx * 0.021, 0.52, 0.020, 0.010, 0.20, 3, extra_rot=-14)
        tb(0, sx * 0.021, 0.20, 0.024, 0.010, 0.30, 3)


def _sword_kamish(g: GeoBuilder):
    W = "weapon:kamish_wrath:"
    g.add_box((0, 0, -0.17), (0.07, 0.065, 0.26), W + "2")
    g.add_box((0, 0, -0.32), (0.11, 0.09, 0.05), W + "3")
    g.add_box((0, 0, -0.365), (0.06, 0.06, 0.05), W + "2", top_scale=(1, 1), bottom_scale=(0.12, 0.12))
    g.add_box((0, 0, -0.01), (0.44, 0.09, 0.07), W + "2")
    for sx in (-1, 1):
        g.add_box((sx * 0.24, 0, 0.05), (0.10, 0.085, 0.18), W + "2", rot=(0, sx * 24, 0), top_scale=(0.25, 0.45))
        g.add_box((sx * 0.20, -0.052, 0.012), (0.055, 0.022, 0.055), W + "1", rot=(0, 45, 0))
        g.add_box((sx * 0.20, 0.052, 0.012), (0.055, 0.022, 0.055), W + "1", rot=(0, 45, 0))
        g.add_box((sx * 0.155, 0, 0.14), (0.085, 0.045, 0.13), W + "0", rot=(0, sx * 32, 0), top_scale=(0.35, 0.8))
        g.add_box((sx * 0.194, 0, 0.152), (0.018, 0.05, 0.125), W + "1", rot=(0, sx * 32, 0), top_scale=(0.35, 0.8))
        g.add_box((sx * 0.126, 0, 0.44), (0.022, 0.056, 0.86), W + "1")
        g.add_box((sx * 0.052, 0, 0.98), (0.02, 0.056, 0.18), W + "1", rot=(0, sx * -11, 0), top_scale=(0.45, 0.6))
        g.add_box((0, sx * 0.031, 0.44), (0.05, 0.014, 0.80), W + "3")
    g.add_box((0, 0, 0.44), (0.23, 0.05, 0.86), W + "0")
    g.add_box((0, 0, 0.98), (0.23, 0.05, 0.22), W + "0", top_scale=(0.05, 0.35))


def _sword_igris(g: GeoBuilder):
    W = "weapon:igris_longsword:"
    g.add_box((0, 0, -0.16), (0.065, 0.06, 0.24), W + "2")
    g.add_box((0, 0, -0.30), (0.10, 0.085, 0.05), W + "2")
    g.add_box((0, 0, -0.345), (0.055, 0.055, 0.055), W + "3", rot=(0, 45, 0))
    g.add_box((0, 0, -0.01), (0.44, 0.095, 0.07), W + "2")
    for sx in (-1, 1):
        g.add_box((sx * 0.22, 0, 0.0), (0.10, 0.095, 0.15), W + "2", rot=(0, sx * 22, 0), top_scale=(0.35, 0.6))
        g.add_box((0, sx * 0.056, 0.0), (0.075, 0.02, 0.075), W + "3", rot=(0, 45, 0))
        g.add_box((sx * 0.110, 0, 0.48), (0.02, 0.058, 0.88), W + "1")
        g.add_box((sx * 0.048, 0, 1.03), (0.018, 0.058, 0.18), W + "1", rot=(0, sx * -11, 0), top_scale=(0.45, 0.6))
        g.add_box((0, sx * 0.034, 0.50), (0.04, 0.014, 0.70), W + "3")
        g.add_box((sx * 0.15, 0, 0.10), (0.085, 0.05, 0.10), W + "0", rot=(0, sx * 35, 0), top_scale=(0.35, 0.8))
    g.add_box((0, 0, 0.48), (0.20, 0.052, 0.88), W + "0")
    g.add_box((0, 0, 1.03), (0.20, 0.052, 0.22), W + "0", top_scale=(0.05, 0.35))


WEAPON_BUILDERS = {
    "jinwoo_dagger": _dagger_jinwoo,
    "kasaka_fang": _dagger_kasaka,
    "knight_killer": _sword_knight_killer,
    "demon_king_daggers": _daggers_demon_king,
    "kamish_wrath": _sword_kamish,
    "igris_longsword": _sword_igris,
}

WEAPON_DISPLAY_HEIGHT = {
    # z offset applied to the object so that the grip floats above a pedestal
    "jinwoo_dagger": 0.42,
    "kasaka_fang": 0.42,
    "knight_killer": 0.38,
    "demon_king_daggers": 0.42,
    "kamish_wrath": 0.36,
    "igris_longsword": 0.36,
}


def build_weapon_geo(weapon: str) -> GeoBuilder:
    g = GeoBuilder(weapon, None)
    WEAPON_BUILDERS[weapon](g)
    return g
