"""
Headless Blender script: generate Sung Jinwoo's & Shadow Army weapons as
editable, open-source assets for the Arise Solo Leveling mod (Fabric 1.21.11).

Run with:
    blender --background --python assets_src/blender/scripts/generate_weapons.py

Outputs:
    assets_src/blender/weapons/arise_weapons.blend   (editable source)
    assets_src/blender/weapons/arise_weapons.glb     (all weapons baked)
"""

import bpy
import math
import os
from mathutils import Vector, Euler

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
WEAPON_DIR = r"D:/Arise/assets_src/blender/weapons"
BLEND_OUT = WEAPON_DIR + "/arise_weapons.blend"
GLB_OUT   = WEAPON_DIR + "/arise_weapons.glb"

os.makedirs(WEAPON_DIR, exist_ok=True)

# Palette (from assets_src/blender/jinwoo_palette.json)
C = {
    "ivory":         (0.96, 0.96, 0.91),   # kasaka blade
    "violet_indigo": (0.29, 0.00, 0.51),   # kasaka fuller / shadow accents
    "obsidian":      (0.10, 0.10, 0.18),   # kasaka guard / dark steel
    "crimson":       (0.54, 0.11, 0.11),   # kasaka grip / knight killer accents
    "dark_steel":    (0.17, 0.17, 0.20),   # knight killer blade
    "burgundy":      (0.42, 0.08, 0.12),   # knight killer accents
    "black_steel":   (0.04, 0.04, 0.05),   # demon king blades
    "electric_cyan": (0.00, 1.00, 1.00),   # demon king edge glow
    "white":         (1.00, 1.00, 1.00),   # demon king edge / igris highlights
    "crimson_orange":(0.75, 0.15, 0.05),   # kamish core
    "deep_crimson":  (0.55, 0.05, 0.05),   # kamish blade
    "gunmetal":      (0.22, 0.24, 0.27),   # igris blade
    "silver":        (0.82, 0.85, 0.90),   # igris edge highlights
    "shadow_aura":   (0.10, 0.04, 0.18),   # shadow aura
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for a in bpy.data.actions:
        bpy.data.actions.remove(a)
    for m in bpy.data.meshes:
        bpy.data.meshes.remove(m)
    for mat in bpy.data.materials:
        bpy.data.materials.remove(mat)


def mat(name, base, metallic=0.6, rough=0.4, emission=None, emit_strength=2.0):
    m = bpy.data.materials.new(name)
    m.use_fake_user = True  # keep alive in headless mode
    m.use_nodes = True
    nt = m.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    out = nodes.get("Material Output")
    for key, val in (("Base Color", (*base, 1.0)), ("Metallic", metallic), ("Roughness", rough)):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val
    if emission is not None:
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emit_strength
        else:
            emit = nodes.new("ShaderNodeEmission")
            emit.inputs["Color"].default_value = (*emission, 1.0)
            emit.inputs["Strength"].default_value = emit_strength
            mix = nodes.new("ShaderNodeMixShader")
            mix.inputs["Fac"].default_value = 0.5
            links.new(bsdf.outputs[0], mix.inputs[1])
            links.new(emit.outputs[0], mix.inputs[2])
            links.new(mix.outputs[0], out.inputs[0])
            return name
    if not any(l.from_node == bsdf for l in out.inputs[0].links):
        links.new(bsdf.outputs[0], out.inputs[0])
    return name


def M(name):
    return bpy.data.materials.get(name)


def add_cube(name, size, location, rotation=(0, 0, 0), material_name=None):
    sx, sy, sz = size
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (sx, sy, sz)
    ob.rotation_euler = Euler(rotation)
    if material_name:
        m = M(material_name)
        if m:
            ob.data.materials.append(m)
    return ob


def add_cylinder(name, radius, depth, location, rotation=(0, 0, 0), material_name=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=location)
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = Euler(rotation)
    if material_name:
        m = M(material_name)
        if m:
            ob.data.materials.append(m)
    return ob


# ===========================================================================
# Materials
# ===========================================================================
M_ivory = mat("mat_ivory", C["ivory"], metallic=0.1, rough=0.7)
M_violet = mat("mat_violet_indigo", C["violet_indigo"], metallic=0.3, rough=0.5,
               emission=C["violet_indigo"], emit_strength=1.5)
M_obsidian = mat("mat_obsidian", C["obsidian"], metallic=0.9, rough=0.2)
M_crimson = mat("mat_crimson", C["crimson"], metallic=0.2, rough=0.6)
M_dark_steel = mat("mat_dark_steel", C["dark_steel"], metallic=0.95, rough=0.3)
M_burgundy = mat("mat_burgundy", C["burgundy"], metallic=0.4, rough=0.5,
                 emission=C["burgundy"], emit_strength=1.0)
M_black_steel = mat("mat_black_steel", C["black_steel"], metallic=1.0, rough=0.15)
M_electric_cyan = mat("mat_electric_cyan", C["electric_cyan"], metallic=0.2, rough=0.1,
                      emission=C["electric_cyan"], emit_strength=3.0)
M_white = mat("mat_white", C["white"], metallic=0.8, rough=0.2,
              emission=C["white"], emit_strength=1.5)
M_deep_crimson = mat("mat_deep_crimson", C["deep_crimson"], metallic=0.5, rough=0.4)
M_crimson_orange = mat("mat_crimson_orange", C["crimson_orange"], metallic=0.3, rough=0.4,
                       emission=C["crimson_orange"], emit_strength=2.0)
M_gunmetal = mat("mat_gunmetal", C["gunmetal"], metallic=1.0, rough=0.2)
M_silver = mat("mat_silver", C["silver"], metallic=0.9, rough=0.1,
               emission=C["white"], emit_strength=1.0)
M_shadow = mat("mat_shadow_aura", C["shadow_aura"], metallic=0.1, rough=0.8,
               emission=C["shadow_aura"], emit_strength=1.2)

# ===========================================================================
# Weapon builders
# ===========================================================================

def build_kasaka_fang():
    """Curved ivory serpent-fang dagger, violet-indigo fuller, obsidian guard, crimson grip."""
    parts = []
    parts.append(add_cube("kasaka_blade", (0.07, 0.55, 1.7), (0.0, 0.0, 0.9),
                          rotation=(0, 0, math.radians(10)), material_name=M_ivory))
    parts.append(add_cube("kasaka_fuller", (0.03, 0.10, 1.3), (0.0, 0.28, 0.6),
                          material_name=M_violet))
    parts.append(add_cube("kasaka_guard", (0.62, 0.07, 0.12), (0.0, 0.0, -0.25),
                          material_name=M_obsidian))
    parts.append(add_cylinder("kasaka_grip", 0.09, 0.5, (0.0, 0.0, -0.6),
                              rotation=(math.radians(90), 0, 0), material_name=M_crimson))
    parts.append(add_cube("kasaka_pommel", (0.14, 0.14, 0.14), (0.0, 0.0, -0.92),
                          material_name=M_obsidian))
    parts.append(add_cube("kasaka_guard_cross", (0.05, 0.05, 0.30), (0.0, 0.0, -0.25),
                          material_name=M_crimson))
    return parts


def build_knight_killer():
    """Heavy anti-armor dagger: serrated dark-steel blade, crimson/burgundy accents."""
    parts = []
    parts.append(add_cube("kk_blade", (0.11, 0.62, 1.45), (1.9, 0.0, 0.75),
                          rotation=(0, 0, math.radians(5)), material_name=M_dark_steel))
    for i in range(7):
        t = (i + 0.5) / 7
        x = 1.9 + 0.55 * (2 * t - 1)
        parts.append(add_cube(f"kk_serration_{i}", (0.04, 0.07, 0.04), (x, 0.34, 0.65),
                              material_name=M_dark_steel))
    parts.append(add_cube("kk_guard", (0.72, 0.08, 0.14), (1.9, 0.0, -0.22),
                          material_name=M_burgundy))
    parts.append(add_cylinder("kk_grip", 0.10, 0.55, (1.9, 0.0, -0.62),
                              rotation=(math.radians(90), 0, 0), material_name=M_crimson))
    parts.append(add_cube("kk_pommel", (0.16, 0.16, 0.16), (1.9, 0.0, -0.98),
                          material_name=M_burgundy))
    for i in range(5):
        t = (i + 0.5) / 5
        x = 1.9 + 0.55 * (2 * t - 1)
        parts.append(add_cube(f"kk_edge_chip_{i}", (0.04, 0.07, 0.04), (x, 0.34, 0.6),
                              material_name=M_white))
    return parts


def build_demon_king_daggers():
    """Twin pair: razor black-steel blades, electric cyan/white lightning edge glow."""
    parts = []
    for side in (-1, 1):
        cx = side * 2.15
        parts.append(add_cube(f"dk_blade_{side}", (0.06, 0.5, 1.55), (cx, 0.0, 0.85),
                              rotation=(0, 0, math.radians(8 * side)), material_name=M_black_steel))
        parts.append(add_cube(f"dk_edge_{side}", (0.02, 0.14, 1.2), (cx + side * 0.04, 0.30, 0.6),
                              material_name=M_electric_cyan))
        parts.append(add_cube(f"dk_tip_{side}", (0.05, 0.06, 0.12), (cx + side * 0.05, 0.32, 1.48),
                              material_name=M_white))
        parts.append(add_cube(f"dk_guard_{side}", (0.5, 0.06, 0.10), (cx, 0.0, -0.18),
                              material_name=M_black_steel))
        parts.append(add_cylinder(f"dk_grip_{side}", 0.07, 0.45, (cx, 0.0, -0.52),
                                  rotation=(math.radians(90), 0, 0), material_name=M_black_steel))
        parts.append(add_cube(f"dk_pommel_{side}", (0.13, 0.13, 0.13), (cx, 0.0, -0.84),
                              material_name=M_electric_cyan))
    return parts


def build_kamish_wrath():
    """Twin pair: massive dragon-tooth daggers, crimson-orange core, rune-etched hilts."""
    parts = []
    for side in (-1, 1):
        cx = side * 2.55
        parts.append(add_cube(f"kw_blade_{side}", (0.16, 0.78, 2.05), (cx, 0.0, 1.3),
                              rotation=(0, 0, math.radians(6 * side)), material_name=M_deep_crimson))
        parts.append(add_cube(f"kw_core_{side}", (0.06, 0.22, 1.6), (cx, 0.26, 0.75),
                              material_name=M_crimson_orange))
        parts.append(add_cube(f"kw_guard_{side}", (0.95, 0.10, 0.18), (cx, 0.0, -0.3),
                              material_name=M_gunmetal))
        for i in range(3):
            t = (i + 0.5) / 3
            x = cx + 0.35 * (2 * t - 1)
            parts.append(add_cube(f"kw_rune_{side}_{i}", (0.07, 0.07, 0.04), (x, 0.06, -0.3),
                                  material_name=M_crimson_orange))
        parts.append(add_cylinder(f"kw_grip_{side}", 0.14, 0.75, (cx, 0.0, -0.82),
                                  rotation=(math.radians(90), 0, 0), material_name=M_deep_crimson))
        parts.append(add_cube(f"kw_pommel_{side}", (0.22, 0.22, 0.22), (cx, 0.0, -1.32),
                              material_name=M_gunmetal))
    return parts


def build_igris_longsword():
    """Tall crimson-and-gunmetal greatsword, silver edge highlights."""
    parts = []
    parts.append(add_cube("igris_blade", (0.18, 0.95, 3.2), (4.1, 0.0, 1.9),
                          rotation=(0, 0, math.radians(2)), material_name=M_deep_crimson))
    parts.append(add_cube("igris_fuller_l", (0.05, 0.25, 2.6), (4.02, 0.42, 0.95),
                          material_name=M_gunmetal))
    parts.append(add_cube("igris_fuller_r", (0.05, 0.25, 2.6), (4.02, -0.42, 0.95),
                          material_name=M_gunmetal))
    parts.append(add_cube("igris_edge_l", (0.03, 0.12, 2.7), (4.11, 0.48, 1.0),
                          material_name=M_silver))
    parts.append(add_cube("igris_edge_r", (0.03, 0.12, 2.7), (4.11, -0.48, 1.0),
                          material_name=M_silver))
    parts.append(add_cube("igris_guard", (1.05, 0.12, 0.22), (4.1, 0.0, -0.4),
                          material_name=M_gunmetal))
    parts.append(add_cylinder("igris_grip", 0.15, 0.95, (4.1, 0.0, -1.05),
                              rotation=(math.radians(90), 0, 0), material_name=M_deep_crimson))
    parts.append(add_cube("igris_pommel", (0.26, 0.26, 0.26), (4.1, 0.0, -1.62),
                          material_name=M_gunmetal))
    parts.append(add_cube("igris_pommel_cap", (0.20, 0.20, 0.08), (4.1, 0.0, -1.78),
                          material_name=M_silver))
    return parts


# ---------------------------------------------------------------------------
# Build all weapons
# ---------------------------------------------------------------------------

clear_scene()

all_parts = []
all_parts += build_kasaka_fang()
all_parts += build_knight_killer()
all_parts += build_demon_king_daggers()
all_parts += build_kamish_wrath()
all_parts += build_igris_longsword()

# Join all meshes into one master object (keeps per-material slots)
for p in bpy.data.objects:
    if p.type == 'MESH':
        p.select_set(True)
bpy.context.view_layer.objects.active = [o for o in bpy.data.objects if o.type == 'MESH'][0]
bpy.ops.object.join()
master = bpy.context.active_object
master.name = "arise_weapons"
print(f"Built master '{master.name}' with {len(master.data.polygons)} polygons")

# ---------------------------------------------------------------------------
# Camera + lighting for preview
# ---------------------------------------------------------------------------
bpy.ops.object.camera_add(location=(2, -10, 3.2))
cam = bpy.context.active_object
cam.name = "weapon_cam"
cam.rotation_euler = Euler((math.radians(70), 0, math.radians(0)))
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type='SUN', location=(5, 5, 8))
bpy.context.active_object.data.energy = 4.0

bpy.context.scene.render.engine = 'BLENDER_EEVEE'
bpy.context.scene.render.resolution_x = 1920
bpy.context.scene.render.resolution_y = 1080
bpy.context.scene.render.film_transparent = True
bpy.context.scene.world.use_nodes = True
bg = bpy.context.scene.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.12, 0.12, 0.14, 1.0)
    bg.inputs[1].default_value = 1.0

# ---------------------------------------------------------------------------
# Export .blend (source) and .glb
# ---------------------------------------------------------------------------
if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, check_existing=False)
print(f"Saved BLEND: {BLEND_OUT}")

bpy.ops.export_scene.gltf(
    filepath=GLB_OUT,
    export_format='GLB',
    export_animations=False,
    export_apply=True,
)
print(f"Saved GLB: {GLB_OUT}")

# ---------------------------------------------------------------------------
# Render preview
# ---------------------------------------------------------------------------
scn = bpy.context.scene
scn.frame_set(1)
preview_dir = r"D:/Arise/assets_src/blender/previews"
os.makedirs(preview_dir, exist_ok=True)
out = os.path.join(preview_dir, "weapons_preview.png")
scn.render.filepath = out
bpy.ops.render.render(write_still=True)
print(f"Saved preview: {out}")

print("\n=== Weapon meshes ===")
for ob in bpy.data.objects:
    if ob.type == 'MESH':
        print(f"  - {ob.name}  mats: {[m.name for m in ob.data.materials]}")

print("DONE")
