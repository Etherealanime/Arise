"""
Re-export loop for the Sung Jinwoo combat rig.

Use this AFTER you save manual edits in Blender to regenerate the mod-ready
exports without overwriting your .blend edits.

Run standalone:
    blender --background --python assets_src/blender/scripts/reexport_rig.py

What it does:
    1. Opens the current assets_src/blender/scenes/jinwoo_combat_rig.blend
    2. Re-exports assets_src/blender/exports/jinwoo_combat_rig.glb (all NLA actions)
    3. Re-renders previews into assets_src/blender/previews/

It does NOT touch src/main/ — run that integration only after preview approval.
"""

import bpy
import os

BLEND_FILE = r"D:/Arise/assets_src/blender/scenes/jinwoo_combat_rig.blend"
GLB_OUT    = r"D:/Arise/assets_src/blender/exports/jinwoo_combat_rig.glb"
PREVIEW_DIR = r"D:/Arise/assets_src/blender/previews"


def main():
    # Open the working .blend (in case Blender GUI was used to edit it)
    if bpy.data.filepath != BLEND_FILE:
        bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)

    arm = bpy.data.objects.get("jinwoo_rig")
    if not arm:
        print("ERROR: jinwoo_rig armature not found")
        return

    # Ensure every action is on an NLA track so glTF exports all animations
    ad = arm.animation_data
    if ad is None:
        arm.animation_data_create()
        ad = arm.animation_data
    existing = {t.name for t in (ad.nla_tracks or [])}
    for action in bpy.data.actions:
        if action.name not in existing:
            track = ad.nla_tracks.new()
            track.name = action.name
            track.strips.new(action.name, start=1, action=action)

    # Re-export GLB (all actions baked)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in bpy.data.objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = arm

    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format='GLB',
        export_animations=True,
        export_nla_strips=True,
        export_force_sampling=True,
        export_frame_step=1,
    )
    print(f"Re-exported GLB: {GLB_OUT}")

    # Re-render previews (reuse render_previews logic inline)
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x = 960
    scn.render.resolution_y = 540
    scn.render.film_transparent = True
    scn.render.image_settings.file_format = 'PNG'
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    cam = bpy.data.objects.get("PreviewCam")
    if not cam:
        bpy.ops.object.camera_add(location=(0, -5, 1.6))
        cam = bpy.context.active_object
        cam.name = "PreviewCam"
    bpy.context.scene.camera = cam

    views = {
        "front":   ((0, -5, 1.6),   (70, 0, 0)),
        "3quarter":((-4, -4, 1.6),  (70, 0, 45)),
        "side":    ((-5, 0, 1.6),   (70, 0, 90)),
    }
    action_frames = {
        "jinwoo_idle":           30,
        "jinwoo_dagger_slash_1": 9,
        "jinwoo_dagger_slash_2": 9,
        "jinwoo_heavy_stab":     12,
        "jinwoo_boss_finisher":  16,
        "jinwoo_guard_dodge":    8,
        "jinwoo_arise_command":  20,
    }

    import math
    from mathutils import Euler, Vector

    for view_name, (loc, rot) in views.items():
        cam.location = Vector(loc)
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot), 'XYZ')
        scn.frame_set(30)
        scn.render.filepath = os.path.join(PREVIEW_DIR, f"preview_{view_name}_idle.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered preview_{view_name}_idle.png")

    for action_name, frame in action_frames.items():
        if action_name not in bpy.data.actions:
            continue
        arm.animation_data.action = bpy.data.actions[action_name]
        loc, rot = views["side"]
        cam.location = Vector(loc)
        cam.rotation_euler = Euler(tuple(math.radians(v) for v in rot), 'XYZ')
        scn.frame_set(frame)
        scn.render.filepath = os.path.join(PREVIEW_DIR, f"preview_action_{action_name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered preview_action_{action_name}.png")

    print(f"\nRe-export complete.")
    print(f"  BLEND (source): {BLEND_FILE}")
    print(f"  GLB (export):   {GLB_OUT}")
    print(f"  Previews:       {PREVIEW_DIR}")
    print("DONE")


main()
