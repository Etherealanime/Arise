"""
Re-export loop for the Sung Jinwoo & Shadow Army weapons.

Use this AFTER you save manual edits in Blender to regenerate the mod-ready
exports without overwriting your .blend edits.

Run standalone:
    blender --background --python assets_src/blender/scripts/reexport_weapons.py

What it does:
    1. Opens the current assets_src/blender/weapons/arise_weapons.blend
    2. Re-exports assets_src/blender/weapons/arise_weapons.glb
    3. Re-renders assets_src/blender/previews/weapons_preview.png

It does NOT touch src/main/ — run that integration only after preview approval.
"""

import bpy
import os

BLEND_FILE = r"D:/Arise/assets_src/blender/weapons/arise_weapons.blend"
GLB_OUT    = r"D:/Arise/assets_src/blender/weapons/arise_weapons.glb"
PREVIEW_OUT = r"D:/Arise/assets_src/blender/previews/weapons_preview.png"


def main():
    # Open the working .blend (in case Blender GUI was used to edit it)
    if bpy.data.filepath != BLEND_FILE:
        bpy.ops.wm.open_mainfile(filepath=BLEND_FILE)

    master = bpy.data.objects.get("arise_weapons")
    if not master:
        print("ERROR: arise_weapons object not found")
        return

    # Re-export GLB (all meshes baked)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            ob.select_set(True)
    bpy.context.view_layer.objects.active = master

    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format='GLB',
        export_animations=False,
        export_apply=True,
    )
    print(f"Re-exported GLB: {GLB_OUT}")

    # Re-render preview
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x = 1920
    scn.render.resolution_y = 1080
    scn.render.film_transparent = True
    scn.render.image_settings.file_format = 'PNG'

    cam = bpy.data.objects.get("weapon_cam")
    if not cam:
        bpy.ops.object.camera_add(location=(2, -10, 3.2))
        cam = bpy.context.active_object
        cam.name = "weapon_cam"
    bpy.context.scene.camera = cam

    scn.frame_set(1)
    scn.render.filepath = PREVIEW_OUT
    bpy.ops.render.render(write_still=True)
    print(f"Re-rendered preview: {PREVIEW_OUT}")

    print(f"\nRe-export complete.")
    print(f"  BLEND (source): {BLEND_FILE}")
    print(f"  GLB (export):   {GLB_OUT}")
    print(f"  Preview:        {PREVIEW_OUT}")
    print("DONE")


main()
