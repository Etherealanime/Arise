"""
Render preview PNGs for boss fights and daily training animations.

Run with:
    blender --background --python assets_src/blender/scripts/render_training_previews.py

Outputs:
    assets_src/blender/previews/boss_fights_preview.png
    assets_src/blender/previews/daily_training_preview.png
    assets_src/blender/previews/preview_action_*.png  (one per action, side view)
"""

import bpy
import math
import os
from mathutils import Vector, Euler

PREVIEW_DIR = r"D:/Arise/assets_src/blender/previews"
BLENDS = [
    (r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.blend",
     "boss_fights"),
    (r"D:/Arise/assets_src/blender/daily_training/arise_daily_training.blend",
     "daily_training"),
]
os.makedirs(PREVIEW_DIR, exist_ok=True)

# Representative frame per action for a side-view action preview
ACTION_FRAMES = {
    "boss_combo_1": 9, "boss_combo_2": 12, "lunge_stab": 10,
    "dodge_roll": 8, "stagger_recovery": 10, "arise_command_stance": 14,
    "igris_overhead_cleave": 16, "igris_sweeping_slash": 10,
    "igris_dash_thrust": 9, "igris_kneel_defeat": 12,
    "kasaka_coil_telegraph": 8, "kasaka_lunge_bite": 8,
    "kasaka_tail_whip": 10, "kasaka_collapse": 12,
    "daily_run_cycle": 15, "daily_pushup_cycle": 12,
    "daily_situp_cycle": 12,
}

VIEWS = {
    "side":  (Vector((-5, 0, 1.6)), (70, 0, 90)),
    "front": (Vector((0, -5, 1.6)), (70, 0, 0)),
}


def setup(scene):
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.12, 0.12, 0.14, 1.0)
        bg.inputs[1].default_value = 1.0


def ensure_cam():
    cam = bpy.data.objects.get("PreviewCam")
    if not cam:
        bpy.ops.object.camera_add(location=(0, -5, 1.6))
        cam = bpy.context.active_object
        cam.name = "PreviewCam"
    return cam


def render(scene, cam, filepath, frame):
    scene.frame_set(frame)
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"  rendered {filepath} (frame {frame})")


for blend_path, tag in BLENDS:
    if bpy.data.filepath != blend_path:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm = bpy.data.objects.get("jinwoo_rig")
    if not arm:
        print(f"[{tag}] no rig, skipping")
        continue

    scn = bpy.context.scene
    setup(scn)
    cam = ensure_cam()
    scn.camera = cam

    # Select rig for rendering
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

    # Side-view action previews
    for action_name, frame in ACTION_FRAMES.items():
        if action_name not in bpy.data.actions:
            continue
        arm.animation_data.action = bpy.data.actions[action_name]
        loc, rot = VIEWS["side"]
        cam.location = loc
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot), 'XYZ')
        out = os.path.join(PREVIEW_DIR, f"preview_action_{action_name}.png")
        render(scn, cam, out, frame)

    # Category preview: front + side of the mid/loop frame
    for view_name, (loc, rot) in VIEWS.items():
        cam.location = loc
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot), 'XYZ')
        mid = 15
        first = list(bpy.data.actions)[0].name if bpy.data.actions else None
        arm.animation_data.action = bpy.data.actions[first] if first else None
        scn.frame_set(mid)
        out = os.path.join(PREVIEW_DIR, f"{tag}_preview_{view_name}.png")
        render(scn, cam, out, mid)

    # Write the named category preview (side view, mid frame)
    loc, rot = VIEWS["side"]
    cam.location = loc
    cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot), 'XYZ')
    scn.frame_set(15)
    out = os.path.join(PREVIEW_DIR, f"{tag}_preview.png")
    render(scn, cam, out, 15)

print("\nPreviews in:", PREVIEW_DIR)
