import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.blend")
arm = bpy.data.objects.get("jinwoo_rig")
arm.animation_data_create()
for ac in bpy.data.actions:
    print("=== action:", ac.name)
    print("  has fcurves attr:", hasattr(ac, "fcurves"))
    arm.animation_data.action = ac
    act = arm.animation_data.action
    print("  after assign, has fcurves:", hasattr(act, "fcurves"))
    if hasattr(act, "fcurves"):
        print("  num fcurves:", len(act.fcurves))
        for fcu in act.fcurves:
            print("    fcu:", fcu.data_path, "axis", fcu.array_index, "keys", len(fcu.keyframe_points))
