"""Shared Blender helpers for the fresh Arise asset pipeline.

Importable from Blender's bundled Python only (uses bpy/bmesh/mathutils).
Everything here is deterministic and driven by arise_palette.py +
arise_atlas_layout.py + arise_anim_spec.py.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from arise_palette import (  # noqa: E402
    BAKED_TEX_DIR, ENTITY_TEX_DIR, palette, hex_to_linear_rgba, hex_to_rgb,
)
from arise_atlas_layout import (  # noqa: E402
    MATERIAL_TILES, WEAPONS, tile_uv_rect, WEAPON_QUAD_UV,
)
from skin_layout import SKIN_RECTS  # noqa: E402
import arise_anim_spec as spec  # noqa: E402

PX = 0.0625  # one Minecraft pixel in blocks

# ---------------------------------------------------------------------------
# UV helpers
# ---------------------------------------------------------------------------


def rect_to_uv(rect, size: int = 64) -> tuple[float, float, float, float]:
    """(x, y, w, h) top-left pixel rect -> (u0, v0, u1, v1) Blender UV."""
    x, y, w, h = rect
    return (x / size, 1.0 - (y + h) / size, (x + w) / size, 1.0 - y / size)


def skin_uv(part: str, face: str) -> tuple[float, float, float, float]:
    return rect_to_uv(SKIN_RECTS[part][face], 64)


def quadrant_uv(quad: int, inset_px: float = 2.0) -> tuple[float, float, float, float]:
    u0, v0, u1, v1 = WEAPON_QUAD_UV[quad]
    du = (u1 - u0) * (inset_px / 32.0)
    dv = (v1 - v0) * (inset_px / 32.0)
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


def _tile_rect(mat: str) -> tuple[float, float, float, float]:
    return tile_uv_rect(mat, 1.0)


# ---------------------------------------------------------------------------
# Material library
# ---------------------------------------------------------------------------
class MatLib:
    def __init__(self):
        self.pal = palette()
        self.images: dict[str, bpy.types.Image] = {}
        self.mats: dict[str, bpy.types.Material] = {}
        self.solid_defs: dict[str, tuple[str, float, float]] = {}
        self._register_default_solids()

    # -- images ------------------------------------------------------------
    def _image(self, path: Path, key: str) -> bpy.types.Image:
        if key in self.images:
            return self.images[key]
        img = bpy.data.images.load(str(path), check_existing=True)
        img.name = key
        try:
            img.colorspace_settings.name = "sRGB"
        except Exception:
            pass
        try:
            img.pack()
        except Exception as exc:  # pragma: no cover
            print("WARN image pack failed", key, exc)
        self.images[key] = img
        return img

    def _atlas_image(self) -> bpy.types.Image:
        return self._image(BAKED_TEX_DIR / "tex_arise_atlas.png", "tex_arise_atlas")

    def _skin_image(self, stem: str) -> bpy.types.Image:
        return self._image(ENTITY_TEX_DIR / f"{stem}.png", f"skin_{stem}")

    def _weapon_image(self, weapon: str) -> bpy.types.Image:
        return self._image(BAKED_TEX_DIR / WEAPONS[weapon]["file"], f"weapon_{weapon}")

    # -- generic helpers ---------------------------------------------------
    @staticmethod
    def _bsdf(mat: bpy.types.Material):
        nt = mat.node_tree
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                return n
        n = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = None
        for o in nt.nodes:
            if o.type == "OUTPUT_MATERIAL":
                out = o
                break
        if out is None:
            out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(n.outputs[0], out.inputs["Surface"])
        return n

    @staticmethod
    def _set_input(bsdf, name: str, value) -> bool:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return True
        return False

    def _new_mat(self, name: str) -> bpy.types.Material:
        mat = bpy.data.materials.new(name)
        try:
            mat.use_nodes = True
        except Exception:
            pass
        return mat

    def _tex_node(self, mat, image, alpha: bool = False):
        nt = mat.node_tree
        bsdf = self._bsdf(mat)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.interpolation = "Closest"
        tex.extension = "CLIP"
        tex.location = (-420, 160)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha and "Alpha" in bsdf.inputs:
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "CLIP")):
                try:
                    setattr(mat, attr, val)
                except Exception:
                    pass
        return bsdf, tex

    # -- material kinds ----------------------------------------------------
    def atlas(self, name: str) -> bpy.types.Material:
        key = "atlas:" + name
        if key in self.mats:
            return self.mats[key]
        spec_m = self.pal["materials"].get(name)
        if spec_m is None:
            raise KeyError(f"unknown palette material {name!r}")
        mat = self._new_mat("arise_atlas_" + name)
        bsdf, tex = self._tex_node(mat, self._atlas_image(), alpha=False)
        bsdf.inputs["Roughness"].default_value = float(spec_m.get("roughness", 0.65))
        bsdf.inputs["Metallic"].default_value = float(spec_m.get("metallic", 0.0) or 0.0)
        emissive = bool(spec_m.get("emissive"))
        if emissive:
            if "Emission Color" in bsdf.inputs:
                mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            self._set_input(bsdf, "Emission Strength", 2.4)
        else:
            self._set_input(bsdf, "Emission Strength", 0.0)
        mat.diffuse_color = hex_to_linear_rgba(spec_m.get("base_color", "#ffffff"))
        self.mats[key] = mat
        return mat

    def skin(self, stem: str) -> bpy.types.Material:
        key = "skin:" + stem
        if key in self.mats:
            return self.mats[key]
        mat = self._new_mat("arise_skin_" + stem)
        bsdf, _tex = self._tex_node(mat, self._skin_image(stem), alpha=True)
        bsdf.inputs["Roughness"].default_value = 0.82
        self._set_input(bsdf, "Metallic", 0.0)
        self._set_input(bsdf, "Emission Strength", 0.0)
        mat.diffuse_color = hex_to_linear_rgba("#f5e6d6")
        self.mats[key] = mat
        return mat

    def weapon(self, weapon: str, slot: int) -> bpy.types.Material:
        key = f"weapon:{weapon}:{slot}"
        if key in self.mats:
            return self.mats[key]
        wspec = WEAPONS[weapon]
        mat = self._new_mat(f"arise_{weapon}_{wspec['slots'][slot]}")
        bsdf, tex = self._tex_node(mat, self._weapon_image(weapon), alpha=False)
        emissive = slot in (1, 3)
        if slot == 0:
            rough, metal, strength = 0.28, 0.75, 0.0
        elif slot == 1:
            rough, metal, strength = 0.2, 0.35, 2.6
        elif slot == 2:
            rough, metal, strength = 0.45, 0.55, 0.0
        else:
            rough, metal, strength = 0.2, 0.2, 3.0
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emissive:
            if "Emission Color" in bsdf.inputs:
                mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        self._set_input(bsdf, "Emission Strength", strength)
        color_key = wspec["quadrants"][slot][1]
        mat.diffuse_color = hex_to_linear_rgba(self.pal["colors"].get(color_key, "#ffffff"))
        self.mats[key] = mat
        return mat

    def add_solid(self, name: str, hex_color: str, emission: float = 0.0, alpha: float = 1.0):
        self.solid_defs[name] = (hex_color, emission, alpha)

    def _register_default_solids(self):
        c = self.pal["colors"]
        self.add_solid("eye_cyan", c["eye_cyan"], 3.0)
        self.add_solid("eye_cyan_hi", c["eye_cyan_hi"], 4.0)
        self.add_solid("glow_cyan", c["accent_cyan"], 3.2)
        self.add_solid("glow_cyan_hi", "#b9fbff", 4.2)
        self.add_solid("glow_violet", c["accent_violet_blue"], 3.0)
        self.add_solid("glow_violet_hi", c["shadow_core_bright"], 3.8)
        self.add_solid("glow_red", c["portal_red"], 3.4)
        self.add_solid("glow_orange", c["stage_ember"], 3.2)
        self.add_solid("glow_ember", c["stage_ember_hi"], 3.6)
        self.add_solid("glow_venom", c["venom_glow"], 3.0)
        self.add_solid("glow_purple", c["kasaka_venom_light"], 3.2)
        self.add_solid("glow_ice", c["frost_blue"], 2.2)
        self.add_solid("glow_frost", c["frost_white"], 2.4)
        self.add_solid("text_cyan", c["text_cyan"], 2.2)
        self.add_solid("text_white", c["text_white"], 1.5)
        self.add_solid("text_red", c["portal_red"], 2.0)
        self.add_solid("text_dim", "#3f6f95", 0.8)
        self.add_solid("portal_void", c["portal_dark"], 0.0)
        self.add_solid("igris_plume_bright", c["igris_plume_bright"], 0.0)
        self.add_solid("shadow_body", c["shadow_body"], 0.0)
        self.add_solid("shadow_void", c["shadow_void"], 0.0)
        self.add_solid("ember", c["stage_ember"], 1.4)
        self.add_solid("ice_glow", c["ice_block"], 0.4)
        self.add_solid("blood", c["blood_red"], 0.0)
        self.add_solid("black", "#05060c", 0.0)
        self.add_solid("sky_red", c["sky_red_crimson"], 1.2)

    def solid(self, name: str) -> bpy.types.Material:
        key = "solid:" + name
        if key in self.mats:
            return self.mats[key]
        if name in self.solid_defs:
            hex_color, emission, alpha = self.solid_defs[name]
        elif name in self.pal["colors"]:
            hex_color, emission, alpha = self.pal["colors"][name], 0.0, 1.0
        else:
            raise KeyError(f"unknown solid material {name!r}")
        mat = self._new_mat("arise_solid_" + name)
        bsdf = self._bsdf(mat)
        lin = hex_to_linear_rgba(hex_color, alpha)
        bsdf.inputs["Base Color"].default_value = lin
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["Roughness"].default_value = 0.7
        self._set_input(bsdf, "Metallic", 0.0)
        if emission > 0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = hex_to_linear_rgba(hex_color)
            self._set_input(bsdf, "Emission Strength", emission)
        else:
            self._set_input(bsdf, "Emission Strength", 0.0)
        mat.diffuse_color = lin
        self.mats[key] = mat
        return mat

    def resolve(self, key: str) -> bpy.types.Material:
        if key.startswith("atlas:"):
            return self.atlas(key.split(":", 1)[1])
        if key.startswith("skin:"):
            return self.skin(key.split(":", 1)[1])
        if key.startswith("weapon:"):
            _, w, slot = key.split(":")
            return self.weapon(w, int(slot))
        if key.startswith("solid:"):
            return self.solid(key.split(":", 1)[1])
        raise KeyError(f"bad material key {key!r}")


# ---------------------------------------------------------------------------
# Geometry builder
# ---------------------------------------------------------------------------
class GeoBuilder:
    """Accumulates boxes / cylinders / tori / spheres into one mesh object."""

    def __init__(self, name: str, bone: str | None = None):
        self.name = name
        self.bone = bone
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.face_uvs: list[tuple[tuple[float, float], ...]] = []
        self.face_mats: list[str] = []

    # -- low level ---------------------------------------------------------
    def _add_verts(self, pts) -> int:
        base = len(self.verts)
        self.verts.extend((float(p[0]), float(p[1]), float(p[2])) for p in pts)
        return base

    def _face(self, idxs, uvs, mat: str):
        self.faces.append(tuple(int(i) for i in idxs))
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_mats.append(mat)

    def _uv_rect_for(self, mat: str, uv_rect=None, skin_part=None, face=None):
        if skin_part is not None:
            return skin_uv(skin_part, face)
        if uv_rect is not None:
            return uv_rect
        if mat.startswith("atlas:"):
            return _tile_rect(mat.split(":", 1)[1])
        if mat.startswith("weapon:"):
            _, _w, slot = mat.split(":")
            return quadrant_uv(int(slot))
        return (0.0, 0.0, 1.0, 1.0)

    # -- primitives ----------------------------------------------------------
    def add_box(self, center, size, mat: str, *, rot=None, uv_rect=None,
                skin_part: str | None = None, top_scale=(1.0, 1.0),
                bottom_scale=(1.0, 1.0), pivot=None, faces: str = "all"):
        """Axis-aligned box (optionally rotated around ``pivot`` or its center).

        ``faces`` can restrict which faces are emitted, e.g. "front" or
        "front,back,right,left" for open decals/panels.
        """
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        tsx, tsy = top_scale
        bsx, bsy = bottom_scale
        local = [
            (-hx * bsx, -hy * bsy, -hz), (hx * bsx, -hy * bsy, -hz),
            (hx * bsx, hy * bsy, -hz), (-hx * bsx, hy * bsy, -hz),
            (-hx * tsx, -hy * tsy, hz), (hx * tsx, -hy * tsy, hz),
            (hx * tsx, hy * tsy, hz), (-hx * tsx, hy * tsy, hz),
        ]
        if rot is not None:
            rm = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
            piv = Vector(pivot) if pivot is not None else Vector(center)
            pts = [tuple(Vector(center) + rm @ (Vector(p) - Vector((0, 0, 0))) if pivot is None
                         else piv + rm @ (Vector(p) + Vector(center) - piv)) for p in local]
        else:
            pts = [(cx + p[0], cy + p[1], cz + p[2]) for p in local]
        base = self._add_verts(pts)
        face_defs = {
            "front": ((0, 1, 5, 4), "front"),
            "back": ((2, 3, 7, 6), "back"),
            "right": ((1, 2, 6, 5), "right"),
            "left": ((3, 0, 4, 7), "left"),
            "top": ((4, 5, 6, 7), "top"),
            "bottom": ((3, 2, 1, 0), "bottom"),
        }
        wanted = list(face_defs) if faces == "all" else [f.strip() for f in faces.split(",")]
        for fname in wanted:
            idxs, skin_face = face_defs[fname]
            u0, v0, u1, v1 = self._uv_rect_for(mat, uv_rect, skin_part, skin_face)
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            self._face([base + i for i in idxs], uvs, mat)

    def add_skin_box(self, center, size, stem: str, part: str, *,
                     overlay_part: str | None = None, overlay_grow=(0.04, 0.04, 0.04),
                     rot=None, pivot=None, faces: str = "all"):
        """Standard Minecraft box mapped to the 64x64 skin region for ``part``."""
        mat = f"skin:{stem}"
        self.add_box(center, size, mat, rot=rot, pivot=pivot, skin_part=part, faces=faces)
        if overlay_part:
            g = overlay_grow
            self.add_box(center, (size[0] + g[0], size[1] + g[1], size[2] + g[2]), mat,
                         rot=rot, pivot=pivot, skin_part=overlay_part, faces=faces)

    @staticmethod
    def _apply_rot(pts, center, rot):
        if rot is None:
            return [(center[0] + p[0], center[1] + p[1], center[2] + p[2]) for p in pts]
        rm = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        return [tuple(Vector(center) + rm @ Vector(p)) for p in pts]

    def add_cylinder(self, center, radius, depth, mat: str, *, segments=12,
                     radius_top=None, rot=None, uv_rect=None, caps=True, skin_part=None):
        rt = radius if radius_top is None else radius_top
        hz = depth * 0.5
        pts = []
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            pts.append((radius * math.cos(a), radius * math.sin(a), -hz))
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            pts.append((rt * math.cos(a), rt * math.sin(a), hz))
        pts = self._apply_rot(pts, center, rot)
        base = self._add_verts(pts)
        u0, v0, u1, v1 = self._uv_rect_for(mat, uv_rect)
        for i in range(segments):
            j = (i + 1) % segments
            b_i, b_j, t_j, t_i = base + i, base + j, base + segments + j, base + segments + i
            ua = u0 + (u1 - u0) * (i / segments)
            ub = u0 + (u1 - u0) * ((i + 1) / segments)
            self._face((b_i, b_j, t_j, t_i),
                       [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], mat)
        if caps:
            cu = (u0 + u1) * 0.5
            cv = (v0 + v1) * 0.5
            ru = (u1 - u0) * 0.5
            rv = (v1 - v0) * 0.5
            # top cap
            top_c = self._apply_rot([(0.0, 0.0, hz)], center, rot)[0]
            tc = self._add_verts([top_c])
            for i in range(segments):
                j = (i + 1) % segments
                ai = 2.0 * math.pi * i / segments
                aj = 2.0 * math.pi * j / segments
                if skin_part:
                    pu0, pv0, pu1, pv1 = skin_uv(skin_part, "top")
                else:
                    pu0, pv0, pu1, pv1 = u0, v0, u1, v1
                uvs = [
                    (pu0 + ((math.cos(ai) + 1) * 0.5) * (pu1 - pu0), pv0 + ((math.sin(ai) + 1) * 0.5) * (pv1 - pv0)),
                    (pu0 + ((math.cos(aj) + 1) * 0.5) * (pu1 - pu0), pv0 + ((math.sin(aj) + 1) * 0.5) * (pv1 - pv0)),
                    ((pu0 + pu1) * 0.5, (pv0 + pv1) * 0.5),
                ]
                self._face((base + segments + i, base + segments + j, tc), uvs, mat)
            # bottom cap
            bot_c = self._apply_rot([(0.0, 0.0, -hz)], center, rot)[0]
            bc = self._add_verts([bot_c])
            for i in range(segments):
                j = (i + 1) % segments
                ai = 2.0 * math.pi * i / segments
                aj = 2.0 * math.pi * j / segments
                if skin_part:
                    pu0, pv0, pu1, pv1 = skin_uv(skin_part, "bottom")
                else:
                    pu0, pv0, pu1, pv1 = u0, v0, u1, v1
                uvs = [
                    (pu0 + ((math.cos(aj) + 1) * 0.5) * (pu1 - pu0), pv0 + ((math.sin(aj) + 1) * 0.5) * (pv1 - pv0)),
                    (pu0 + ((math.cos(ai) + 1) * 0.5) * (pu1 - pu0), pv0 + ((math.sin(ai) + 1) * 0.5) * (pv1 - pv0)),
                    ((pu0 + pu1) * 0.5, (pv0 + pv1) * 0.5),
                ]
                self._face((base + j, base + i, bc), uvs, mat)

    def add_torus(self, center, major_r: float, minor_r: float, mat: str, *,
                  major_seg=16, minor_seg=8, axis="Z", rot=None, uv_rect=None):
        pts = []
        for i in range(major_seg):
            u = 2.0 * math.pi * i / major_seg
            for j in range(minor_seg):
                v = 2.0 * math.pi * j / minor_seg
                rr = major_r + minor_r * math.cos(v)
                if axis == "Z":
                    pts.append((rr * math.cos(u), rr * math.sin(u), minor_r * math.sin(v)))
                elif axis == "Y":
                    pts.append((rr * math.cos(u), minor_r * math.sin(v), rr * math.sin(u)))
                else:  # X
                    pts.append((minor_r * math.sin(v), rr * math.cos(u), rr * math.sin(u)))
        pts = self._apply_rot(pts, center, rot)
        base = self._add_verts(pts)
        u0, v0, u1, v1 = self._uv_rect_for(mat, uv_rect)
        for i in range(major_seg):
            ni = (i + 1) % major_seg
            for j in range(minor_seg):
                nj = (j + 1) % minor_seg
                a = base + i * minor_seg + j
                b = base + ni * minor_seg + j
                c = base + ni * minor_seg + nj
                d = base + i * minor_seg + nj
                ua = u0 + (u1 - u0) * (i / major_seg)
                ub = u0 + (u1 - u0) * ((i + 1) / major_seg)
                va = v0 + (v1 - v0) * (j / minor_seg)
                vb = v0 + (v1 - v0) * ((j + 1) / minor_seg)
                self._face((a, b, c, d), [(ua, va), (ub, va), (ub, vb), (ua, vb)], mat)

    def add_sphere(self, center, radius, mat: str, *, segments=10, rings=6,
                   scale=(1.0, 1.0, 1.0), rot=None, uv_rect=None):
        pts = []
        for j in range(rings + 1):
            phi = math.pi * j / rings
            for i in range(segments):
                th = 2.0 * math.pi * i / segments
                pts.append((radius * scale[0] * math.sin(phi) * math.cos(th),
                            radius * scale[1] * math.sin(phi) * math.sin(th),
                            radius * scale[2] * math.cos(phi)))
        pts = self._apply_rot(pts, center, rot)
        base = self._add_verts(pts)
        u0, v0, u1, v1 = self._uv_rect_for(mat, uv_rect)
        for j in range(rings):
            for i in range(segments):
                ni = (i + 1) % segments
                a = base + j * segments + i
                b = base + j * segments + ni
                c = base + (j + 1) * segments + ni
                d = base + (j + 1) * segments + i
                ua = u0 + (u1 - u0) * (i / segments)
                ub = u0 + (u1 - u0) * ((i + 1) / segments)
                va = v0 + (v1 - v0) * (j / rings)
                vb = v0 + (v1 - v0) * ((j + 1) / rings)
                if j == 0:
                    # outward winding (top pole): a is the pole vertex
                    self._face((a, d, c), [(ua, va), (ua, vb), (ub, vb)], mat)
                elif j == rings - 1:
                    # outward winding (bottom pole): d is the pole vertex
                    self._face((a, d, b), [(ua, va), (ua, vb), (ub, vb)], mat)
                else:
                    self._face((a, d, c, b), [(ua, va), (ua, vb), (ub, vb), (ub, va)], mat)

    def add_disc(self, center, radius, mat: str, *, axis="Y", segments=20,
                 rot=None, uv_rect=None, radius_y=None):
        ry = radius if radius_y is None else radius_y
        pts = []
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            if axis == "Y":
                pts.append((radius * math.cos(a), 0.0, ry * math.sin(a)))
            elif axis == "Z":
                pts.append((radius * math.cos(a), ry * math.sin(a), 0.0))
            else:
                pts.append((0.0, radius * math.cos(a), ry * math.sin(a)))
        pts.append((0.0, 0.0, 0.0))
        pts = self._apply_rot(pts, center, rot)
        base = self._add_verts(pts)
        u0, v0, u1, v1 = self._uv_rect_for(mat, uv_rect)
        uc, vc = (u0 + u1) * 0.5, (v0 + v1) * 0.5
        for i in range(segments):
            j = (i + 1) % segments
            ai = 2.0 * math.pi * i / segments
            aj = 2.0 * math.pi * j / segments
            if axis in ("Y", "Z"):
                ca, sa = math.cos(ai), math.sin(ai)
                cb, sb = math.cos(aj), math.sin(aj)
            else:
                ca, sa, cb, sb = math.cos(ai), math.sin(ai), math.cos(aj), math.sin(aj)
            uv_i = (uc + ca * (u1 - u0) * 0.5, vc + sa * (v1 - v0) * 0.5)
            uv_j = (uc + cb * (u1 - u0) * 0.5, vc + sb * (v1 - v0) * 0.5)
            self._face((base + i, base + j, base + segments), [uv_i, uv_j, (uc, vc)], mat)

    # -- finalize ------------------------------------------------------------
    def finalize(self, collection, matlib: MatLib, armature=None,
                 location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                 scale=(1.0, 1.0, 1.0), recalc_normals=True, mat_order=None):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        keys: list[str] = []
        for k in self.face_mats:
            if k not in keys:
                keys.append(k)
        if mat_order:
            keys = [k for k in mat_order if k in keys] + [k for k in keys if k not in mat_order]
        for k in keys:
            mesh.materials.append(matlib.resolve(k))
        mat_index = {k: i for i, k in enumerate(keys)}
        uvl = mesh.uv_layers.new(name="UVMap")
        for pi, poly in enumerate(mesh.polygons):
            poly.material_index = mat_index[self.face_mats[pi]]
            poly.use_smooth = False
            uvs = self.face_uvs[pi]
            for li, loop_idx in enumerate(poly.loop_indices):
                uvl.data[loop_idx].uv = uvs[li]
        mesh.validate(verbose=False)
        mesh.update()
        if recalc_normals:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        if armature is not None:
            if self.bone is None:
                raise ValueError(f"{self.name}: armature given but no bone set")
            vg = obj.vertex_groups.new(name=self.bone)
            vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
            mod = obj.modifiers.new("Armature", "ARMATURE")
            mod.object = armature
            obj.parent = armature
            obj.matrix_parent_inverse = Matrix.Identity(4)
        else:
            obj.location = location
            obj.rotation_euler = Euler([math.radians(a) for a in rotation], "XYZ")
            obj.scale = scale
        return obj


def finalize_groups(groups: dict[str, GeoBuilder], collection, matlib: MatLib, armature=None):
    """Finalize {object_name: GeoBuilder}; skinned groups take bone from builder."""
    objs = []
    for _name, gb in groups.items():
        objs.append(gb.finalize(collection, matlib, armature=armature))
    return objs


# ---------------------------------------------------------------------------
# Armature + actions
# ---------------------------------------------------------------------------
VERTICAL_BONES = {"root", "body", "head", "dagger_pivot", "igris_sword", "kasaka_jaw", "kasaka_tail"}


def world_loc_to_bone_local(bone: str, w) -> tuple[float, float, float]:
    wx, wy, wz = w
    if bone in VERTICAL_BONES:
        return (wx, wz, -wy)
    return (wx, -wz, wy)


def build_armature(rig_key: str, name: str, collection, location=(0.0, 0.0, 0.0),
                   rotation=(0.0, 0.0, 0.0)):
    ad = bpy.data.armatures.new(name + "_armature")
    arm = bpy.data.objects.new(name, ad)
    collection.objects.link(arm)
    arm.location = location
    arm.rotation_euler = Euler([math.radians(a) for a in rotation], "XYZ")
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = {}
    for bn, head, tail, parent in spec.RIGS[rig_key]["bones"]:
        eb = ad.edit_bones.new(bn)
        eb.head = head
        eb.tail = tail
        eb.roll = 0.0
        eb.use_connect = False
        if parent is not None:
            eb.parent = ebs[parent]
        ebs[bn] = eb
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.animation_data_create()
    return arm


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def attach_action(arm, action):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = action
    if action is not None:
        try:
            if len(action.slots):
                ad.action_slot = action.slots[0]
        except Exception:
            pass


def build_actions(arm, rig_key: str, action_names: list[str], *, push_nla: bool = True):
    """Create actions from the shared spec.  Keys frames 0..n at 30 fps."""
    ad = arm.animation_data or arm.animation_data_create()
    bone_names = [b[0] for b in spec.RIGS[rig_key]["bones"]]
    created = []
    for name in action_names:
        if name not in spec.ACTIONS:
            raise KeyError(name)
        n = spec.action_frame_count(name)
        reset_pose(arm)
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        ad.action = act
        try:
            slot = act.slots.new(id_type="OBJECT", name=arm.name)
            ad.action_slot = slot
        except Exception as exc:  # pragma: no cover
            print("WARN slot create", exc)
        samples = []
        for i in range(n + 1):
            t = i / n
            rot, loc = spec.sample_action(name, t)
            samples.append((i, rot, loc))
        moved = set()
        for _i, _rot, loc in samples:
            for b, off in loc.items():
                if any(abs(c) > 1e-9 for c in off):
                    moved.add(b)
        moved &= set(bone_names)
        for i, rot, loc in samples:
            for bn in bone_names:
                pb = arm.pose.bones[bn]
                r = rot.get(bn, (0.0, 0.0, 0.0))
                pb.rotation_euler = Euler((math.radians(r[0]), math.radians(r[1]), math.radians(r[2])), "XYZ")
                pb.keyframe_insert(data_path="rotation_euler", frame=i)
                if bn in moved:
                    off = loc.get(bn, (0.0, 0.0, 0.0))
                    pb.location = world_loc_to_bone_local(bn, off)
                    pb.keyframe_insert(data_path="location", frame=i)
        reset_pose(arm)
        created.append(act)
    if push_nla:
        for act in created:
            tr = ad.nla_tracks.new()
            tr.name = act.name
            st = tr.strips.new(act.name, 0, act)
            st.name = act.name
            try:
                if len(act.slots):
                    st.action_slot = act.slots[0]
            except Exception as exc:  # pragma: no cover
                print("WARN strip slot", act.name, exc)
            tr.mute = True
        ad.action = None
    else:
        ad.action = None
    return created


# ---------------------------------------------------------------------------
# Text / camera / lights / world
# ---------------------------------------------------------------------------
def add_text(collection, matlib: MatLib, name: str, text: str, loc, *,
             size=0.32, mat_key="solid:text_cyan", extrude=0.015, rot_z=0.0,
             align_x="CENTER", align_y="CENTER"):
    cu = bpy.data.curves.new(name + "_curve", "FONT")
    cu.body = text
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align_x
    cu.align_y = align_y
    cu.resolution_u = 3
    cu.space_character = 1.05
    obj = bpy.data.objects.new(name, cu)
    collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = Euler((math.radians(90), 0.0, math.radians(rot_z)), "XYZ")
    cu.materials.append(matlib.resolve(mat_key))
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    return obj


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_camera(collection, name="Camera", loc=(0.0, -6.0, 2.4), target=(0.0, 0.0, 1.1),
               lens=48.0, ortho_scale=None):
    cd = bpy.data.cameras.new(name + "_data")
    cam = bpy.data.objects.new(name, cd)
    collection.objects.link(cam)
    cam.location = loc
    look_at(cam, target)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    return cam


def _light_common(light_obj, energy, hex_color, radius=None):
    ld = light_obj.data
    ld.energy = energy
    ld.color = hex_to_linear_rgba(hex_color)[:3]
    if radius is not None and hasattr(ld, "shadow_soft_size"):
        ld.shadow_soft_size = radius


def add_area_light(collection, name, loc, target, energy, hex_color="#ffffff", size=3.0):
    ld = bpy.data.lights.new(name + "_data", "AREA")
    ld.shape = "SQUARE"
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    collection.objects.link(lo)
    lo.location = loc
    look_at(lo, target)
    _light_common(lo, energy, hex_color)
    return lo


def add_point_light(collection, name, loc, energy, hex_color="#ffffff", radius=0.4):
    ld = bpy.data.lights.new(name + "_data", "POINT")
    lo = bpy.data.objects.new(name, ld)
    collection.objects.link(lo)
    lo.location = loc
    _light_common(lo, energy, hex_color, radius)
    return lo


def add_spot_light(collection, name, loc, target, energy, hex_color="#ffffff",
                   spot_size=55.0, blend=0.35, radius=0.3):
    ld = bpy.data.lights.new(name + "_data", "SPOT")
    ld.spot_size = math.radians(spot_size)
    ld.spot_blend = blend
    lo = bpy.data.objects.new(name, ld)
    collection.objects.link(lo)
    lo.location = loc
    look_at(lo, target)
    _light_common(lo, energy, hex_color, radius)
    return lo


def add_sun(collection, name, rotation, energy, hex_color="#ffffff"):
    ld = bpy.data.lights.new(name + "_data", "SUN")
    ld.angle = math.radians(6.0)
    lo = bpy.data.objects.new(name, ld)
    collection.objects.link(lo)
    lo.rotation_euler = Euler([math.radians(a) for a in rotation], "XYZ")
    _light_common(lo, energy, hex_color)
    return lo


def setup_world(scene, color_hex="#05060f", strength=0.55):
    world = bpy.data.worlds.get("AriseWorld")
    if world is None:
        world = bpy.data.worlds.new("AriseWorld")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    bg = None
    if nt is not None:
        for n in nt.nodes:
            if n.type == "BACKGROUND":
                bg = n
                break
        if bg is None:
            bg = nt.nodes.new("ShaderNodeBackground")
            out = None
            for n in nt.nodes:
                if n.type == "OUTPUT_WORLD":
                    out = n
                    break
            if out is None:
                out = nt.nodes.new("ShaderNodeOutputWorld")
            nt.links.new(bg.outputs[0], out.inputs["Surface"])
        bg.inputs[0].default_value = hex_to_linear_rgba(color_hex)
        bg.inputs[1].default_value = strength
    return world


def configure_scene(scene, res=(960, 720), samples=24):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception as exc:
        print("WARN view transform", exc)
    scene.frame_start = 0


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Scene"
    return scene


def ensure_collection(name: str):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    return coll


def save_and_export(blend_path: Path, glb_path: Path | None, *, animated: bool = True,
                    export_mode: str = "ACTIONS", clear_active_actions: bool = True,
                    export_objects: list[bpy.types.Object] | None = None):
    """Save the .blend (with its hero pose active), then export the GLB.

    ``export_objects`` restricts the GLB to the given objects (typically the
    rigs + skinned meshes, leaving stage props out of the interchange file).
    """
    blend_path = Path(blend_path)
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
    print(f"SAVED {blend_path}")
    if glb_path is None:
        return
    if clear_active_actions:
        # The .blend on disk keeps its hero pose/action; the GLB exports every
        # action through the NLA tracks / action list without duplicating the
        # active one.
        for ob in bpy.data.objects:
            if ob.type == "ARMATURE" and ob.animation_data is not None:
                ob.animation_data.action = None
    glb_path = Path(glb_path)
    glb_path.parent.mkdir(parents=True, exist_ok=True)
    if export_objects is not None:
        for ob in bpy.context.view_layer.objects:
            ob.select_set(False)
        for ob in export_objects:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = export_objects[0]
    kw = dict(
        filepath=str(glb_path),
        export_format="GLB",
        export_animations=animated,
        export_skins=True,
        export_yup=True,
        export_apply=False,
        export_cameras=False,
        export_lights=False,
    )
    if export_objects is not None:
        kw["use_selection"] = True
    if animated:
        kw.update(export_animation_mode=export_mode, export_nla_strips=False)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError as exc:
        print("WARN gltf kw fallback:", exc)
        kw2 = dict(filepath=str(glb_path), export_format="GLB", export_animations=animated,
                   export_skins=True)
        if export_objects is not None:
            kw2["use_selection"] = True
        if animated:
            kw2.update(export_animation_mode=export_mode, export_nla_strips=False)
        bpy.ops.export_scene.gltf(**kw2)
    print(f"EXPORTED {glb_path} ({glb_path.stat().st_size} bytes)")


def verify_glb(path: Path, expected_anims: list[str] | None = None, verbose: bool = True) -> dict:
    """Parse the JSON chunk of a GLB and report animation / skin / image stats."""
    import json
    import struct

    data = Path(path).read_bytes()
    magic, version, total = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and version == 2, "not a GLB v2 file"
    off = 12
    clen, ctype = struct.unpack("<II", data[off:off + 8])
    assert ctype == 0x4E4F534A, "first chunk is not JSON"
    doc = json.loads(data[off + 8:off + 8 + clen].decode("utf-8"))
    nodes = doc.get("nodes", [])
    anim_names = [a.get("name", "") for a in doc.get("animations", [])]
    info = {
        "nodes": len(nodes),
        "meshes": len(doc.get("meshes", [])),
        "skins": [(s.get("name", ""), len(s.get("joints", []))) for s in doc.get("skins", [])],
        "materials": len(doc.get("materials", [])),
        "images": len(doc.get("images", [])),
        "animations": anim_names,
        "anim_channels": [len(a.get("channels", [])) for a in doc.get("animations", [])],
    }
    if verbose:
        print("GLB", Path(path).name, info)
    if expected_anims is not None:
        missing = [a for a in expected_anims if a not in anim_names]
        extra = [a for a in anim_names if a not in expected_anims]
        if missing or extra or len(anim_names) != len(set(anim_names)):
            print("WARN GLB animation mismatch", "missing=", missing, "extra=", extra,
                  "dups=", len(anim_names) - len(set(anim_names)))
            info["anim_mismatch"] = {"missing": missing, "extra": extra}
    return info
