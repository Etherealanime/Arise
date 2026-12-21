"""
Headless Blender script: Sung Jinwoo's Daily Training Quest animations.

Creates a humanoid armature and keyframes:
  * daily_run_cycle      - 5 km out / 5 km back run loop
  * daily_pushup_cycle   - 0/100 push-up loop
  * daily_situp_cycle    - 0/100 sit-up loop

Run with:
    blender --background --python assets_src/blender/scripts/generate_daily_training.py

Outputs:
    assets_src/blender/daily_training/arise_daily_training.blend
    assets_src/blender/daily_training/arise_daily_training.glb
"""

import bpy
import math
import os
from mathutils import Vector, Euler

BLEND_OUT = r"D:/Arise/assets_src/blender/daily_training/arise_daily_training.blend"
GLB_OUT = r"D:/Arise/assets_src/blender/daily_training/arise_daily_training.glb"
PREVIEW_DIR = r"D:/Arise/assets_src/blender/previews"

os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

HEAD_Y = 1.65; BODY_Y = 1.05; HIP_Y = 0.55; LEG_Y = 0.35
ARM_X = 0.45; LEG_X = 0.22; LIMB = 0.3

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for a in bpy.data.actions:
        bpy.data.actions.remove(a)
    for arm in bpy.data.armatures:
        bpy.data.armatures.remove(arm)


def build_rig(name="jinwoo_rig"):
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, HIP_Y, 0))
    arm = bpy.context.active_object
    arm.name = name
    at = arm.data
    at.name = name + "_armature"
    def eb(n, h, t, p=None):
        b = at.edit_bones.new(n); b.head = h; b.tail = t
        if p: b.parent = p
        return b
    root  = eb("root",   Vector((0,HIP_Y,0)),   Vector((0,HIP_Y+0.3,0)))
    body  = eb("body",   Vector((0,HIP_Y+0.3,0)),Vector((0,BODY_Y,0)), root)
    head  = eb("head",   Vector((0,BODY_Y+0.3,0)),Vector((0,HEAD_Y,0)), body)
    r_arm = eb("right_arm",Vector((ARM_X,BODY_Y,0)),Vector((ARM_X+LIMB,BODY_Y,0)), body)
    l_arm = eb("left_arm", Vector((-ARM_X,BODY_Y,0)),Vector((-ARM_X-LIMB,BODY_Y,0)), body)
    r_leg = eb("right_leg",Vector((LEG_X,HIP_Y+0.3,0)),Vector((LEG_X,LEG_Y,0)), root)
    l_leg = eb("left_leg", Vector((-LEG_X,HIP_Y+0.3,0)),Vector((-LEG_X,LEG_Y,0)), root)
    bpy.ops.object.editmode_toggle()
    bpy.ops.object.posemode_toggle()
    pose = arm.pose
    for bn in list(pose.bones.keys()):
        pose.bones[bn].rotation_mode = 'XYZ'
    bpy.ops.object.posemode_toggle()
    return arm


def rot(arm, bone, frame, xyz):
    p = arm.pose.bones[bone]
    p.rotation_euler = Euler(xyz, 'XYZ')
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=0)
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=1)
    p.keyframe_insert(data_path="rotation_euler", frame=frame, index=2)


def loc(arm, bone, frame, xyz):
    p = arm.pose.bones[bone]
    p.location = Vector(xyz)
    p.keyframe_insert(data_path="location", frame=frame, index=0)
    p.keyframe_insert(data_path="location", frame=frame, index=1)
    p.keyframe_insert(data_path="location", frame=frame, index=2)


def action(name, frames):
    ac = bpy.data.actions.new(name=name)
    ac.use_fake_user = True  # keep orphan actions in the saved .blend
    arm = bpy.data.objects.get("jinwoo_rig")
    arm.animation_data_create()
    arm.animation_data.action = ac
    # NLA strip so the action is exported to glTF and stays editable
    ad = arm.animation_data
    track = ad.nla_tracks.new()
    track.name = ac.name
    track.strips.new(ac.name, start=1, action=ac)
    return ac


clear_scene()
arm = build_rig()

# ===========================================================================
# daily_run_cycle : 30-frame loop, arm swing opposite legs, torso lean, bounce
# ===========================================================================
ac = action("daily_run_cycle", 30)
for f in range(1, 31):
    t = (f - 1) / 30.0 * 2 * math.pi
    # leg swing: right leg forward when sin(t)>0
    leg_r = math.sin(t) * 0.35        # right leg forward/back
    leg_l = -leg_r
    # knee bend when leg swings back
    knee_r = abs(math.sin(t)) * 0.25
    knee_l = knee_r
    # arm swing opposite legs
    arm_r = -leg_r * 0.9
    arm_l = -leg_l * 0.9
    # torso lean forward + bounce
    lean = math.radians(8)
    bounce = abs(math.sin(t * 2)) * 0.03
    # head slight nod
    nod = math.sin(t * 2) * 0.02

    rot(arm, "right_leg", f, (leg_r, 0, 0))
    rot(arm, "left_leg",  f, (leg_l, 0, 0))
    rot(arm, "right_arm", f, (0, 0, arm_r))
    rot(arm, "left_arm",  f, (0, 0, arm_l))
    rot(arm, "body",      f, (lean, 0, math.sin(t) * 0.03))
    rot(arm, "head",      f, (nod * 0.5, math.sin(t) * 0.02, 0))
    loc(arm, "body",      f, (0, BODY_Y + bounce, 0))

# ===========================================================================
# daily_pushup_cycle : 24-frame loop anchored to floor
# ===========================================================================
ac = action("daily_pushup_cycle", 24)
for f in range(1, 25):
    t = (f - 1) / 24.0 * 2 * math.pi
    # elbow bend: arms extend at t=0, bend down at t=pi
    elbow = math.sin(t)  # +1 = arms straight up (top), -1 = chest down (bottom)
    # arms rotate at shoulder: straight up = 0, bending down = negative X
    arm_bend = math.radians(-55 * (1 - elbow))  # 0 at top, -55 deg at bottom
    # chest height above floor
    chest_y = 0.30 + 0.18 * (1 + elbow) / 2.0  # 0.30 bottom, 0.48 top
    # head neutral
    rot(arm, "right_arm", f, (arm_bend, 0, math.radians(8)))
    rot(arm, "left_arm",  f, (arm_bend, 0, math.radians(-8)))
    rot(arm, "body",      f, (0, 0, 0))
    rot(arm, "head",      f, (0, 0, 0))
    loc(arm, "body",      f, (0, chest_y, 0))
    loc(arm, "right_leg", f, (LEG_X, 0.02, 0))
    loc(arm, "left_leg",  f, (-LEG_X, 0.02, 0))
    # toes planted (legs straight back)
    rot(arm, "right_leg", f, (math.radians(-5), 0, 0))
    rot(arm, "left_leg",  f, (math.radians(-5), 0, 0))

# ===========================================================================
# daily_situp_cycle : 24-frame loop on the ground
# ===========================================================================
ac = action("daily_situp_cycle", 24)
for f in range(1, 25):
    t = (f - 1) / 24.0 * 2 * math.pi
    # curl: lying flat at t=pi, sitting up at t=0
    curl = math.sin(t)  # +1 = sitting up, -1 = lying back
    torso_curl = math.radians(55 * (1 + curl) / 2.0)  # 0 lying, 55 deg sitting
    # hands cross chest when sitting up
    hand_cross = math.radians(40 * (1 + curl) / 2.0)
    # head neutral to slight tuck when sitting
    head_tuck = math.radians(-10 * (1 + curl) / 2.0)
    # hips stay on floor
    rot(arm, "body",      f, (torso_curl, 0, 0))
    rot(arm, "right_arm", f, (hand_cross, 0, math.radians(-15)))
    rot(arm, "left_arm",  f, (hand_cross, 0, math.radians(15)))
    rot(arm, "head",      f, (head_tuck, 0, 0))
    loc(arm, "body",      f, (0, 0.28 + 0.12 * (1 + curl) / 2.0, 0))
    # knees bent, feet planted
    rot(arm, "right_leg", f, (math.radians(30), 0, 0))
    rot(arm, "left_leg",  f, (math.radians(30), 0, 0))

# ===========================================================================
# Export
# ===========================================================================
if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='SELECT')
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

print("\n=== Actions ===")
for ac in bpy.data.actions:
    print(f"  - {ac.name} ({int(ac.frame_range[0])}-{int(ac.frame_range[1])})")

print("DONE")
