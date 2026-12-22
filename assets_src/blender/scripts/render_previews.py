"""Render the Arise preview images from the four built .blend scenes.

Usage (headless):
    blender --background --factory-startup --python render_previews.py -- [scenes...]
    scenes: combat weapons boss training (default: all)
    optional: --samples N   override EEVEE samples
              --scale F     resolution scale factor (default 1.0)

Outputs go to assets_src/blender/previews/ (per-action / per-view previews)
and assets_src/blender/previews/shots/ (extra shots used by the composed
final_pass_preview.png board).  The board itself is composed by
compose_preview_board.py with Pillow (run it with plain Python afterwards).
"""
from __future__ import annotations

import math
import sys
import time
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from arise_palette import (  # noqa: E402
    PREVIEW_DIR, COMBAT_BLEND, WEAPONS_BLEND, BOSS_BLEND, TRAINING_BLEND,
)
from blender_arise_lib import look_at, attach_action  # noqa: E402

SHOTS_DIR = PREVIEW_DIR / "shots"
SCALE = 1.0
SAMPLES_OVERRIDE = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def action_fcurves(act):
    """Blender 5.x layered action -> flat list of F-Curves."""
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            try:
                bags = strip.channelbags
            except Exception:
                bags = []
            for cb in bags:
                out.extend(cb.fcurves)
    return out


class Poser:
    """Assigns actions to rigs and time-shifts their keys so several rigs can
    strike different local frames in the same still."""

    def __init__(self, scene):
        self.scene = scene
        self.shift: dict[str, float] = {}

    def _shift(self, act, delta: float):
        cur = self.shift.get(act.name, 0.0)
        d = delta - cur
        if abs(d) < 1e-9:
            return
        for fc in action_fcurves(act):
            for kp in fc.keyframe_points:
                kp.co.x += d
                kp.handle_left.x += d
                kp.handle_right.x += d
            fc.update()
        self.shift[act.name] = delta

    def apply(self, rigs: dict, F: int = 30):
        for rig_name, (act_name, f_local) in rigs.items():
            arm = bpy.data.objects[rig_name]
            act = bpy.data.actions[act_name]
            self._shift(act, float(F) - float(f_local))
            attach_action(arm, act)
        self.scene.frame_set(F)
        bpy.context.view_layer.update()


def make_cam(scene, name, loc, target, lens=50.0):
    cd = bpy.data.cameras.new(name + "_data")
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    look_at(cam, target)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    return cam


def render_still(scene, cam, path: Path, w: int, h: int, samples=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = int(round(100 * SCALE))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    if samples is not None:
        try:
            scene.eevee.taa_render_samples = samples
        except Exception as exc:
            print("WARN samples", exc)
    scene.render.filepath = str(path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"  rendered {path.name} ({w}x{h}) in {time.time() - t0:.1f}s")


def open_blend(path: Path, samples=None):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    if samples is not None:
        try:
            scene.eevee.taa_render_samples = samples
        except Exception as exc:
            print("WARN samples", exc)
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass
    return scene


def frames_for_action(act_name: str, frame: int) -> dict:
    return {"jinwoo_rig": (act_name, frame)}


# ---------------------------------------------------------------------------
# 1. Combat rig
# ---------------------------------------------------------------------------
def render_combat():
    print("== RENDER combat ==")
    scene = open_blend(COMBAT_BLEND, SAMPLES_OVERRIDE)
    poser = Poser(scene)
    hero = make_cam(scene, "PreviewHeroCam", (5.75, -10.75, 3.28), (0.90, 1.00, 1.52), lens=36)
    front = make_cam(scene, "PreviewFrontCam", (0.0, -5.0, 1.36), (0.0, 0.0, 1.17), lens=40)
    three = make_cam(scene, "Preview3QCam", (-3.3, -4.0, 1.85), (0.0, 0.0, 1.16), lens=42)
    side = make_cam(scene, "PreviewSideCam", (-5.2, -0.05, 1.42), (0.0, 0.02, 1.18), lens=42)
    close = make_cam(scene, "PreviewCloseCam", (1.75, -3.95, 1.72), (0.10, -0.05, 1.24), lens=46)

    # --- hero / board shots ---
    poser.apply({"jinwoo_rig": ("jinwoo_arise_command", 14)}, F=30)
    render_still(scene, hero, SHOTS_DIR / "combat_hero.png", 1280, 854)
    render_still(scene, close, SHOTS_DIR / "combat_closeup.png", 960, 680)

    # --- idle turnaround ---
    poser.apply({"jinwoo_rig": ("jinwoo_idle", 8)}, F=30)
    render_still(scene, front, PREVIEW_DIR / "preview_front_idle.png", 960, 540)
    render_still(scene, three, PREVIEW_DIR / "preview_3quarter_idle.png", 960, 540)
    render_still(scene, side, PREVIEW_DIR / "preview_side_idle.png", 960, 540)

    # --- per-action previews ---
    action_frames = [
        ("jinwoo_idle", 8),
        ("jinwoo_dagger_slash_1", 9),
        ("jinwoo_dagger_slash_2", 22),
        ("jinwoo_heavy_stab", 16),
        ("jinwoo_guard_dodge", 9),
        ("jinwoo_boss_finisher", 23),
        ("jinwoo_arise_command", 14),
    ]
    for act_name, frame in action_frames:
        poser.apply({"jinwoo_rig": (act_name, frame)}, F=30)
        render_still(scene, hero, PREVIEW_DIR / f"preview_action_{act_name}.png", 960, 540)

    # finisher slam impact (extra board shot)
    poser.apply({"jinwoo_rig": ("jinwoo_boss_finisher", 31)}, F=30)
    render_still(scene, hero, SHOTS_DIR / "combat_finisher_slam.png", 960, 540)


# ---------------------------------------------------------------------------
# 2. Weapons lineup
# ---------------------------------------------------------------------------
WEAPON_KEYS = ["jinwoo_dagger", "kasaka_fang", "knight_killer",
               "demon_king_daggers", "kamish_wrath", "igris_longsword"]
WEAPON_X = [-3.40, -2.04, -0.68, 0.68, 2.04, 3.40]


def render_weapons():
    print("== RENDER weapons ==")
    scene = open_blend(WEAPONS_BLEND, SAMPLES_OVERRIDE)
    cam = bpy.data.objects["weapon_cam"]
    render_still(scene, cam, PREVIEW_DIR / "weapons_preview.png", 1280, 800)

    for name, x in (("left", -2.72), ("mid", 0.0), ("right", 2.72)):
        c = make_cam(scene, f"PreviewPair_{name}", (x, -3.85, 1.42), (x, 0.0, 1.10), lens=35)
        render_still(scene, c, SHOTS_DIR / f"weapons_pair_{name}.png", 960, 600)

    # per-weapon portrait close-ups, framed from each object's bounds
    bpy.context.view_layer.update()
    for key, x in zip(WEAPON_KEYS, WEAPON_X):
        obj = bpy.data.objects[key]
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        zmin = min(p.z for p in pts)
        zmax = max(p.z for p in pts)
        xmin = min(p.x for p in pts)
        xmax = max(p.x for p in pts)
        cz = (zmin + zmax) * 0.5
        hh = (zmax - zmin) * 0.5
        hw = (xmax - xmin) * 0.5
        lens = 50.0
        dist = max(hh * 1.22 / 0.36, hw * 1.22 / 0.288, 1.45)
        c = make_cam(scene, f"Preview_{key}", (x, -dist, cz + 0.12), (x, 0.0, cz), lens=lens)
        render_still(scene, c, SHOTS_DIR / f"weapon_{key}.png", 640, 800)


# ---------------------------------------------------------------------------
# 3. Boss fights
# ---------------------------------------------------------------------------
B_JIN_GUARD = ("boss_combo_1", 0)
B_IGR_GUARD = ("igris_overhead_cleave", 0)
B_KAS_GUARD = ("kasaka_coil_telegraph", 0)


def render_boss():
    print("== RENDER boss ==")
    scene = open_blend(BOSS_BLEND, SAMPLES_OVERRIDE)
    poser = Poser(scene)
    cam = bpy.data.objects["Camera"]
    front = make_cam(scene, "PreviewFrontCam", (0.0, -11.2, 2.35), (0.0, 0.30, 1.55), lens=40)
    side = make_cam(scene, "PreviewSideCam", (-10.4, -4.4, 2.95), (-0.2, 0.45, 1.25), lens=38)
    c_igr = make_cam(scene, "PreviewIgrisCam", (1.38, -4.60, 2.02), (0.0, 0.25, 1.50), lens=44)
    c_kas = make_cam(scene, "PreviewKasakaCam", (5.15, -4.55, 2.05), (3.15, 0.22, 1.10), lens=44)
    c_jin = make_cam(scene, "PreviewJinwooCam", (-1.72, -4.45, 1.80), (-3.02, -0.16, 1.12), lens=46)

    HERO = {
        "jinwoo_rig": ("arise_command_stance", 14),
        "igris_rig": ("igris_overhead_cleave", 11),
        "kasaka_rig": ("kasaka_coil_telegraph", 8),
    }

    # --- hero shots ---
    poser.apply(HERO, F=30)
    render_still(scene, cam, PREVIEW_DIR / "boss_fights_preview.png", 1280, 854)
    render_still(scene, front, PREVIEW_DIR / "boss_fights_preview_front.png", 960, 540)
    render_still(scene, side, PREVIEW_DIR / "boss_fights_preview_side.png", 960, 540)

    # --- close-ups ---
    poser.apply({"jinwoo_rig": B_JIN_GUARD, "igris_rig": ("igris_overhead_cleave", 11),
                 "kasaka_rig": B_KAS_GUARD}, F=30)
    render_still(scene, c_igr, SHOTS_DIR / "boss_closeup_igris.png", 960, 680)
    poser.apply({"jinwoo_rig": B_JIN_GUARD, "igris_rig": B_IGR_GUARD,
                 "kasaka_rig": ("kasaka_coil_telegraph", 8)}, F=30)
    render_still(scene, c_kas, SHOTS_DIR / "boss_closeup_kasaka.png", 960, 680)
    poser.apply({"jinwoo_rig": ("arise_command_stance", 14), "igris_rig": B_IGR_GUARD,
                 "kasaka_rig": B_KAS_GUARD}, F=30)
    render_still(scene, c_jin, SHOTS_DIR / "boss_closeup_jinwoo.png", 960, 680)

    # --- per-action previews ---
    boss_actions = [
        ("jinwoo_rig", "boss_combo_1", 9),
        ("jinwoo_rig", "boss_combo_2", 22),
        ("jinwoo_rig", "lunge_stab", 11),
        ("jinwoo_rig", "dodge_roll", 8),
        ("jinwoo_rig", "stagger_recovery", 4),
        ("jinwoo_rig", "arise_command_stance", 14),
        ("igris_rig", "igris_overhead_cleave", 20),
        ("igris_rig", "igris_sweeping_slash", 14),
        ("igris_rig", "igris_dash_thrust", 10),
        ("igris_rig", "igris_kneel_defeat", 22),
        ("kasaka_rig", "kasaka_coil_telegraph", 8),
        ("kasaka_rig", "kasaka_lunge_bite", 9),
        ("kasaka_rig", "kasaka_tail_whip", 10),
        ("kasaka_rig", "kasaka_collapse", 19),
    ]
    for rig_name, act_name, frame in boss_actions:
        rigs = {"jinwoo_rig": B_JIN_GUARD, "igris_rig": B_IGR_GUARD, "kasaka_rig": B_KAS_GUARD}
        rigs[rig_name] = (act_name, frame)
        poser.apply(rigs, F=30)
        render_still(scene, cam, PREVIEW_DIR / f"preview_action_{act_name}.png", 960, 540)

    # --- two extra impact frames for the board ---
    poser.apply({"jinwoo_rig": ("boss_combo_1", 0), "igris_rig": ("igris_overhead_cleave", 20),
                 "kasaka_rig": B_KAS_GUARD}, F=30)
    render_still(scene, cam, SHOTS_DIR / "boss_igris_cleave_impact.png", 960, 540)
    poser.apply({"jinwoo_rig": ("dodge_roll", 8), "igris_rig": B_IGR_GUARD,
                 "kasaka_rig": ("kasaka_lunge_bite", 9)}, F=30)
    render_still(scene, cam, SHOTS_DIR / "boss_kasaka_bite_impact.png", 960, 540)


# ---------------------------------------------------------------------------
# 4. Daily training
# ---------------------------------------------------------------------------
def render_training():
    print("== RENDER training ==")
    scene = open_blend(TRAINING_BLEND, SAMPLES_OVERRIDE)
    poser = Poser(scene)
    cam = bpy.data.objects["Camera"]
    run34 = make_cam(scene, "PreviewRunCam", (2.95, -4.35, 1.78), (0.0, -0.05, 1.02), lens=44)
    push_side = make_cam(scene, "PreviewPushSideCam", (-4.4, -0.78, 0.98), (0.0, -0.78, 0.46), lens=35)
    push_34 = make_cam(scene, "PreviewPush3QCam", (2.8, -4.3, 1.9), (0.0, -0.72, 0.4), lens=36)
    sit_side = make_cam(scene, "PreviewSitSideCam", (-4.55, 0.2, 0.95), (0.0, 0.2, 0.58), lens=36)
    sit_34 = make_cam(scene, "PreviewSit3QCam", (2.9, -3.5, 1.6), (0.0, 0.15, 0.62), lens=36)
    ui_cam = make_cam(scene, "PreviewUICam", (0.0, -5.1, 2.62), (0.0, 5.8, 2.36), lens=30)

    # --- overview hero (run cycle) ---
    poser.apply({"jinwoo_rig": ("daily_run_cycle", 8)}, F=30)
    render_still(scene, cam, PREVIEW_DIR / "daily_training_preview.png", 1280, 854)
    render_still(scene, run34, PREVIEW_DIR / "daily_training_preview_front.png", 960, 540)
    render_still(scene, run34, PREVIEW_DIR / "preview_action_daily_run_cycle.png", 960, 540)
    render_still(scene, run34, SHOTS_DIR / "training_run_34.png", 960, 540)

    # --- push-ups ---
    poser.apply({"jinwoo_rig": ("daily_pushup_cycle", 0)}, F=30)
    render_still(scene, push_side, SHOTS_DIR / "training_pushup_side_top.png", 960, 540)
    poser.apply({"jinwoo_rig": ("daily_pushup_cycle", 12)}, F=30)
    render_still(scene, push_side, PREVIEW_DIR / "daily_training_preview_side.png", 960, 540)
    render_still(scene, push_side, SHOTS_DIR / "training_pushup_side_bottom.png", 960, 540)
    render_still(scene, push_34, SHOTS_DIR / "training_pushup_34.png", 960, 540)
    render_still(scene, cam, PREVIEW_DIR / "preview_action_daily_pushup_cycle.png", 960, 540)

    # --- sit-ups ---
    poser.apply({"jinwoo_rig": ("daily_situp_cycle", 0)}, F=30)
    render_still(scene, sit_side, SHOTS_DIR / "training_situp_side_lying.png", 960, 540)
    poser.apply({"jinwoo_rig": ("daily_situp_cycle", 12)}, F=30)
    render_still(scene, sit_side, SHOTS_DIR / "training_situp_side_top.png", 960, 540)
    render_still(scene, sit_34, SHOTS_DIR / "training_situp_34.png", 960, 540)
    render_still(scene, cam, PREVIEW_DIR / "preview_action_daily_situp_cycle.png", 960, 540)

    # --- system UI walls ---
    poser.apply({"jinwoo_rig": ("daily_run_cycle", 8)}, F=30)
    render_still(scene, ui_cam, SHOTS_DIR / "training_ui.png", 960, 540)


BUILDERS = {
    "combat": render_combat,
    "weapons": render_weapons,
    "boss": render_boss,
    "training": render_training,
}


def main():
    global SCALE, SAMPLES_OVERRIDE
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    scenes = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--samples" and i + 1 < len(args):
            SAMPLES_OVERRIDE = int(args[i + 1])
            i += 2
            continue
        if a == "--scale" and i + 1 < len(args):
            SCALE = float(args[i + 1])
            i += 2
            continue
        scenes.append(a)
        i += 1
    if not scenes or scenes == ["all"]:
        scenes = ["combat", "weapons", "boss", "training"]
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    t_all = time.time()
    for s in scenes:
        if s not in BUILDERS:
            print("unknown scene", s)
            failed.append(s)
            continue
        t0 = time.time()
        try:
            BUILDERS[s]()
            print(f"== DONE {s} in {time.time() - t0:.1f}s ==")
        except Exception:
            traceback.print_exc()
            failed.append(s)
    print(f"ALL DONE in {time.time() - t_all:.1f}s; failed={failed}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
