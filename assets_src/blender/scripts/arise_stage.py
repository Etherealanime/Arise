"""Static stage props for the Arise scenes (pure geometry built into GeoBuilders)."""
from __future__ import annotations

import math

from blender_arise_lib import GeoBuilder, add_text, quadrant_uv


class Placer:
    """Local -> world placer with uniform scale + Z yaw (for rotated figures)."""

    def __init__(self, ox=0.0, oy=0.0, oz=0.0, rot_z=0.0, scale=1.0):
        self.ox, self.oy, self.oz = ox, oy, oz
        self.rz = math.radians(rot_z)
        self.scale = scale
        self._c, self._s = math.cos(self.rz), math.sin(self.rz)

    def pt(self, x, y, z):
        s = self.scale
        return (self.ox + s * (x * self._c - y * self._s),
                self.oy + s * (x * self._s + y * self._c),
                self.oz + s * z)

    def box(self, gb: GeoBuilder, x, y, z, sx, sy, sz, mat, *, rot=None, **kw):
        r = rot or (0.0, 0.0, 0.0)
        r2 = (r[0], r[1], r[2] + math.degrees(self.rz))
        s = self.scale
        gb.add_box(self.pt(x, y, z), (sx * s, sy * s, sz * s), mat, rot=r2, **kw)

    def cyl(self, gb: GeoBuilder, x, y, z, radius, depth, mat, *, rot=None, radius_top=None, **kw):
        r = rot or (0.0, 0.0, 0.0)
        r2 = (r[0], r[1], r[2] + math.degrees(self.rz))
        s = self.scale
        gb.add_cylinder(self.pt(x, y, z), radius * s, depth * s, mat, rot=r2,
                        radius_top=None if radius_top is None else radius_top * s, **kw)


# ---------------------------------------------------------------------------
# Floors & simple structures
# ---------------------------------------------------------------------------
def tiled_floor(gb: GeoBuilder, x0, x1, y0, y1, z_top, tile, thick, mat):
    nx = max(1, int(round((x1 - x0) / tile)))
    ny = max(1, int(round((y1 - y0) / tile)))
    tw = (x1 - x0) / nx
    td = (y1 - y0) / ny
    for ix in range(nx):
        for iy in range(ny):
            cx = x0 + (ix + 0.5) * tw
            cy = y0 + (iy + 0.5) * td
            gb.add_box((cx, cy, z_top - thick * 0.5), (tw, td, thick), mat)


def block_wall(gb: GeoBuilder, x0, x1, y, z0, z1, cols, rows, mat_a, mat_b, thick=0.4):
    w = (x1 - x0) / cols
    h = (z1 - z0) / rows
    for ix in range(cols):
        for iz in range(rows):
            cx = x0 + (ix + 0.5) * w
            cz = z0 + (iz + 0.5) * h
            m = mat_a if (ix + iz) % 2 == 0 else mat_b
            gb.add_box((cx, y, cz), (w, thick, h), m)


def add_pillar(gb: GeoBuilder, x, y, z0, h, *, shaft="atlas:stage_stone",
               cap="atlas:stage_stone_light", glow="solid:glow_cyan",
               flame="solid:glow_cyan_hi", flame_hi="solid:glow_cyan", w=0.62):
    gb.add_box((x, y, z0 + 0.18), (w + 0.34, w + 0.34, 0.36), cap)
    gb.add_box((x, y, z0 + 0.36 + h * 0.5), (w, w, h), shaft)
    gb.add_box((x, y, z0 + 0.36 + h * 0.60), (w + 0.055, w + 0.055, 0.075), glow)
    gb.add_box((x, y, z0 + 0.36 + h * 0.30), (w + 0.04, w + 0.04, 0.035), "atlas:weapon_dark_steel")
    top = z0 + 0.36 + h
    gb.add_box((x, y, top + 0.11), (w + 0.26, w + 0.26, 0.22), cap)
    gb.add_cylinder((x, y, top + 0.33), 0.30, 0.22, "atlas:weapon_gunmetal", segments=10, radius_top=0.40)
    gb.add_box((x, y, top + 0.45), (0.46, 0.46, 0.055), "atlas:stage_ember")
    gb.add_cylinder((x, y, top + 0.73), 0.24, 0.50, flame, segments=7, radius_top=0.012)
    gb.add_cylinder((x, y, top + 0.63), 0.14, 0.36, flame_hi, segments=6, radius_top=0.012)
    gb.add_cylinder((x, y + 0.02, top + 0.94), 0.07, 0.20, flame, segments=5, radius_top=0.012)


def add_brazier(gb: GeoBuilder, x, y, z0=0.0, h=0.9, *, flame="solid:glow_orange",
                flame_hi="solid:glow_ember", bowl="atlas:weapon_gunmetal", ember="atlas:stage_ember"):
    gb.add_cylinder((x, y, z0 + 0.06), 0.30, 0.12, "atlas:stage_stone", segments=8)
    gb.add_cylinder((x, y, z0 + 0.12 + h * 0.5), 0.09, h, bowl, segments=8)
    gb.add_cylinder((x, y, z0 + 0.12 + h + 0.11), 0.32, 0.22, bowl, segments=10, radius_top=0.44)
    gb.add_box((x, y, z0 + 0.12 + h + 0.25), (0.58, 0.58, 0.07), ember)
    zf = z0 + 0.12 + h + 0.28
    gb.add_cylinder((x, y, zf + 0.26), 0.26, 0.52, flame, segments=7, radius_top=0.012)
    gb.add_cylinder((x - 0.12, y, zf + 0.17), 0.14, 0.34, flame_hi, segments=6, radius_top=0.012)
    gb.add_cylinder((x + 0.13, y + 0.05, zf + 0.14), 0.11, 0.28, flame, segments=6, radius_top=0.012)
    return (x, y, zf + 0.45)


def add_portal(gb: GeoBuilder, cx, cy, cz, radius, *, frame="atlas:portal_dark",
               disc="solid:glow_red", ring="solid:glow_violet", ring2="solid:glow_red",
               rim="atlas:portal_red", core="solid:glow_violet_hi", rune="solid:glow_red",
               base_mat="atlas:stage_stone", base_mat2="atlas:stage_stone_light", rot=None):
    rot = rot or (0.0, 0.0, 0.0)
    # stepped dais
    gb.add_box((cx, cy + 0.25, cz - radius - 0.55), (radius * 2.5, 1.5, 0.28), base_mat)
    gb.add_box((cx, cy + 0.22, cz - radius - 0.34), (radius * 2.05, 1.15, 0.16), base_mat2)
    gb.add_box((cx, cy + 0.2, cz - radius - 0.25), (radius * 1.7, 0.9, 0.05), "atlas:stage_floor_obsidian")
    # outer frame + glowing rings
    gb.add_torus((cx, cy, cz), radius + 0.14, 0.17, frame, major_seg=22, minor_seg=8, axis="Y")
    gb.add_torus((cx, cy - 0.06, cz), radius + 0.02, 0.05, rim, major_seg=22, minor_seg=6, axis="Y")
    gb.add_disc((cx, cy + 0.03, cz), radius - 0.02, disc, axis="Y", segments=26)
    gb.add_torus((cx, cy - 0.05, cz), radius * 0.63, 0.05, ring, major_seg=20, minor_seg=6, axis="Y")
    gb.add_torus((cx, cy - 0.07, cz), radius * 0.34, 0.045, ring2, major_seg=16, minor_seg=6, axis="Y")
    gb.add_sphere((cx, cy - 0.08, cz), radius * 0.16, core, segments=10, rings=6)
    # claw spikes around the frame
    for k in range(4):
        a = math.radians(45 + 90 * k)
        rr = radius + 0.44
        px, pz = cx + rr * math.sin(a), cz + rr * math.cos(a)
        gb.add_box((px, cy, pz), (0.18, 0.24, 0.36), frame, rot=(rot[0], math.degrees(a), rot[2]),
                   top_scale=(0.15, 0.3), bottom_scale=(1.0, 1.0))
    # floating rune crystals around the gate
    for k in range(6):
        a = math.radians(30 + 60 * k)
        rr = radius + 0.62
        px, pz = cx + rr * math.sin(a), cz + rr * math.cos(a)
        m = rune if k % 2 == 0 else ring
        gb.add_box((px, cy - 0.1, pz), (0.10, 0.10, 0.10), m, rot=(0, 45, 0))


def add_banner(gb: GeoBuilder, x, y, z_top, w, h, *, cloth="atlas:igris_crimson_plume",
               trim="atlas:gold_trim", emblem="atlas:igris_eye_glow", dark="atlas:weapon_deep_crimson"):
    gb.add_box((x, y, z_top), (w + 0.22, 0.075, 0.075), trim)
    for sx in (-1, 1):
        gb.add_box((x + sx * (w * 0.5 + 0.06), y, z_top - 0.12), (0.08, 0.08, 0.14), trim)
    gb.add_box((x, y - 0.02, z_top - h * 0.5 - 0.06), (w, 0.035, h), cloth)
    gb.add_box((x, y - 0.023, z_top - h - 0.08), (w * 0.62, 0.035, w * 0.62), cloth, rot=(0, 45, 0))
    gb.add_box((x, y - 0.03, z_top - h - 0.05), (w + 0.03, 0.04, 0.055), trim)
    gb.add_box((x, y - 0.045, z_top - h * 0.42), (w * 0.44, 0.03, w * 0.44), trim, rot=(0, 45, 0))
    gb.add_box((x, y - 0.058, z_top - h * 0.42), (w * 0.30, 0.03, w * 0.30), emblem, rot=(0, 45, 0))
    gb.add_box((x, y - 0.05, z_top - h * 0.80), (w * 0.9, 0.03, 0.05), dark)


def add_crystal(gb: GeoBuilder, x, y, z0, h, r=0.16, *, mat="atlas:ice_block",
                glow="atlas:ice_shadow", tilt=(0.0, 0.0, 0.0)):
    gb.add_cylinder((x, y, z0 + h * 0.5), r, h, mat, segments=6, radius_top=r * 0.22, rot=tilt)
    gb.add_cylinder((x, y, z0 + h * 0.62), r * 1.12, h * 0.30, glow, segments=6, radius_top=r * 0.36, rot=tilt)


def add_lantern_post(gb: GeoBuilder, x, y, z0=0.0, h=2.3, *, glow="solid:glow_cyan",
                     post="atlas:weapon_gunmetal", cap="atlas:stage_stone_light"):
    gb.add_box((x, y, z0 + 0.1), (0.34, 0.34, 0.2), cap)
    gb.add_box((x, y, z0 + 0.2 + h * 0.5), (0.13, 0.13, h), post)
    gb.add_box((x, y, z0 + 0.2 + h + 0.09), (0.38, 0.38, 0.06), cap)
    gb.add_box((x, y, z0 + 0.2 + h + 0.27), (0.26, 0.26, 0.30), glow)
    gb.add_box((x, y, z0 + 0.2 + h + 0.44), (0.30, 0.30, 0.04), post)
    gb.add_box((x, y, z0 + 0.2 + h + 0.52), (0.10, 0.10, 0.12), post, top_scale=(0.2, 0.2))


# ---------------------------------------------------------------------------
# Shadow soldiers & frost / horned giants
# ---------------------------------------------------------------------------
def add_shadow_soldier(gb: GeoBuilder, x, y, kind="ant", rot_z=0.0, scale=1.0, z0=0.0):
    p = Placer(x, y, z0, rot_z, scale)
    void = "atlas:shadow_void"
    plate = "atlas:shadow_plate"
    body = "solid:shadow_body"
    core = "solid:glow_violet"
    cyan = "solid:glow_cyan"
    aura = "atlas:shadow_aura"
    deep = "atlas:shadow_aura_deep"
    obs = "atlas:weapon_obsidian"
    plume = "atlas:igris_crimson_plume"
    deepc = "atlas:weapon_deep_crimson"

    # rising shadow smoke pool under every soldier
    p.cyl(gb, 0, 0, 0.045, 0.50, 0.09, aura, radius_top=0.34, segments=10)
    p.cyl(gb, 0, 0.08, 0.32, 0.34, 0.60, deep, radius_top=0.03, segments=8)

    if kind == "ant":
        for sx in (-1, 1):
            p.box(gb, sx * 0.13, 0, 0.38, 0.22, 0.24, 0.76, plate)
            p.box(gb, sx * 0.13, -0.04, 0.06, 0.26, 0.33, 0.12, void)
            # shoulders + spikes
            p.box(gb, sx * 0.33, 0.02, 1.34, 0.22, 0.26, 0.20, plate)
            p.box(gb, sx * 0.405, 0.02, 1.53, 0.075, 0.085, 0.26, plate,
                  rot=(0, sx * 26, 0), top_scale=(0.15, 0.25))
            # arms + forward-held shadow blades
            p.box(gb, sx * 0.37, -0.10, 1.02, 0.17, 0.18, 0.58, body, rot=(-32, 0, 0))
            p.box(gb, sx * 0.37, -0.50, 0.62, 0.055, 0.15, 0.72, plate,
                  rot=(-34, 0, 0), bottom_scale=(0.2, 0.4))
            p.box(gb, sx * 0.37, -0.31, 0.90, 0.10, 0.05, 0.06, core)
            # mandibles + antennae
            p.box(gb, sx * 0.10, -0.34, 1.42, 0.055, 0.17, 0.055, plate, rot=(0, sx * -18, sx * 12))
            p.box(gb, sx * 0.11, -0.17, 1.80, 0.04, 0.04, 0.25, plate, rot=(-18, sx * 14, 0))
            p.box(gb, sx * 0.22, 0.20, 1.62, 0.09, 0.09, 0.30, aura,
                  rot=(12, sx * 16, 0), top_scale=(0.15, 0.3))
            p.box(gb, sx * 0.09, -0.318, 1.57, 0.075, 0.02, 0.042, core)
        p.box(gb, 0, 0.02, 1.08, 0.48, 0.28, 0.66, body, rot=(10, 0, 0))
        p.box(gb, 0, -0.145, 1.14, 0.40, 0.08, 0.34, plate, rot=(10, 0, 0))
        p.box(gb, 0, -0.195, 1.16, 0.12, 0.03, 0.12, core, rot=(0, 45, 0))
        p.box(gb, 0, -0.13, 1.55, 0.36, 0.38, 0.34, void, rot=(8, 0, 0))

    elif kind == "knight":
        for sx in (-1, 1):
            p.box(gb, sx * 0.13, 0, 0.40, 0.23, 0.25, 0.80, plate)
            p.box(gb, sx * 0.13, -0.055, 0.065, 0.27, 0.34, 0.13, void)
            p.box(gb, sx * 0.13, -0.15, 0.42, 0.21, 0.07, 0.15, obs)
            # layered pauldrons + spikes
            p.box(gb, sx * 0.40, 0, 1.46, 0.34, 0.34, 0.11, plate, rot=(0, sx * -12, 0))
            p.box(gb, sx * 0.48, 0, 1.38, 0.26, 0.32, 0.10, obs, rot=(0, sx * -28, 0))
            p.box(gb, sx * 0.575, 0, 1.50, 0.07, 0.09, 0.22, obs,
                  rot=(0, sx * 46, 0), top_scale=(0.15, 0.25))
            # arms + gauntlets
            p.box(gb, sx * 0.375, 0, 1.10, 0.24, 0.24, 0.72, body)
            p.box(gb, sx * 0.375, 0, 0.86, 0.29, 0.29, 0.24, plate)
            p.box(gb, sx * 0.375, 0, 0.72, 0.25, 0.25, 0.10, void)
            p.box(gb, sx * 0.375, -0.152, 0.86, 0.15, 0.03, 0.035, core)
            # horns + plume spikes
            p.box(gb, sx * 0.27, 0.0, 1.86, 0.08, 0.10, 0.27, obs,
                  rot=(0, sx * 32, 0), top_scale=(0.15, 0.3))
            p.box(gb, sx * 0.09, -0.272, 1.68, 0.075, 0.02, 0.045, core)
            p.box(gb, sx * 0.21, 0.19, 1.60, 0.09, 0.09, 0.30, aura,
                  rot=(12, sx * 16, 0), top_scale=(0.15, 0.3))
        # torso
        p.box(gb, 0, 0, 1.13, 0.52, 0.30, 0.76, body)
        p.box(gb, 0, -0.16, 1.24, 0.46, 0.07, 0.42, plate)
        p.box(gb, 0, -0.20, 1.26, 0.07, 0.03, 0.34, core)
        p.box(gb, 0, 0, 0.88, 0.56, 0.33, 0.07, "atlas:weapon_dark_steel")
        p.box(gb, 0, -0.205, 1.26, 0.10, 0.03, 0.10, core, rot=(0, 45, 0))
        # helm
        p.box(gb, 0, -0.02, 1.66, 0.46, 0.46, 0.46, plate)
        p.box(gb, 0, -0.255, 1.67, 0.30, 0.02, 0.06, void)
        p.box(gb, 0, 0.02, 1.94, 0.06, 0.10, 0.22, plate, rot=(-8, 0, 0), top_scale=(0.15, 0.3))
        # crimson plume
        p.box(gb, 0, 0.05, 2.0, 0.09, 0.30, 0.12, plume, rot=(-14, 0, 0))
        p.box(gb, 0, 0.20, 1.98, 0.09, 0.26, 0.12, plume, rot=(-46, 0, 0))
        p.box(gb, 0, 0.30, 1.84, 0.085, 0.24, 0.11, plume, rot=(-78, 0, 0))
        p.box(gb, 0, 0.32, 1.66, 0.08, 0.20, 0.10, deepc, rot=(-96, 0, 0))
        # crimson cape
        p.box(gb, 0, 0.205, 0.94, 0.64, 0.055, 1.16, plume, top_scale=(0.85, 1.0), bottom_scale=(1.05, 1.0))
        p.box(gb, 0, 0.222, 0.37, 0.68, 0.04, 0.06, deepc)
        p.box(gb, 0, 0.24, 1.2, 0.16, 0.02, 0.16, core, rot=(0, 45, 0))
        # upright greatsword held at the right hand
        p.box(gb, 0.41, -0.22, 1.215, 0.16, 0.05, 1.07, obs)
        p.box(gb, 0.41, -0.22, 1.84, 0.16, 0.05, 0.18, obs, top_scale=(0.06, 0.4))
        p.box(gb, 0.41 + 0.09, -0.22, 1.215, 0.018, 0.056, 1.07, core)
        p.box(gb, 0.41 - 0.09, -0.22, 1.215, 0.018, 0.056, 1.07, core)
        p.box(gb, 0.41, -0.25, 1.30, 0.035, 0.012, 0.80, core)
        p.box(gb, 0.41, -0.22, 0.665, 0.36, 0.08, 0.06, plate)
        p.box(gb, 0.41, -0.22, 0.755, 0.06, 0.06, 0.14, body)

    elif kind == "brute":
        for sx in (-1, 1):
            p.box(gb, sx * 0.18, 0, 0.40, 0.30, 0.32, 0.80, plate)
            p.box(gb, sx * 0.18, -0.06, 0.065, 0.34, 0.42, 0.13, void)
            p.box(gb, sx * 0.52, 0.02, 1.48, 0.36, 0.42, 0.28, plate)
            p.box(gb, sx * 0.66, 0.02, 1.72, 0.10, 0.12, 0.34, plate,
                  rot=(0, sx * 22, 0), top_scale=(0.15, 0.25))
            p.box(gb, sx * 0.30, -0.14, 1.34, 0.26, 0.20, 0.42, plate, rot=(6, 0, 0))
            p.box(gb, sx * 0.60, -0.02, 1.05, 0.28, 0.30, 0.72, body)
            p.box(gb, sx * 0.60, -0.12, 0.66, 0.32, 0.34, 0.30, plate)
            for k in (-1, 0, 1):
                p.box(gb, sx * 0.60 + k * 0.095, -0.40, 0.36, 0.06, 0.15, 0.52, plate,
                      rot=(-28, 0, 0), bottom_scale=(0.15, 0.3))
            p.box(gb, sx * 0.09, -0.325, 1.75, 0.08, 0.02, 0.045, cyan)
            p.box(gb, sx * 0.24, -0.26, 1.60, 0.06, 0.12, 0.16, "atlas:kasaka_fang", rot=(18, 0, 0),
                  bottom_scale=(0.2, 0.3))
        p.box(gb, 0, 0.02, 1.15, 0.74, 0.44, 0.82, body, rot=(8, 0, 0))
        p.box(gb, 0, -0.235, 1.22, 0.62, 0.09, 0.50, plate, rot=(8, 0, 0))
        p.box(gb, 0, -0.295, 1.28, 0.16, 0.03, 0.16, cyan, rot=(0, 45, 0))
        p.box(gb, 0, -0.14, 1.70, 0.38, 0.40, 0.36, void, rot=(6, 0, 0))
        p.box(gb, 0, -0.305, 1.58, 0.28, 0.16, 0.12, plate)
        p.box(gb, 0, 0.26, 1.86, 0.10, 0.10, 0.34, aura, rot=(-18, 0, 0), top_scale=(0.15, 0.3))
    else:
        raise ValueError(kind)


def add_frost_giant(gb: GeoBuilder, x, y, rot_z=0.0, scale=1.0, z0=0.0):
    p = Placer(x, y, z0, rot_z, scale)
    ice = "atlas:ice_block"
    ice_d = "atlas:ice_shadow"
    glow = "solid:glow_ice"
    eye = "solid:glow_cyan"
    stone = "atlas:stage_stone_light"
    for sx in (-1, 1):
        p.box(gb, sx * 0.17, 0, 0.50, 0.30, 0.32, 1.0, ice_d)
        p.box(gb, sx * 0.17, -0.06, 0.09, 0.34, 0.42, 0.18, ice)
        p.box(gb, sx * 0.56, 0.02, 1.50, 0.30, 0.32, 0.98, ice)
        p.box(gb, sx * 0.56, -0.06, 0.94, 0.34, 0.36, 0.30, ice_d)
        p.box(gb, sx * 0.44, 0.02, 1.98, 0.34, 0.36, 0.20, ice, rot=(0, sx * -22, 0))
        p.box(gb, sx * 0.60, 0.02, 2.22, 0.09, 0.11, 0.32, ice, rot=(0, sx * 18, 0), top_scale=(0.12, 0.25))
        p.box(gb, sx * 0.095, -0.235, 2.36, 0.08, 0.02, 0.05, eye)
    p.box(gb, 0, 0, 1.52, 0.72, 0.42, 1.02, ice_d)
    p.box(gb, 0, -0.22, 1.62, 0.58, 0.08, 0.58, ice)
    p.box(gb, 0, -0.27, 1.66, 0.18, 0.03, 0.18, glow, rot=(0, 45, 0))
    p.box(gb, 0, -0.02, 2.24, 0.44, 0.44, 0.42, ice)
    p.box(gb, 0, -0.26, 2.20, 0.30, 0.04, 0.10, ice_d)
    # icicle crown
    for k, (dx, hh) in enumerate(((-0.14, 0.26), (-0.04, 0.40), (0.07, 0.32), (0.16, 0.22))):
        p.box(gb, dx, 0.0, 2.48 + hh * 0.4, 0.08, 0.08, hh, ice, rot=(0, dx * 50, 0),
              top_scale=(0.1, 0.2))
    # ice club in right hand
    p.cyl(gb, 0.66, -0.22, 1.05, 0.10, 1.55, ice, radius_top=0.24, rot=(0, 8, 0), segments=7)
    p.cyl(gb, 0.66, -0.22, 0.70, 0.13, 0.16, stone, segments=8)
    for k in range(3):
        p.box(gb, 0.70 + k * 0.07, -0.22, 1.42 + k * 0.18, 0.07, 0.12, 0.30, ice_d, rot=(0, 42 + k * 14, 0),
              top_scale=(0.2, 0.4))
    # back ice shards
    for sx in (-1, 0, 1):
        p.box(gb, sx * 0.28, 0.30, 1.85, 0.12, 0.14, 0.58, ice, rot=(-16, sx * 18, 0), top_scale=(0.12, 0.25))


def add_horned_giant(gb: GeoBuilder, x, y, rot_z=0.0, scale=1.0, z0=0.0):
    p = Placer(x, y, z0, rot_z, scale)
    body = "solid:shadow_body"
    plate = "atlas:shadow_plate"
    void = "atlas:shadow_void"
    obs = "atlas:weapon_obsidian"
    purple = "atlas:kasaka_venom"
    aura = "atlas:shadow_aura"
    eye = "solid:glow_purple"
    for sx in (-1, 1):
        p.box(gb, sx * 0.18, 0, 0.48, 0.32, 0.34, 0.96, plate)
        p.box(gb, sx * 0.18, -0.06, 0.09, 0.36, 0.44, 0.18, void)
        p.box(gb, sx * 0.58, 0.02, 1.50, 0.32, 0.34, 0.98, body)
        p.box(gb, sx * 0.58, -0.08, 0.94, 0.36, 0.38, 0.32, plate)
        p.box(gb, sx * 0.48, 0.02, 2.02, 0.38, 0.40, 0.22, obs, rot=(0, sx * -24, 0))
        p.box(gb, sx * 0.68, 0.02, 2.26, 0.10, 0.13, 0.36, plate, rot=(0, sx * 24, 0),
              top_scale=(0.15, 0.25))
        # big curved horns
        p.box(gb, sx * 0.28, 0.0, 2.54, 0.14, 0.16, 0.42, obs, rot=(0, sx * 34, 0),
              top_scale=(0.35, 0.5))
        p.box(gb, sx * 0.44, 0.0, 2.86, 0.11, 0.13, 0.40, purple, rot=(0, sx * -14, 0),
              top_scale=(0.1, 0.2))
        p.box(gb, sx * 0.10, -0.255, 2.38, 0.09, 0.02, 0.055, eye)
        p.box(gb, sx * 0.22, 0.28, 2.05, 0.14, 0.12, 0.52, aura, rot=(-18, sx * 20, 0),
              top_scale=(0.12, 0.25))
    p.box(gb, 0, 0, 1.52, 0.76, 0.44, 1.02, body)
    p.box(gb, 0, -0.23, 1.62, 0.60, 0.08, 0.58, plate)
    p.box(gb, 0, -0.28, 1.68, 0.20, 0.03, 0.20, purple, rot=(0, 45, 0))
    p.box(gb, 0, -0.02, 2.28, 0.46, 0.46, 0.44, void)
    p.box(gb, 0, -0.27, 2.24, 0.32, 0.04, 0.11, obs)
    # great axe in right hand
    p.cyl(gb, 0.68, -0.22, 1.18, 0.065, 1.9, "atlas:weapon_gunmetal", rot=(0, 6, 0), segments=8)
    p.box(gb, 0.84, -0.22, 2.02, 0.46, 0.09, 0.42, obs, rot=(0, 8, 0), top_scale=(0.55, 0.8))
    p.box(gb, 1.075, -0.22, 2.06, 0.075, 0.105, 0.50, purple, rot=(0, 8, 0), top_scale=(0.45, 0.8))
    p.box(gb, 0.62, -0.22, 2.02, 0.12, 0.11, 0.36, plate, rot=(0, 8, 0))


# ---------------------------------------------------------------------------
# System UI panels (geometry in GeoBuilder + text objects)
# ---------------------------------------------------------------------------
def add_system_panel(gb: GeoBuilder, collection, matlib, x, y, z, *, title="DAILY QUEST",
                     subtitle="", lines=(), w=1.6, h=2.0, rot_z=0.0,
                     text_size=0.135, title_size=0.185, accent="solid:glow_cyan",
                     text_mat="solid:text_cyan", bg="solid:panel_bg",
                     row_marks=None, name_prefix=None):
    """Floating holographic System window with auto-fitted text.

    ``row_marks`` (optional) holds one entry per line: "check", "empty" or
    None, drawing checkbox squares at the left of each row.  Text sizes are
    clamped so nothing overflows the panel for any title / line length.
    """
    matlib.add_solid("panel_bg", "#04101f", 0.35)
    matlib.add_solid("panel_inner", "#081d33", 0.25)
    matlib.add_solid("panel_header", "#0c3a58", 1.0)
    matlib.add_solid("panel_line", "#1f5a80", 0.65)
    prefix = name_prefix or gb.name
    rz = math.radians(rot_z)
    c, s = math.cos(rz), math.sin(rz)

    def wp(dx, dy, dz):
        return (x + dx * c - dy * s, y + dx * s + dy * c, z + dz)

    def panel_box(dx, dy, dz, sx, sy, sz, mat, **kw):
        gb.add_box(wp(dx, dy, dz), (sx, sy, sz), mat, rot=(0, 0, rot_z), **kw)

    # body + inset screen
    panel_box(0, 0, 0, w, 0.07, h, bg)
    panel_box(0, -0.042, 0, w - 0.13, 0.02, h - 0.13, "solid:panel_inner")
    # glowing cyan frame + protruding corner brackets
    for dz in (-h * 0.5, h * 0.5):
        panel_box(0, -0.058, dz, w + 0.03, 0.034, 0.042, accent)
    for dx in (-w * 0.5, w * 0.5):
        panel_box(dx, -0.058, 0, 0.042, 0.034, h + 0.03, accent)
    for sz in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            cx, cz = sx * (w * 0.5 + 0.02), sz * (h * 0.5 + 0.02)
            panel_box(cx, -0.070, cz, 0.16, 0.034, 0.045, accent)
            panel_box(cx, -0.070, cz, 0.045, 0.034, 0.16, accent)
    # side notches
    for sz in (-1.0, 1.0):
        panel_box(0.0, -0.062, sz * (h * 0.5 + 0.012), w * 0.42, 0.03, 0.024, "solid:panel_line")

    pad = 0.10
    small = h < 1.05
    header_h = (h - 2 * pad) if small else 0.46
    hdr_cz = h * 0.5 - pad - header_h * 0.5
    panel_box(0, -0.056, hdr_cz, w - 0.20, 0.022, header_h, "solid:panel_header")
    panel_box(0, -0.066, hdr_cz - header_h * 0.5, w - 0.20, 0.03, 0.032, accent)
    if not small:
        panel_box(0, -0.066, hdr_cz + header_h * 0.5, w - 0.20, 0.03, 0.022, "solid:panel_line")

    def txt(body, dx, dz, size, mat, **kw):
        pos = wp(dx, -0.090, dz)
        return add_text(collection, matlib, f"{prefix}_txt_{len(collection.objects)}", body, pos,
                        size=size, mat_key=mat, extrude=0.004, rot_z=rot_z, **kw)

    fitted_title = min(title_size, header_h * 0.60,
                       (w - 0.36) / (0.64 * max(1, len(title))))
    txt(title, 0.0, hdr_cz, fitted_title, "solid:text_cyan")
    if small:
        return

    sub_h = 0.30 if subtitle else 0.0
    if subtitle:
        sub_cz = h * 0.5 - pad - header_h - sub_h * 0.5
        sub_size = min(text_size * 0.86, sub_h * 0.46,
                       (w - 0.38) / (0.62 * max(1, len(subtitle))))
        txt(subtitle, 0.0, sub_cz, sub_size, "solid:text_white")
        panel_box(0, -0.060, sub_cz - sub_h * 0.5, w - 0.40, 0.02, 0.016, "solid:panel_line")

    n = len(lines)
    if n == 0:
        return
    z_hi = h * 0.5 - pad - header_h - sub_h - 0.07
    z_lo = -h * 0.5 + 0.15
    row_h = (z_hi - z_lo) / n
    max_len = max(len(line) for line in lines)
    has_marks = row_marks is not None and any(m is not None for m in row_marks)
    text_w = (w - 0.78) if has_marks else (w - 0.42)
    row_size = min(text_size, row_h * 0.46, text_w / (0.62 * max(1, max_len)))
    for i, line in enumerate(lines):
        cz = z_hi - (i + 0.5) * row_h
        mark = row_marks[i] if row_marks is not None and i < len(row_marks) else None
        m = text_mat if i % 2 == 0 else "solid:text_white"
        if has_marks:
            mx = -w * 0.5 + 0.30
            cs = min(0.19, row_h * 0.44)
            if mark is not None:
                panel_box(mx, -0.078, cz, cs, 0.026, cs, accent)
                panel_box(mx, -0.096, cz, cs - 0.06, 0.014, cs - 0.06, "solid:panel_bg")
                if mark == "check":
                    piv1 = wp(mx - cs * 0.16, -0.108, cz - cs * 0.05)
                    gb.add_box(piv1, (cs * 0.52, 0.012, cs * 0.16), accent,
                               rot=(0, 42, rot_z), pivot=piv1)
                    piv2 = wp(mx + cs * 0.16, -0.108, cz + cs * 0.12)
                    gb.add_box(piv2, (cs * 0.92, 0.012, cs * 0.16), accent,
                               rot=(0, -48, rot_z), pivot=piv2)
            txt(line, -w * 0.5 + 0.52, cz, row_size, m, align_x="LEFT")
        else:
            txt(line, 0.0, cz, row_size, m)
        if i > 0:
            panel_box(0, -0.060, z_hi - i * row_h, w - 0.40, 0.02, 0.016, "solid:panel_line")
