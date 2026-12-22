import bpy
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
m = bpy.data.materials.new("test_mat")
m.use_nodes = True
print("material in data:", m.name in bpy.data.materials)
bpy.ops.mesh.primitive_cube_add(location=(0,0,0))
ob = bpy.context.active_object
print("mesh:", ob.data.name, "materials:", ob.data.materials)
try:
    ob.data.materials.append(m)
    print("append OK")
except Exception as e:
    print("append FAIL:", type(e).__name__, e)
    ob.active_material = m
    print("active_material OK")
