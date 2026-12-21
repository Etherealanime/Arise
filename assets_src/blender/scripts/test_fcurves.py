import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.blend")
print("num actions:", len(bpy.data.actions))
for ac in bpy.data.actions:
    print("action:", ac.name)
    print("  has fcurves:", hasattr(ac, "fcurves"))
    if hasattr(ac, "fcurves"):
        print("  num fcurves:", len(ac.fcurves))
    # list attributes containing 'curve'
    attrs = [a for a in dir(ac) if 'curve' in a.lower()]
    print("  curve attrs:", attrs)
