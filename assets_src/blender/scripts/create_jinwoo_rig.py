"""
Headless Blender script: create Sung Jinwoo (player) Minecraft-proportioned
combat rig and keyframed combat animations for the Arise Solo Leveling mod.

Run with:
    blender --background --python assets_src/blender/scripts/create_jinwoo_rig.py

Outputs:
    assets_src/blender/scenes/jinwoo_combat_rig.blend   (source, all actions)
    assets_src/blender/exports/jinwoo_combat_rig.glb    (all animations baked)
"""

import bpy
import math
from mathutils import Vector, Euler

BLEND_OUT = r"D:/Arise/assets_src/blender/scenes/jinwoo_combat_rig.blend"
GLB_OUT   = r"D:/Arise/assets_src/blender/exports/jinwoo_combat_rig.glb"

# Minecraft player proportions (1 block ~= 1 Blender unit)
HEAD_SIZE   = 0.6
BODY_SIZE   = 0.6
LIMB_SIZE   = 0.3
BODY_Y      = 1.05
HEAD_Y      = 1.65
LEG_Y       = 0.35
HIP_Y       = 0.55
ARM_X       = 0.45
LEG_X       = 0.22

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for action in bpy.data.actions:
        bpy.data.actions.remove(action)
    for arm in bpy.data.armatures:
        bpy.data.armatures.remove(arm)
    for mesh in bpy.data.meshes:
        bpy.data.meshes.remove(mesh)
    for mat in bpy.data.materials:
        bpy.data.materials.remove(mat)


def add_cube(name, size, location, rotation=(0, 0, 0), parent_bone=None, armature=None):
    sx, sy, sz = size
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (sx, sy, sz)
    obj.rotation_euler = Euler(rotation)
    if parent_bone and armature:
        obj.parent = armature
        obj.parent_type = 'BONE'
        obj.parent_bone = parent_bone
        obj.matrix_parent_inverse = (armature.matrix_world @ armature.pose.bones[parent_bone].matrix).inverted()
    mat = bpy.data.materials.new(name=f"mat_{name}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.85, 0.85, 0.9, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# Build armature + bones
# ---------------------------------------------------------------------------

clear_scene()

bpy.ops.object.armature_add(enter_editmode=True, location=(0, HIP_Y, 0))
arm = bpy.context.active_object
arm.name = "jinwoo_rig"
armature = arm.data
armature.name = "jinwoo_rig_armature"

def edit_bone(name, head, tail, parent=None):
    b = armature.edit_bones.new(name)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = parent
    return b

root   = edit_bone("root",   Vector((0, HIP_Y, 0)),              Vector((0, HIP_Y + 0.3, 0)))
body   = edit_bone("body",   Vector((0, HIP_Y + 0.3, 0)),        Vector((0, BODY_Y, 0)), parent=root)
head   = edit_bone("head",   Vector((0, BODY_Y + BODY_SIZE/2, 0)), Vector((0, HEAD_Y, 0)), parent=body)
r_arm  = edit_bone("right_arm", Vector((ARM_X, BODY_Y, 0)),      Vector((ARM_X + LIMB_SIZE, BODY_Y, 0)), parent=body)
l_arm  = edit_bone("left_arm", Vector((-ARM_X, BODY_Y, 0)),     Vector((-ARM_X - LIMB_SIZE, BODY_Y, 0)), parent=body)
dagger = edit_bone("dagger_pivot", Vector((ARM_X + LIMB_SIZE, BODY_Y, 0)),
                   Vector((ARM_X + LIMB_SIZE + 0.2, BODY_Y, 0)), parent=r_arm)
r_leg  = edit_bone("right_leg", Vector((LEG_X, HIP_Y + 0.3, 0)), Vector((LEG_X, LEG_Y, 0)), parent=root)
l_leg  = edit_bone("left_leg",  Vector((-LEG_X, HIP_Y + 0.3, 0)), Vector((-LEG_X, LEG_Y, 0)), parent=root)

bpy.ops.object.editmode_toggle()

# Body-part cubes parented to bones
add_cube("mesh_head",    (HEAD_SIZE, HEAD_SIZE, HEAD_SIZE),  (0, HEAD_Y, 0),                    parent_bone="head", armature=arm)
add_cube("mesh_body",    (BODY_SIZE, BODY_SIZE, BODY_SIZE),   (0, BODY_Y, 0),                    parent_bone="body", armature=arm)
add_cube("mesh_right_arm",(LIMB_SIZE, LIMB_SIZE, LIMB_SIZE*2), (ARM_X, BODY_Y, 0),              parent_bone="right_arm", armature=arm)
add_cube("mesh_left_arm", (LIMB_SIZE, LIMB_SIZE, LIMB_SIZE*2), (-ARM_X, BODY_Y, 0),            parent_bone="left_arm", armature=arm)
add_cube("mesh_right_leg",(LIMB_SIZE, LIMB_SIZE*2, LIMB_SIZE),  (LEG_X, LEG_Y, 0),              parent_bone="right_leg", armature=arm)
add_cube("mesh_left_leg", (LIMB_SIZE, LIMB_SIZE*2, LIMB_SIZE), (-LEG_X, LEG_Y, 0),             parent_bone="left_leg", armature=arm)
add_cube("mesh_dagger",  (0.05, 0.05, 0.35), (ARM_X + LIMB_SIZE + 0.15, BODY_Y, 0),
         rotation=(0, 0, math.radians(90)), parent_bone="dagger_pivot", armature=arm)

bpy.ops.object.posemode_toggle()
pose = arm.pose
bones = pose.bones
for bn in list(bones.keys()):
    bones[bn].rotation_mode = 'XYZ'
bpy.ops.object.posemode_toggle()

# ---------------------------------------------------------------------------
# Animation: create action, set active, keyframe, repeat
# ---------------------------------------------------------------------------

def begin_action(name):
    action = bpy.data.actions.new(name=name)
    arm.animation_data_create()
    arm.animation_data.action = action
    return action


def rot(bone_name, frame, xyz):
    p = bones[bone_name]
    p.rotation_euler = Euler(xyz, 'XYZ')
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=0)
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=2)


def loc(bone_name, frame, xyz):
    p = bones[bone_name]
    p.location = Vector(xyz)
    p.keyframe_insert(data_path="location", frame=frame, index=0)
    p.keyframe_insert(data_path="location", frame=frame, index=1)
    p.keyframe_insert(data_path="location", frame=frame, index=2)


# 1. idle - breathing / stance (60 frames, loops)
begin_action("jinwoo_idle")
for f in range(1, 61):
    t = (f - 1) / 60.0 * 2 * math.pi
    breath = math.sin(t * 2) * 0.015
    nod = math.sin(t * 3) * 0.03
    loc("body",   f, (0, BODY_Y + breath, 0))
    loc("head",   f, (0, HEAD_Y + breath, nod))
    rot("head",   f, (nod * 0.5, math.sin(t) * 0.02, 0))
    rot("right_arm", f, (0, 0, math.sin(t) * 0.05))
    rot("left_arm",  f, (0, 0, -math.sin(t) * 0.05))

# 2. jinwoo_dagger_slash_1 - fast right slash (20 frames)
begin_action("jinwoo_dagger_slash_1")
for f in range(1, 21):
    if f <= 5:
        r = math.radians(20 * (f - 1) / 5)
        rot("right_arm", f, (0, 0, -r))
        rot("body", f, (0, 0, math.radians(5 * (f - 1) / 5)))
    elif f <= 12:
        prog = (f - 5) / 7.0
        rot("right_arm", f, (0, 0, math.radians(-20) + math.radians(140 * prog)))
        rot("body", f, (0, 0, math.radians(5) - math.radians(10 * prog)))
    else:
        prog = (f - 12) / 8.0
        rot("right_arm", f, (0, 0, math.radians(120) * (1 - prog)))
        rot("body", f, (0, 0, math.radians(-5) * (1 - prog)))

# 3. jinwoo_dagger_slash_2 - fast left slash (20 frames)
begin_action("jinwoo_dagger_slash_2")
for f in range(1, 21):
    if f <= 5:
        r = math.radians(20 * (f - 1) / 5)
        rot("left_arm", f, (0, 0, r))
        rot("body", f, (0, 0, math.radians(-5 * (f - 1) / 5)))
    elif f <= 12:
        prog = (f - 5) / 7.0
        rot("left_arm", f, (0, 0, math.radians(20) - math.radians(140 * prog)))
        rot("body", f, (0, 0, math.radians(-5) + math.radians(10 * prog)))
    else:
        prog = (f - 12) / 8.0
        rot("left_arm", f, (0, 0, math.radians(-120) * (1 - prog)))
        rot("body", f, (0, 0, math.radians(5) * (1 - prog)))

# 4. jinwoo_heavy_stab - lunge thrust (30 frames)
begin_action("jinwoo_heavy_stab")
for f in range(1, 31):
    if f <= 8:
        r = math.radians(30 * (f - 1) / 8)
        rot("right_arm", f, (math.radians(20), 0, -r))
        rot("left_arm",  f, (math.radians(20), 0, r))
        loc("body", f, (0, BODY_Y - 0.05 * (f - 1) / 8, -0.1 * (f - 1) / 8))
    elif f <= 16:
        prog = (f - 8) / 8.0
        rot("right_arm", f, (math.radians(-40 * prog), 0, math.radians(-30) + math.radians(60 * prog)))
        rot("left_arm",  f, (math.radians(-40 * prog), 0, math.radians(30) - math.radians(60 * prog)))
        loc("body", f, (0, BODY_Y - 0.05 + 0.1 * prog, -0.1 + 0.5 * prog))
    else:
        prog = (f - 16) / 14.0
        rot("right_arm", f, (math.radians(-40), 0, math.radians(30) * (1 - prog)))
        rot("left_arm",  f, (math.radians(-40), 0, math.radians(-30) * (1 - prog)))
        loc("body", f, (0, BODY_Y, 0.4 * (1 - prog)))

# 5. jinwoo_boss_finisher - overhead cleave (40 frames)
begin_action("jinwoo_boss_finisher")
for f in range(1, 41):
    if f <= 10:
        r = math.radians(150 * (f - 1) / 10)
        rot("right_arm", f, (math.radians(-90 + r), 0, 0))
        rot("body", f, (math.radians(-10 * (f - 1) / 10), 0, 0))
    elif f <= 22:
        prog = (f - 10) / 12.0
        rot("right_arm", f, (math.radians(60) - math.radians(200 * prog), 0, math.radians(30 * prog)))
        rot("left_arm",  f, (math.radians(20 * prog), 0, math.radians(-20 * prog)))
        rot("body", f, (math.radians(-10) + math.radians(20 * prog), 0, math.radians(10 * prog)))
    else:
        prog = (f - 22) / 18.0
        rot("right_arm", f, (math.radians(-140) + math.radians(140 * prog), 0, math.radians(30) * (1 - prog)))
        rot("body", f, (math.radians(10) * (1 - prog), 0, math.radians(10) * (1 - prog)))

# 6. jinwoo_guard_dodge - defensive sidestep / parry (15 frames)
begin_action("jinwoo_guard_dodge")
for f in range(1, 16):
    if f <= 6:
        loc("body", f, (0.25 * (f - 1) / 6, BODY_Y, 0))
        rot("right_arm", f, (0, math.radians(45 * (f - 1) / 6), math.radians(20)))
        rot("left_arm",  f, (0, math.radians(45 * (f - 1) / 6), math.radians(-20)))
    elif f <= 10:
        loc("body", f, (0.25, BODY_Y, 0))
    else:
        prog = (f - 10) / 5.0
        loc("body", f, (0.25 * (1 - prog), BODY_Y, 0))
        rot("right_arm", f, (math.radians(45) * (1 - prog), math.radians(45) * (1 - prog), math.radians(20) * (1 - prog)))
        rot("left_arm",  f, (math.radians(45) * (1 - prog), math.radians(45) * (1 - prog), math.radians(-20) * (1 - prog)))

# 7. jinwoo_arise_command - outstretched hand summoning stance (40 frames)
begin_action("jinwoo_arise_command")
for f in range(1, 41):
    if f <= 12:
        prog = (f - 1) / 11.0
        loc("body", f, (0, BODY_Y + 0.1 * prog, 0))
        rot("right_arm", f, (math.radians(-30 * prog), math.radians(45 * prog), math.radians(-10)))
        rot("left_arm",  f, (math.radians(-15 * prog), math.radians(-30 * prog), math.radians(10)))
        rot("head", f, (0, math.radians(5 * prog), 0))
    elif f <= 28:
        pass
    else:
        prog = (f - 28) / 12.0
        loc("body", f, (0, BODY_Y + 0.1 * (1 - prog), 0))
        rot("right_arm", f, (math.radians(-30) * (1 - prog), math.radians(45) * (1 - prog), math.radians(-10) * (1 - prog)))
        rot("left_arm",  f, (math.radians(-15) * (1 - prog), math.radians(-30) * (1 - prog), math.radians(10) * (1 - prog)))
        rot("head", f, (0, math.radians(5) * (1 - prog), 0))

# ---------------------------------------------------------------------------
# Export .blend (source) and .glb (all actions baked via NLA)
# ---------------------------------------------------------------------------

if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# Put every action onto an NLA track so glTF exports all of them
ad = arm.animation_data
if ad.nla_tracks is None:
    ad.nla_tracks = bpy.data.armatures[armature.name].id_properties_ui  # no-op guard
# ensure nla_tracks exists
_ = ad.nla_tracks
for action in bpy.data.actions:
    track = ad.nla_tracks.new()
    track.name = action.name
    track.strips.new(action.name, start=1, action=action)

bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.data.objects:
    ob.select_set(True)
bpy.context.view_layer.objects.active = arm

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, check_existing=False)
print(f"Saved BLEND: {BLEND_OUT}")

bpy.ops.export_scene.gltf(
    filepath=GLB_OUT,
    export_format='GLB',
    export_animations=True,
    export_nla_strips=True,
    export_force_sampling=True,
    export_frame_step=1,
)
print(f"Saved GLB: {GLB_OUT}")

print("=== Actions ===")
for ac in bpy.data.actions:
    print(f"  - {ac.name} ({int(ac.frame_range[0])}-{int(ac.frame_range[1])})")

print("DONE")
