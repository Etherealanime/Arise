"""
Headless Blender script: render multi-angle preview PNGs of the Sung Jinwoo
combat rig for review before finalizing mod integration.

Run with:
    blender --background --python assets_src/blender/scripts/render_previews.py

Outputs (PNG):
    assets_src/blender/previews/preview_front_idle.png
    assets_src/blender/previews/preview_3quarter_idle.png
    assets_src/blender/previews/preview_side_idle.png
    assets_src/blender/previews/preview_action_<action>.png   (one per action)
"""

import bpy
import math
import os
from mathutils import Vector, Euler

BLEND_FILE = r"D:/Arise/assets_src/blender/scenes/jinwoo_combat_rig.blend"
PREVIEW_DIR = r"D:/Arise/assets_src/blender/previews"

# Camera angle presets (location, rotation degrees)
VIEWS = {
    "front":   (Vector((0, -5, 1.6)),   (70, 0, 0)),
    "3quarter":(Vector((-4, -4, 1.6)),  (70, 0, 45)),
    "side":    (Vector((-5, 0, 1.6)),   (70, 0, 90)),
}

# One representative frame per action to capture mid-motion
ACTION_FRAMES = {
    "jinwoo_idle":           30,
    "jinwoo_dagger_slash_1": 9,
    "jinwoo_dagger_slash_2": 9,
    "jinwoo_heavy_stab":     12,
    "jinwoo_boss_finisher":  16,
    "jinwoo_guard_dodge":    8,
    "jinwoo_arise_command":  20,
}

RES_X, RES_Y = 960, 540


def setup_scene_for_render():
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderEngine.__subclasses__() else 'BLENDER_EEVEE'
    scn.render.resolution_x = RES_X
    scn.render.resolution_y = RES_Y
    scn.render.resolution_percentage = 100
    scn.render.film_transparent = True
    scn.render.image_settings.file_format = 'PNG'
    scn.render.image_settings.color_depth = '8'
    # Lighting
    if not bpy.data.lights:
        bpy.ops.object.light_add(type='SUN', location=(5, 5, 8))
    sun = bpy.data.objects.get("Sun") or bpy.data.objects.get("Light")
    if sun and sun.data:
        sun.data.energy = 3.0
    # World background neutral gray
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.18, 0.18, 0.18, 1.0)
        bg.inputs[1].default_value = 1.0


def ensure_camera():
    cam = bpy.data.objects.get("PreviewCam")
    if not cam:
        bpy.ops.object.camera_add(location=(0, -5, 1.6))
        cam = bpy.context.active_object
        cam.name = "PreviewCam"
    return cam


def render_frame(cam, filepath, frame, action_name=None):
    scn = bpy.context.scene
    scn.frame_set(frame)
    # If an action is active, evaluate pose at that frame
    scn.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {filepath}")


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    # Load the generated rig so we render the actual exported .blend content
    if bpy.data.filepath != BLEND_FILE:
        bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)

    arm = bpy.data.objects.get("jinwoo_rig")
    if not arm:
        print("ERROR: jinwoo_rig armature not found in .blend")
        return

    setup_scene_for_render()
    cam = ensure_camera()
    bpy.context.scene.camera = cam

    # Select armature + children
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

    # Idle views
    for view_name, (loc, rot_deg) in VIEWS.items():
        cam.location = loc
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot_deg), 'XYZ')
        out = os.path.join(PREVIEW_DIR, f"preview_{view_name}_idle.png")
        render_frame(cam, out, 30, "jinwoo_idle")

    # Action key frames (one per action, at its peak frame)
    for action_name, frame in ACTION_FRAMES.items():
        if action_name not in bpy.data.actions:
            continue
        arm.animation_data.action = bpy.data.actions[action_name]
        # Side view reads best for combat silhouettes
        loc, rot_deg = VIEWS["side"]
        cam.location = loc
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot_deg), 'XYZ')
        out = os.path.join(PREVIEW_DIR, f"preview_action_{action_name}.png")
        render_frame(cam, out, frame, action_name)

    print(f"\nPreviews written to: {PREVIEW_DIR}")
    print("DONE")


main()
