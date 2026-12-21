"""
Headless Blender script: boss fight choreography animations for Arise.

Creates a humanoid armature (player) + boss prop bones (Igris greatsword,
Kasaka tail/jaw) and keyframes every attack/telegraph/dodge animation.

Run with:
    blender --background --python assets_src/blender/scripts/generate_boss_fights.py

Outputs:
    assets_src/blender/boss_fights/arise_boss_fights.blend
    assets_src/blender/boss_fights/arise_boss_fights.glb
"""

import bpy
import math
import os
from mathutils import Vector, Euler

BLEND_OUT = r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.blend"
GLB_OUT = r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.glb"
PREVIEW_DIR = r"D:/Arise/assets_src/blender/previews"

os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

# Rig proportions (blocks)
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
    # Igris greatsword prop bone (held in right hand)
    sword = eb("igris_sword", Vector((ARM_X+LIMB,BODY_Y,0)), Vector((ARM_X+LIMB+0.5,BODY_Y,0)), r_arm)
    # Kasaka tail + jaw bones
    tail  = eb("kasaka_tail", Vector((0,LEG_Y,0.3)), Vector((0,LEG_Y,1.0)), l_leg)
    jaw   = eb("kasaka_jaw",  Vector((0,HEAD_Y-0.2,0.3)), Vector((0,HEAD_Y-0.2,0.7)), head)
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


arm = build_rig()
bones = arm.pose.bones

# ===========================================================================
# PLAYER BOSS COMBAT
# ===========================================================================

# --- boss_combo_1 : fast dual-dagger combo (24 frames) ---
ac = action("boss_combo_1", 24)
for f in range(1, 25):
    if f <= 6:
        r = math.radians(40*(f-1)/6)
        rot(arm,"right_arm",f,(0,0,-r))
        rot(arm,"body",f,(0,0,math.radians(8*(f-1)/6)))
    elif f <= 14:
        p=(f-6)/8.0
        rot(arm,"right_arm",f,(0,0,math.radians(-40)+math.radians(120*p)))
        rot(arm,"left_arm",f,(0,0,math.radians(20*p)))
        rot(arm,"body",f,(0,0,math.radians(8)-math.radians(16*p)))
    elif f <= 18:
        p=(f-14)/4.0
        rot(arm,"left_arm",f,(0,0,math.radians(20)+math.radians(100*p)))
        rot(arm,"body",f,(0,0,math.radians(-8)+math.radians(12*p)))
    else:
        p=(f-18)/6.0
        rot(arm,"left_arm",f,(0,0,math.radians(120)*(1-p)))
        rot(arm,"right_arm",f,(0,0,math.radians(-60)*(1-p)))
        rot(arm,"body",f,(0,0,math.radians(4)*(1-p)))
        loc(arm,"body",f,(0,1.05*(1-p),0))

# --- boss_combo_2 : heavy dual-dagger finisher (30 frames) ---
ac = action("boss_combo_2", 30)
for f in range(1, 31):
    if f <= 8:
        r=math.radians(50*(f-1)/8)
        rot(arm,"right_arm",f,(math.radians(20),0,-r))
        rot(arm,"left_arm",f,(math.radians(20),0,r))
        loc(arm,"body",f,(0,1.05-0.08*(f-1)/8,-0.12*(f-1)/8))
    elif f <= 17:
        p=(f-8)/9.0
        rot(arm,"right_arm",f,(math.radians(-60*p),0,math.radians(-50)+math.radians(140*p)))
        rot(arm,"left_arm",f,(math.radians(-60*p),0,math.radians(50)-math.radians(140*p)))
        loc(arm,"body",f,(0,0.97+0.16*p,-0.12+0.55*p))
        rot(arm,"head",f,(math.radians(-15*p),0,0))
    else:
        p=(f-17)/13.0
        rot(arm,"right_arm",f,(math.radians(-60),0,math.radians(90)*(1-p)))
        rot(arm,"left_arm",f,(math.radians(-60),0,math.radians(-90)*(1-p)))
        loc(arm,"body",f,(0,1.13-0.08*p,0.43*(1-p)))
        rot(arm,"head",f,(math.radians(-15)*(1-p),0,0))

# --- lunge_stab : lunge into boss opening (22 frames) ---
ac = action("lunge_stab", 22)
for f in range(1, 23):
    if f <= 7:
        r=math.radians(35*(f-1)/7)
        rot(arm,"right_arm",f,(math.radians(15),0,-r))
        rot(arm,"left_arm",f,(math.radians(15),0,r))
        loc(arm,"body",f,(0,1.05,-0.2*(f-1)/7))
    elif f <= 14:
        p=(f-7)/7.0
        rot(arm,"right_arm",f,(math.radians(-50*p),0,math.radians(-35)+math.radians(90*p)))
        rot(arm,"left_arm",f,(math.radians(-20*p),0,math.radians(35)-math.radians(90*p)))
        loc(arm,"body",f,(0,1.05-0.06+0.12*p,-0.2+1.1*p))
    else:
        p=(f-14)/8.0
        rot(arm,"right_arm",f,(math.radians(-50),0,math.radians(55)*(1-p)))
        rot(arm,"left_arm",f,(math.radians(-20),0,math.radians(-55)*(1-p)))
        loc(arm,"body",f,(0,0.95+0.1*p,0.9*(1-p)))

# --- dodge_roll : sidestep parry roll (16 frames) ---
ac = action("dodge_roll", 16)
for f in range(1, 17):
    if f <= 6:
        loc(arm,"body",f,(0.45*(f-1)/6,1.05,0))
        rot(arm,"right_arm",f,(0,math.radians(50*(f-1)/6),math.radians(25)))
        rot(arm,"left_arm",f,(0,math.radians(50*(f-1)/6),math.radians(-25)))
        rot(arm,"body",f,(math.radians(20*(f-1)/6),0,math.radians(-15*(f-1)/6)))
    elif f <= 10:
        loc(arm,"body",f,(0.45,1.05,0))
        rot(arm,"body",f,(math.radians(20),0,math.radians(-15)))
    else:
        p=(f-10)/6.0
        loc(arm,"body",f,(0.45*(1-p),1.05,0))
        rot(arm,"right_arm",f,(math.radians(50)*(1-p),math.radians(50)*(1-p),math.radians(25)*(1-p)))
        rot(arm,"left_arm",f,(math.radians(50)*(1-p),math.radians(50)*(1-p),math.radians(-25)*(1-p)))
        rot(arm,"body",f,(math.radians(20)*(1-p),0,math.radians(-15)*(1-p)))

# --- stagger_recovery : recoil then stabilize (20 frames) ---
ac = action("stagger_recovery", 20)
for f in range(1, 21):
    if f <= 8:
        r=math.radians(25*(f-1)/8)
        rot(arm,"body",f,(math.radians(12),0,math.radians(18*(f-1)/8)))
        rot(arm,"right_arm",f,(0,0,r))
        rot(arm,"left_arm",f,(0,0,-r))
        loc(arm,"head",f,(0,1.65-0.05*(f-1)/8,0))
    elif f <= 14:
        p=(f-8)/6.0
        rot(arm,"body",f,(math.radians(12)*(1-p),0,math.radians(18)*(1-p)))
        rot(arm,"right_arm",f,(0,0,math.radians(25)*(1-p)))
        rot(arm,"left_arm",f,(0,0,math.radians(-25)*(1-p)))
        loc(arm,"head",f,(0,1.6+0.05*p,0))
    else:
        p=(f-14)/6.0
        rot(arm,"body",f,(0,0,math.radians(0)*(p)))  # settle

# --- arise_command_stance : outstretched hand summoning (28 frames) ---
ac = action("arise_command_stance", 28)
for f in range(1, 29):
    if f <= 11:
        p=(f-1)/10.0
        rot(arm,"right_arm",f,(math.radians(-30*p),math.radians(50*p),math.radians(-15)))
        rot(arm,"left_arm",f,(math.radians(-15*p),math.radians(-35*p),math.radians(15)))
        rot(arm,"head",f,(0,math.radians(8*p),0))
        loc(arm,"body",f,(0,1.05+0.12*p,0))
    elif f <= 20:
        pass  # hold
    else:
        p=(f-20)/8.0
        rot(arm,"right_arm",f,(math.radians(-30)*(1-p),math.radians(50)*(1-p),math.radians(-15)*(1-p)))
        rot(arm,"left_arm",f,(math.radians(-15)*(1-p),math.radians(-35)*(1-p),math.radians(15)*(1-p)))
        rot(arm,"head",f,(0,math.radians(8)*(1-p),0))
        loc(arm,"body",f,(0,1.17-0.12*p,0))

# ===========================================================================
# BOSS: BLOOD-RED COMMANDER IGRIS (greatsword)
# ===========================================================================

# --- igris_overhead_cleave : telegraph -> strike -> recovery (36 frames) ---
ac = action("igris_overhead_cleave", 36)
for f in range(1, 37):
    if f <= 12:
        p=(f-1)/11.0
        rot(arm,"right_arm",f,(math.radians(-110+140*p),0,math.radians(10*p)))
        rot(arm,"body",f,(math.radians(-10*p),0,math.radians(5*p)))
        rot(arm,"head",f,(math.radians(5*p),0,0))
    elif f <= 20:
        p=(f-12)/8.0
        rot(arm,"right_arm",f,(math.radians(30)-math.radians(260*p),0,math.radians(10)+math.radians(40*p)))
        rot(arm,"body",f,(math.radians(-10)+math.radians(20*p),0,math.radians(5)-math.radians(10*p)))
    else:
        p=(f-20)/16.0
        rot(arm,"right_arm",f,(math.radians(-230)+math.radians(230*p),0,math.radians(50)*(1-p)))
        rot(arm,"body",f,(math.radians(10)*(1-p),0,math.radians(-5)*(1-p)))
        rot(arm,"head",f,(math.radians(5)*(1-p),0,0))

# --- igris_sweeping_slash : horizontal sweep (26 frames) ---
ac = action("igris_sweeping_slash", 26)
for f in range(1, 27):
    if f <= 7:
        r=math.radians(60*(f-1)/7)
        rot(arm,"right_arm",f,(math.radians(-20),0,-r))
        rot(arm,"body",f,(0,0,math.radians(-15*(f-1)/7)))
    elif f <= 15:
        p=(f-7)/8.0
        rot(arm,"right_arm",f,(math.radians(-20),0,math.radians(-60)+math.radians(140*p)))
        rot(arm,"body",f,(0,0,math.radians(-15)+math.radians(30*p)))
    else:
        p=(f-15)/11.0
        rot(arm,"right_arm",f,(math.radians(-20),0,math.radians(80)*(1-p)))
        rot(arm,"body",f,(0,0,math.radians(15)*(1-p)))

# --- igris_dash_thrust : lunge thrust (20 frames) ---
ac = action("igris_dash_thrust", 20)
for f in range(1, 21):
    if f <= 6:
        r=math.radians(40*(f-1)/6)
        rot(arm,"right_arm",f,(math.radians(-10),0,-r))
        loc(arm,"body",f,(0,1.05,-0.15*(f-1)/6))
    elif f <= 13:
        p=(f-6)/7.0
        rot(arm,"right_arm",f,(math.radians(-40*p),0,math.radians(-40)+math.radians(80*p)))
        loc(arm,"body",f,(0,0.9-0.05+0.15*p,-0.15+0.9*p))
    else:
        p=(f-13)/7.0
        rot(arm,"right_arm",f,(math.radians(-40),0,math.radians(40)*(1-p)))
        loc(arm,"body",f,(0,0.85+0.2*p,0.75*(1-p)))

# --- igris_kneel_defeat : shadow extraction kneel (30 frames) ---
ac = action("igris_kneel_defeat", 30)
for f in range(1, 31):
    if f <= 10:
        r=math.radians(70*(f-1)/10)
        rot(arm,"body",f,(math.radians(-25*(f-1)/10),0,0))
        loc(arm,"head",f,(0,1.65-0.35*(f-1)/10,0))
    elif f <= 22:
        pass  # kneel hold
    else:
        p=(f-22)/8.0
        rot(arm,"right_leg",f,(math.radians(70)*(1-p),0,0))
        rot(arm,"body",f,(math.radians(-25)*(1-p),0,0))
        loc(arm,"head",f,(0,1.3+0.35*p,0))

# ===========================================================================
# BOSS: KASAKA VENOM-FANG (tail + jaw)
# ===========================================================================

# --- kasaka_coil_telegraph : coil before strike (22 frames) ---
ac = action("kasaka_coil_telegraph", 22)
for f in range(1, 23):
    if f <= 10:
        r=math.radians(45*(f-1)/10)
        rot(arm,"body",f,(0,0,r))
        rot(arm,"kasaka_tail",f,(0,math.radians(30*(f-1)/10),0))
        rot(arm,"kasaka_jaw",f,(math.radians(-20*(f-1)/10),0,0))
    elif f <= 18:
        pass  # coiled hold
    else:
        p=(f-18)/4.0
        rot(arm,"body",f,(0,0,math.radians(45)*(1-p)))
        rot(arm,"kasaka_tail",f,(0,math.radians(30)*(1-p),0))
        rot(arm,"kasaka_jaw",f,(math.radians(-20)*(1-p),0,0))

# --- kasaka_lunge_bite : lunging bite strike (18 frames) ---
ac = action("kasaka_lunge_bite", 18)
for f in range(1, 19):
    if f <= 6:
        r=math.radians(30*(f-1)/6)
        rot(arm,"kasaka_jaw",f,(math.radians(-40*(f-1)/6),0,0))
        loc(arm,"body",f,(0,0.4,-0.2*(f-1)/6))
    elif f <= 11:
        p=(f-6)/5.0
        rot(arm,"kasaka_jaw",f,(math.radians(-40)+math.radians(70*p),0,0))
        loc(arm,"body",f,(0,0.2+0.3*p,-0.2+0.9*p))
    else:
        p=(f-11)/7.0
        rot(arm,"kasaka_jaw",f,(math.radians(30)*(1-p),0,0))
        loc(arm,"body",f,(0,0.5-0.1*p,0.7*(1-p)))

# --- kasaka_tail_whip : tail sweep (20 frames) ---
ac = action("kasaka_tail_whip", 20)
for f in range(1, 21):
    if f <= 6:
        r=math.radians(80*(f-1)/6)
        rot(arm,"kasaka_tail",f,(0,0,r))
        rot(arm,"body",f,(0,0,math.radians(-15*(f-1)/6)))
    elif f <= 13:
        p=(f-6)/7.0
        rot(arm,"kasaka_tail",f,(0,0,math.radians(80)-math.radians(200*p)))
        rot(arm,"body",f,(0,0,math.radians(-15)+math.radians(30*p)))
    else:
        p=(f-13)/7.0
        rot(arm,"kasaka_tail",f,(0,0,math.radians(-120)*(1-p)))
        rot(arm,"body",f,(0,0,math.radians(15)*(1-p)))

# --- kasaka_collapse : collapse pose (24 frames) ---
ac = action("kasaka_collapse", 24)
for f in range(1, 25):
    if f <= 10:
        r=math.radians(50*(f-1)/10)
        rot(arm,"body",f,(math.radians(-40*(f-1)/10),0,0))
        loc(arm,"head",f,(0,1.65-0.45*(f-1)/10,0))
    elif f <= 18:
        pass  # collapsed
    else:
        p=(f-18)/6.0
        rot(arm,"right_leg",f,(math.radians(50)*(1-p),0,0))
        rot(arm,"body",f,(math.radians(-40)*(1-p),0,0))
        loc(arm,"head",f,(0,1.2+0.45*p,0))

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
