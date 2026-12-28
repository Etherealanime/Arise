import bpy
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
m = bpy.data.materials.new("test_mat")
m.use_fake_user = True
m.use_nodes = True
name = m.name
m2 = None
# Drop all references except via name
del m
import gc; gc.collect()
m3 = bpy.data.materials.get(name)
print("material survives by name after GC:", m3 is not None, "->", m3.name if m3 else None)
bpy.ops.mesh.primitive_cube_add(location=(0,0,0))
ob = bpy.context.active_object
ob.data.materials.append(bpy.data.materials[name])
print("append by name OK")
