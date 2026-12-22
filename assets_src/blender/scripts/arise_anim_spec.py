"""Declarative animation specification shared by the Blender builders and the
GeckoLib/Bedrock-style JSON exporter.

Conventions
-----------
* Rotations are Blender pose-bone local Euler XYZ degrees around the rest-pose
  local axes.  For vertical +Z bones (root/body/head/jaw/tail) local X pitches
  forward (toward -Y), local Y yaws and local Z rolls.  For hanging -Z bones
  (arms/legs) +X swings backward (+Y), -X swings forward (-Y), and local Z
  abducts outward with the signs noted per arm.
* ``loc`` values are armature-space world offsets in blocks (X right, Y back,
  Z up) applied at the bone pivot.  The Blender builder converts them to bone
  local space; the JSON exporter converts them to Bedrock [x, y, z] with Y up.
* Cycles are sampled uniformly so Blender actions and JSON keys match 1:1 at
  30 fps.  ``t`` is normalized to [0, 1] over the full action.
"""
from __future__ import annotations

import math
from typing import Callable

FPS = 30

# ---------------------------------------------------------------------------
# Rig skeletons (name, head, tail, parent) in rig-local Z-up coordinates.
# ---------------------------------------------------------------------------
def _std_bones(with_dagger: bool = True, with_sword: bool = False):
    bones = [
        ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25), None),
        ("body", (0.0, 0.0, 0.75), (0.0, 0.0, 1.50), "root"),
        ("head", (0.0, 0.0, 1.50), (0.0, 0.0, 2.00), "body"),
        ("right_arm", (0.375, 0.0, 1.50), (0.375, 0.0, 0.75), "body"),
        ("left_arm", (-0.375, 0.0, 1.50), (-0.375, 0.0, 0.75), "body"),
        ("right_leg", (0.125, 0.0, 0.75), (0.125, 0.0, 0.0), "root"),
        ("left_leg", (-0.125, 0.0, 0.75), (-0.125, 0.0, 0.0), "root"),
    ]
    if with_dagger:
        bones.append(("dagger_pivot", (0.375, 0.0, 0.75), (0.375, 0.0, 1.0), "right_arm"))
    if with_sword:
        bones.append(("igris_sword", (0.375, 0.0, 0.75), (0.375, 0.0, 1.25), "right_arm"))
    return bones


RIGS: dict[str, dict] = {
    "jinwoo": {"bones": _std_bones(with_dagger=True, with_sword=False)},
    "igris": {"bones": _std_bones(with_dagger=False, with_sword=True)},
    "daily": {"bones": _std_bones(with_dagger=False, with_sword=False)},
    "kasaka": {
        "bones": [
            ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25), None),
            ("body", (0.0, 0.0, 0.35), (0.0, 0.0, 0.95), "root"),
            ("head", (0.0, 0.0, 1.0), (0.0, 0.0, 1.35), "body"),
            ("kasaka_jaw", (0.0, -0.26, 1.14), (0.0, -0.26, 1.38), "head"),
            ("kasaka_tail", (0.0, 0.35, 0.25), (0.0, 0.35, 0.65), "root"),
            ("right_leg", (0.62, -0.12, 0.38), (0.62, -0.12, 0.06), "root"),
            ("left_leg", (-0.62, -0.12, 0.38), (-0.62, -0.12, 0.06), "root"),
        ]
    },
}

for _rig in RIGS.values():
    _rig["bones"].sort(key=lambda b: {"root": 0, "body": 1, "head": 2, "dagger_pivot": 3, "igris_sword": 3,
                                      "kasaka_jaw": 3, "kasaka_tail": 3}.get(b[0], 2 if "arm" in b[0] else 1 if "leg" in b[0] else 4))


def rest_pivot(rig: str, bone: str) -> tuple[float, float, float]:
    for name, head, _tail, _parent in RIGS[rig]["bones"]:
        if name == bone:
            return head
    raise KeyError(f"{rig}:{bone}")


# ---------------------------------------------------------------------------
# Keyframe helpers
# ---------------------------------------------------------------------------

def _smooth(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def ov(base: dict, **kw) -> dict:
    d = dict(base)
    d.update(kw)
    return d


def _lerp_tuple(a, b, e):
    return tuple(a[i] + (b[i] - a[i]) * e for i in range(len(a)))


def keyed(t: float, keys: list[tuple]) -> tuple[dict, dict]:
    """Interpolate a list of (u, rot_dict, loc_dict?) keyframes smoothly."""
    if t <= keys[0][0]:
        k = keys[0]
        return dict(k[1]), dict(k[2]) if len(k) > 2 else {}
    if t >= keys[-1][0]:
        k = keys[-1]
        return dict(k[1]), dict(k[2]) if len(k) > 2 else {}
    for i in range(len(keys) - 1):
        u0, u1 = keys[i][0], keys[i + 1][0]
        if u0 <= t <= u1:
            a, b = keys[i], keys[i + 1]
            e = _smooth((t - u0) / (u1 - u0)) if u1 > u0 else 1.0
            ra, rb = a[1], b[1]
            la = a[2] if len(a) > 2 else {}
            lb = b[2] if len(b) > 2 else {}
            names = set(ra) | set(rb)
            zeros = (0.0, 0.0, 0.0)
            rot = {n: _lerp_tuple(ra.get(n, zeros), rb.get(n, zeros), e) for n in names}
            lnames = set(la) | set(lb)
            loc = {n: _lerp_tuple(la.get(n, zeros), lb.get(n, zeros), e) for n in lnames}
            return rot, loc
    k = keys[-1]
    return dict(k[1]), dict(k[2]) if len(k) > 2 else {}


def _cyc(t: float, phase: float = 0.0) -> tuple[float, float]:
    a = 2.0 * math.pi * t + phase
    return math.sin(a), math.cos(a)


# ===========================================================================
# JINWOO poses
# ===========================================================================
J_GUARD = {
    "root": (0.0, 0.0, 0.0),
    "body": (6.0, 0.0, 0.0),
    "head": (-4.0, 0.0, 0.0),
    "right_arm": (-52.0, 0.0, -14.0),
    "left_arm": (-42.0, 0.0, 16.0),
    "dagger_pivot": (18.0, 0.0, 0.0),
    "right_leg": (10.0, 0.0, -6.0),
    "left_leg": (-8.0, 0.0, 6.0),
}


def pose_jinwoo_idle(t: float):
    s, c = _cyc(t)
    s2, c2 = _cyc(t, 0.8)
    rot = ov(
        J_GUARD,
        root=(0.0, 0.0, 0.0),
        body=(6.0 + 1.5 * s, 2.0 * _cyc(t, 0.6)[0], 0.8 * s),
        head=(-4.0 + 1.0 * s, 2.5 * _cyc(t, 0.3)[0], 0.0),
        right_arm=(-52.0 + 3.0 * s, 0.0, -14.0 + 1.5 * s2),
        left_arm=(-42.0 + 3.0 * s2, 0.0, 16.0 - 1.0 * s2),
        dagger_pivot=(18.0 + 4.0 * s, 0.0, 0.0),
        right_leg=(10.0 + 0.0 * s, 0.0, -6.0),
        left_leg=(-8.0 + 0.0 * s, 0.0, 6.0),
    )
    loc = {"root": (0.0, 0.0, 0.012 * s)}
    return rot, loc


def pose_boss_combo_1(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.18, ov(G, body=(4.0, -24.0, 0.0), head=(-4.0, 20.0, 0.0),
                  right_arm=(35.0, 0.0, -58.0), left_arm=(-35.0, 0.0, 25.0),
                  dagger_pivot=(0.0, 0.0, -20.0), right_leg=(8.0, 0.0, -8.0), left_leg=(-12.0, 0.0, 8.0)),
         {"root": (0.0, 0.05, -0.03)}),
        (0.36, ov(G, body=(14.0, 26.0, 0.0), head=(-6.0, -14.0, 0.0),
                  right_arm=(-92.0, -10.0, 12.0), left_arm=(-20.0, 0.0, 30.0),
                  dagger_pivot=(5.0, 0.0, 0.0), right_leg=(16.0, 0.0, -6.0), left_leg=(-20.0, 0.0, 6.0)),
         {"root": (0.0, -0.20, -0.05)}),
        (0.52, ov(G, body=(10.0, 18.0, 0.0), head=(-4.0, -10.0, 0.0),
                  right_arm=(-40.0, 0.0, 30.0), left_arm=(25.0, 0.0, 60.0),
                  dagger_pivot=(20.0, 0.0, 0.0), right_leg=(12.0, 0.0, -6.0), left_leg=(-12.0, 0.0, 6.0)),
         {"root": (0.0, -0.15, -0.03)}),
        (0.70, ov(G, body=(14.0, -28.0, 0.0), head=(-6.0, 16.0, 0.0),
                  right_arm=(-25.0, 0.0, 32.0), left_arm=(-95.0, 10.0, -10.0),
                  dagger_pivot=(5.0, 0.0, 0.0), right_leg=(16.0, 0.0, -6.0), left_leg=(-20.0, 0.0, 6.0)),
         {"root": (0.0, -0.30, -0.05)}),
        (1.00, G, {"root": (0.0, 0.0, 0.0)}),
    ]
    return keyed(t, keys)


def pose_boss_combo_2(t: float):
    G = J_GUARD
    G360 = ov(G, root=(0.0, 360.0, 0.0))
    keys = [
        (0.00, G, {"root": (0.0, 0.0, 0.0)}),
        (0.16, ov(G, body=(22.0, 0.0, 0.0), head=(-10.0, 0.0, 0.0),
                  right_arm=(-30.0, 0.0, 25.0), left_arm=(-30.0, 0.0, -25.0),
                  dagger_pivot=(20.0, 0.0, 0.0), right_leg=(16.0, 0.0, -6.0), left_leg=(-16.0, 0.0, 6.0)),
         {"root": (0.0, 0.05, -0.10)}),
        (0.30, ov(G, root=(0.0, 90.0, 0.0), body=(10.0, 20.0, 0.0), head=(-4.0, -20.0, 0.0),
                  right_arm=(-15.0, 0.0, -82.0), left_arm=(-15.0, 0.0, 82.0), dagger_pivot=(0.0, 0.0, 0.0)),
         {"root": (0.0, 0.0, 0.02)}),
        (0.45, ov(G, root=(0.0, 210.0, 0.0), body=(8.0, 0.0, 0.0), head=(-6.0, 0.0, 0.0),
                  right_arm=(-25.0, 0.0, -85.0), left_arm=(-25.0, 0.0, 85.0), dagger_pivot=(0.0, 0.0, 0.0)),
         {"root": (0.0, 0.0, 0.12)}),
        (0.58, ov(G, root=(0.0, 320.0, 0.0), body=(4.0, -15.0, 0.0), head=(-6.0, 12.0, 0.0),
                  right_arm=(-85.0, 0.0, -40.0), left_arm=(-60.0, 0.0, 45.0), dagger_pivot=(5.0, 0.0, 0.0)),
         {"root": (0.0, 0.0, 0.06)}),
        (0.72, ov(G, root=(0.0, 360.0, 0.0), body=(-12.0, 0.0, 0.0), head=(-8.0, 0.0, 0.0),
                  right_arm=(-158.0, 0.0, -18.0), left_arm=(-155.0, 0.0, 18.0),
                  dagger_pivot=(10.0, 0.0, 0.0), right_leg=(12.0, 0.0, -6.0), left_leg=(-10.0, 0.0, 6.0)),
         {"root": (0.0, 0.05, 0.10)}),
        (0.86, ov(G, root=(0.0, 360.0, 0.0), body=(38.0, 0.0, 0.0), head=(-18.0, 0.0, 0.0),
                  right_arm=(-48.0, 0.0, -10.0), left_arm=(-48.0, 0.0, 10.0),
                  dagger_pivot=(15.0, 0.0, 0.0), right_leg=(18.0, 0.0, -6.0), left_leg=(-22.0, 0.0, 6.0)),
         {"root": (0.0, -0.40, -0.14)}),
        (1.00, G360, {"root": (0.0, 0.0, 0.0)}),
    ]
    return keyed(t, keys)


def pose_lunge_stab(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.20, ov(G, body=(16.0, 18.0, 0.0), head=(-8.0, -10.0, 0.0),
                  right_arm=(25.0, 0.0, -20.0), dagger_pivot=(30.0, 0.0, 0.0),
                  left_arm=(-35.0, 0.0, 35.0), right_leg=(14.0, 0.0, -6.0), left_leg=(-14.0, 0.0, 6.0)),
         {"root": (0.0, 0.10, -0.10)}),
        (0.45, ov(G, root=(12.0, 0.0, 0.0), body=(32.0, -12.0, 0.0), head=(-22.0, 8.0, 0.0),
                  right_arm=(-88.0, 0.0, 4.0), dagger_pivot=(2.0, 0.0, 0.0),
                  left_arm=(35.0, 0.0, 45.0), right_leg=(28.0, 0.0, -6.0), left_leg=(-34.0, 0.0, 6.0)),
         {"root": (0.0, -0.95, 0.05)}),
        (0.62, ov(G, root=(10.0, 0.0, 0.0), body=(30.0, -16.0, 0.0), head=(-20.0, 10.0, 0.0),
                  right_arm=(-82.0, 0.0, -4.0), dagger_pivot=(0.0, 0.0, 0.0),
                  left_arm=(36.0, 0.0, 46.0), right_leg=(26.0, 0.0, -6.0), left_leg=(-32.0, 0.0, 6.0)),
         {"root": (0.0, -1.05, 0.04)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_dodge_roll(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.22, ov(G, body=(40.0, 0.0, 0.0), head=(-25.0, 0.0, 0.0),
                  right_arm=(-70.0, 0.0, 20.0), left_arm=(-65.0, 0.0, -20.0),
                  dagger_pivot=(20.0, 0.0, 0.0), right_leg=(-25.0, 0.0, -8.0), left_leg=(-25.0, 0.0, 8.0)),
         {"root": (0.0, 0.05, -0.25)}),
        (0.48, ov(G, root=(25.0, 25.0, -35.0), body=(55.0, 20.0, 0.0), head=(-30.0, -10.0, 0.0),
                  right_arm=(-95.0, 0.0, 10.0), left_arm=(-85.0, 0.0, -10.0),
                  dagger_pivot=(20.0, 0.0, 0.0), right_leg=(-45.0, 0.0, -6.0), left_leg=(-45.0, 0.0, 6.0)),
         {"root": (0.75, 0.35, 0.02)}),
        (0.72, ov(G, root=(5.0, 10.0, -8.0), body=(22.0, 8.0, 0.0), head=(-10.0, -4.0, 0.0),
                  right_arm=(-60.0, 0.0, -5.0), left_arm=(-50.0, 0.0, 8.0),
                  right_leg=(4.0, 0.0, -6.0), left_leg=(-8.0, 0.0, 6.0)),
         {"root": (0.45, 0.20, 0.0)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_stagger_recovery(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.18, ov(G, root=(-10.0, 0.0, 0.0), body=(-22.0, 8.0, 0.0), head=(-24.0, 10.0, 0.0),
                  right_arm=(-15.0, 0.0, -62.0), left_arm=(-10.0, 0.0, 68.0),
                  dagger_pivot=(-20.0, 0.0, 0.0), right_leg=(-15.0, 0.0, -10.0), left_leg=(10.0, 0.0, 10.0)),
         {"root": (0.0, 0.28, 0.02)}),
        (0.42, ov(G, body=(34.0, -6.0, 0.0), head=(12.0, 0.0, 0.0),
                  right_arm=(-25.0, 0.0, -15.0), left_arm=(-15.0, 0.0, 20.0),
                  dagger_pivot=(25.0, 0.0, 0.0), right_leg=(15.0, 0.0, -8.0), left_leg=(-15.0, 0.0, 8.0)),
         {"root": (0.0, 0.38, -0.14)}),
        (0.68, ov(G, body=(14.0, 0.0, 0.0), head=(-4.0, 0.0, 0.0),
                  right_arm=(-44.0, 0.0, -16.0), left_arm=(-34.0, 0.0, 18.0),
                  right_leg=(12.0, 0.0, -6.0), left_leg=(-10.0, 0.0, 6.0)),
         {"root": (0.0, 0.12, -0.03)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_arise_command(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.22, ov(G, body=(-10.0, 0.0, 0.0), head=(-14.0, 0.0, 0.0),
                  right_arm=(-162.0, 0.0, -15.0), left_arm=(-10.0, 0.0, 72.0),
                  dagger_pivot=(5.0, 0.0, 0.0), right_leg=(6.0, 0.0, -8.0), left_leg=(-4.0, 0.0, 8.0)),
         {"root": (0.0, 0.0, 0.06)}),
        (0.50, ov(G, body=(-14.0, 0.0, 0.0), head=(-18.0, 0.0, 0.0),
                  right_arm=(-170.0, 0.0, -22.0), left_arm=(-18.0, 0.0, 82.0),
                  dagger_pivot=(-10.0, 0.0, 0.0), right_leg=(6.0, 0.0, -8.0), left_leg=(-4.0, 0.0, 8.0)),
         {"root": (0.0, 0.0, 0.10)}),
        (0.68, ov(G, body=(16.0, 0.0, 0.0), head=(-8.0, 0.0, 0.0),
                  right_arm=(-36.0, 0.0, -78.0), left_arm=(-28.0, 0.0, 84.0),
                  dagger_pivot=(25.0, 0.0, 0.0), right_leg=(14.0, 0.0, -8.0), left_leg=(-14.0, 0.0, 8.0)),
         {"root": (0.0, 0.0, -0.06)}),
        (0.82, ov(G, body=(20.0, 0.0, 0.0), head=(-4.0, 0.0, 0.0),
                  right_arm=(-42.0, 0.0, -36.0), left_arm=(-30.0, 0.0, 42.0)),
         {"root": (0.0, 0.0, -0.04)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_jinwoo_heavy_stab(t: float):
    G = J_GUARD
    keys = [
        (0.00, G, {}),
        (0.20, ov(G, body=(16.0, 22.0, 0.0), head=(-8.0, -12.0, 0.0),
                  right_arm=(28.0, 0.0, -18.0), dagger_pivot=(35.0, 0.0, 0.0),
                  left_arm=(-38.0, 0.0, 36.0), right_leg=(14.0, 0.0, -6.0), left_leg=(-14.0, 0.0, 6.0)),
         {"root": (0.0, 0.12, -0.12)}),
        (0.50, ov(G, root=(10.0, 0.0, 0.0), body=(34.0, -14.0, 0.0), head=(-24.0, 8.0, 0.0),
                  right_arm=(-91.0, 0.0, 2.0), dagger_pivot=(2.0, 0.0, 0.0),
                  left_arm=(38.0, 0.0, 50.0), right_leg=(30.0, 0.0, -6.0), left_leg=(-38.0, 0.0, 6.0)),
         {"root": (0.0, -1.35, 0.06)}),
        (0.64, ov(G, root=(8.0, 0.0, 0.0), body=(32.0, -16.0, 0.0), head=(-22.0, 10.0, 0.0),
                  right_arm=(-85.0, 0.0, -2.0), dagger_pivot=(0.0, 0.0, 0.0),
                  left_arm=(38.0, 0.0, 50.0), right_leg=(28.0, 0.0, -6.0), left_leg=(-36.0, 0.0, 6.0)),
         {"root": (0.0, -1.42, 0.05)}),
        (0.82, ov(G, body=(20.0, 0.0, 0.0), head=(-10.0, 0.0, 0.0),
                  right_arm=(-55.0, 0.0, -10.0), left_arm=(-40.0, 0.0, 20.0)),
         {"root": (0.0, -0.45, -0.04)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_jinwoo_boss_finisher(t: float):
    G = J_GUARD
    G360 = ov(G, root=(0.0, 360.0, 0.0))
    keys = [
        (0.00, G, {}),
        (0.18, ov(G, body=(28.0, 0.0, 0.0), head=(-12.0, 0.0, 0.0),
                  right_arm=(25.0, 0.0, -45.0), left_arm=(25.0, 0.0, 45.0),
                  dagger_pivot=(25.0, 0.0, 0.0), right_leg=(18.0, 0.0, -6.0), left_leg=(-18.0, 0.0, 6.0)),
         {"root": (0.0, 0.05, -0.18)}),
        (0.42, ov(G, root=(0.0, 120.0, 0.0), body=(-15.0, 15.0, 0.0), head=(-10.0, -10.0, 0.0),
                  right_arm=(-150.0, 0.0, -30.0), left_arm=(-150.0, 0.0, 30.0),
                  dagger_pivot=(15.0, 0.0, 0.0), right_leg=(-35.0, 0.0, -8.0), left_leg=(-35.0, 0.0, 8.0)),
         {"root": (0.0, -0.25, 0.55)}),
        (0.60, ov(G, root=(0.0, 260.0, 0.0), body=(-20.0, 0.0, 0.0), head=(-12.0, 0.0, 0.0),
                  right_arm=(-170.0, 0.0, -18.0), left_arm=(-170.0, 0.0, 18.0),
                  dagger_pivot=(10.0, 0.0, 0.0), right_leg=(-45.0, 0.0, -8.0), left_leg=(-45.0, 0.0, 8.0)),
         {"root": (0.0, -0.55, 0.78)}),
        (0.78, ov(G, root=(0.0, 360.0, 0.0), body=(40.0, 0.0, 0.0), head=(-24.0, 0.0, 0.0),
                  right_arm=(-48.0, 0.0, -8.0), left_arm=(-48.0, 0.0, 8.0),
                  dagger_pivot=(10.0, 0.0, 0.0), right_leg=(24.0, 0.0, -6.0), left_leg=(-30.0, 0.0, 6.0)),
         {"root": (0.0, -0.95, -0.10)}),
        (0.88, ov(G, root=(0.0, 360.0, 0.0), body=(36.0, 0.0, 0.0), head=(-20.0, 0.0, 0.0),
                  right_arm=(-50.0, 0.0, -8.0), left_arm=(-50.0, 0.0, 8.0),
                  dagger_pivot=(10.0, 0.0, 0.0), right_leg=(22.0, 0.0, -6.0), left_leg=(-28.0, 0.0, 6.0)),
         {"root": (0.0, -0.92, -0.08)}),
        (1.00, G360, {"root": (0.0, 0.0, 0.0)}),
    ]
    return keyed(t, keys)


# ===========================================================================
# DAILY TRAINING poses (rig bone set has no dagger_pivot)
# ===========================================================================
J_DAILY_BASE = {k: v for k, v in J_GUARD.items() if k != "dagger_pivot"}


def pose_daily_run_cycle(t: float):
    s, _c = _cyc(t)
    s2, c2 = _cyc(t, 0.0)
    s4, c4 = _cyc(2.0 * t)  # 2 cycles per loop -> sin(4πt), cos(4πt)
    bob = 0.06 * (s * s)
    rot = {
        "root": (0.0, 3.0 * s, 0.0),
        "body": (9.0 + 2.0 * c4, -6.0 * s, 1.5 * s),
        "head": (-6.0 - 1.0 * c4, 4.0 * s, 0.0),
        "right_arm": (36.0 * s, 0.0, -7.0),
        "left_arm": (-36.0 * s, 0.0, 7.0),
        "right_leg": (-36.0 * s, 0.0, -3.0),
        "left_leg": (36.0 * s, 0.0, 3.0),
    }
    loc = {"root": (0.0, 0.0, bob)}
    return rot, loc


def pose_daily_pushup_cycle(t: float):
    lift = 0.5 - 0.5 * math.cos(2.0 * math.pi * t)  # 0 = top plank, 1 = lowered
    theta_deg = 60.0 + 5.0 * lift
    theta = math.radians(theta_deg)
    cos_beta = max(-1.0, min(1.0, 2.0 * math.cos(theta)))
    beta_deg = math.degrees(math.acos(cos_beta))
    arm_local = -(theta_deg + beta_deg)
    rot = {
        "root": (theta_deg, 0.0, 0.0),
        "body": (0.0, 0.0, 0.0),
        "head": (-18.0 - 4.0 * lift, 0.0, 0.0),
        "right_arm": (arm_local, 0.0, -4.0),
        "left_arm": (arm_local, 0.0, 4.0),
        "right_leg": (0.0, 0.0, 3.0),
        "left_leg": (0.0, 0.0, -3.0),
    }
    return rot, {}


def pose_daily_situp_cycle(t: float):
    curl = 0.5 - 0.5 * math.cos(2.0 * math.pi * t)  # 0 = lying, 1 = top crunch
    body_rx = -85.0 + 110.0 * curl
    head_rx = 12.0 - 8.0 * curl
    arm_phi = 175.0 - 20.0 * curl
    rot = {
        "root": (0.0, 0.0, 0.0),
        "body": (body_rx, 0.0, 0.0),
        "head": (head_rx, 0.0, 0.0),
        "right_arm": (arm_phi, 0.0, -8.0),
        "left_arm": (arm_phi, 0.0, 8.0),
        "right_leg": (-80.0, 0.0, -4.0),
        "left_leg": (-80.0, 0.0, 4.0),
    }
    loc = {"root": (0.0, 0.0, -0.62)}
    return rot, loc


# ===========================================================================
# IGRIS poses
# ===========================================================================
I_GUARD = {
    "root": (0.0, 0.0, 0.0),
    "body": (8.0, 0.0, 0.0),
    "head": (-6.0, 0.0, 0.0),
    "right_arm": (-66.0, 0.0, -12.0),
    "igris_sword": (10.0, 0.0, 0.0),
    "left_arm": (-42.0, 0.0, 26.0),
    "right_leg": (10.0, 0.0, -8.0),
    "left_leg": (-6.0, 0.0, 8.0),
}


def pose_igris_overhead_cleave(t: float):
    G = I_GUARD
    keys = [
        (0.00, G, {}),
        (0.30, ov(G, body=(-10.0, 8.0, 0.0), head=(-10.0, -6.0, 0.0),
                  right_arm=(-155.0, 0.0, -8.0), igris_sword=(15.0, 0.0, 0.0),
                  left_arm=(-24.0, 0.0, 36.0), right_leg=(8.0, 0.0, -8.0), left_leg=(-6.0, 0.0, 8.0)),
         {"root": (0.0, 0.12, 0.05)}),
        (0.55, ov(G, body=(24.0, -10.0, 0.0), head=(-22.0, 6.0, 0.0),
                  right_arm=(-74.0, 0.0, 4.0), igris_sword=(-3.0, 0.0, 0.0),
                  left_arm=(22.0, 0.0, 42.0), right_leg=(20.0, 0.0, -8.0), left_leg=(-26.0, 0.0, 8.0)),
         {"root": (0.0, -0.30, -0.04)}),
        (0.68, ov(G, body=(22.0, -8.0, 0.0), head=(-20.0, 5.0, 0.0),
                  right_arm=(-72.0, 0.0, 5.0), igris_sword=(-3.0, 0.0, 0.0),
                  left_arm=(18.0, 0.0, 42.0), right_leg=(18.0, 0.0, -8.0), left_leg=(-24.0, 0.0, 8.0)),
         {"root": (0.0, -0.28, -0.03)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_igris_sweeping_slash(t: float):
    G = I_GUARD
    keys = [
        (0.00, G, {}),
        (0.25, ov(G, body=(8.0, -38.0, 0.0), head=(-6.0, 26.0, 0.0),
                  right_arm=(-90.0, 0.0, -70.0), igris_sword=(15.0, 0.0, 0.0),
                  left_arm=(-40.0, 0.0, 35.0), right_leg=(10.0, 0.0, -8.0), left_leg=(-6.0, 0.0, 8.0)),
         {"root": (0.0, 0.08, -0.03)}),
        (0.55, ov(G, body=(14.0, 42.0, 0.0), head=(-8.0, -25.0, 0.0),
                  right_arm=(-85.0, 0.0, 55.0), igris_sword=(20.0, 0.0, 0.0),
                  left_arm=(15.0, 0.0, 30.0), right_leg=(10.0, 0.0, -10.0), left_leg=(-15.0, 0.0, 10.0)),
         {"root": (0.0, -0.15, -0.05)}),
        (0.70, ov(G, body=(12.0, 30.0, 0.0), head=(-8.0, -18.0, 0.0),
                  right_arm=(-80.0, 0.0, 70.0), igris_sword=(20.0, 0.0, 0.0),
                  left_arm=(10.0, 0.0, 30.0), right_leg=(10.0, 0.0, -8.0), left_leg=(-12.0, 0.0, 8.0)),
         {"root": (0.0, -0.12, -0.04)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_igris_dash_thrust(t: float):
    G = I_GUARD
    keys = [
        (0.00, G, {}),
        (0.20, ov(G, body=(18.0, 20.0, 0.0), head=(-10.0, -12.0, 0.0),
                  right_arm=(-30.0, 0.0, -10.0), igris_sword=(30.0, 0.0, 0.0),
                  left_arm=(-50.0, 0.0, 35.0), right_leg=(14.0, 0.0, -8.0), left_leg=(-14.0, 0.0, 8.0)),
         {"root": (0.0, 0.12, -0.08)}),
        (0.45, ov(G, body=(22.0, -10.0, 0.0), head=(-18.0, 5.0, 0.0),
                  right_arm=(-92.0, 0.0, 4.0), igris_sword=(-20.0, 0.0, 0.0),
                  left_arm=(28.0, 0.0, 42.0), right_leg=(25.0, 0.0, -8.0), left_leg=(-30.0, 0.0, 8.0)),
         {"root": (0.0, -1.00, 0.0)}),
        (0.60, ov(G, body=(20.0, -8.0, 0.0), head=(-16.0, 4.0, 0.0),
                  right_arm=(-90.0, 0.0, 4.0), igris_sword=(-20.0, 0.0, 0.0),
                  left_arm=(26.0, 0.0, 42.0), right_leg=(24.0, 0.0, -8.0), left_leg=(-28.0, 0.0, 8.0)),
         {"root": (0.0, -1.05, 0.0)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_igris_kneel_defeat(t: float):
    G = I_GUARD
    KNEEL = ov(G, body=(30.0, 8.0, 0.0), head=(25.0, -4.0, 0.0),
               right_arm=(-75.0, 0.0, -8.0), igris_sword=(-30.0, 0.0, 0.0),
               left_arm=(10.0, 0.0, 18.0), right_leg=(70.0, 0.0, -8.0), left_leg=(72.0, 0.0, 8.0))
    KNEEL2 = ov(G, body=(36.0, 6.0, 0.0), head=(28.0, -4.0, 0.0),
                right_arm=(-72.0, 0.0, -6.0), igris_sword=(-32.0, 0.0, 0.0),
                left_arm=(8.0, 0.0, 16.0), right_leg=(72.0, 0.0, -8.0), left_leg=(74.0, 0.0, 8.0))
    keys = [
        (0.00, G, {}),
        (0.22, ov(G, body=(-14.0, 10.0, 0.0), head=(-15.0, 0.0, 0.0),
                  right_arm=(-130.0, 0.0, -30.0), igris_sword=(15.0, 0.0, 0.0),
                  left_arm=(-10.0, 0.0, 60.0), right_leg=(8.0, 0.0, -8.0), left_leg=(-4.0, 0.0, 8.0)),
         {"root": (0.0, 0.18, 0.02)}),
        (0.55, KNEEL, {"root": (0.0, 0.10, -0.36)}),
        (0.75, KNEEL2, {"root": (0.0, 0.10, -0.38)}),
        (1.00, KNEEL2, {"root": (0.0, 0.10, -0.38)}),
    ]
    return keyed(t, keys)


# ===========================================================================
# KASAKA poses
# ===========================================================================
K_GUARD = {
    "root": (0.0, 0.0, 0.0),
    "body": (0.0, 0.0, 0.0),
    "head": (0.0, 0.0, 0.0),
    "kasaka_jaw": (4.0, 0.0, 0.0),
    "kasaka_tail": (-10.0, 0.0, 0.0),
    "right_leg": (0.0, 0.0, 0.0),
    "left_leg": (0.0, 0.0, 0.0),
}


def pose_kasaka_coil_telegraph(t: float):
    G = K_GUARD
    keys = [
        (0.00, G, {}),
        (0.35, ov(G, body=(-20.0, 15.0, 0.0), head=(-22.0, 25.0, 0.0),
                  kasaka_jaw=(38.0, 0.0, 0.0), kasaka_tail=(35.0, 0.0, -25.0),
                  right_leg=(-8.0, 0.0, 0.0), left_leg=(-8.0, 0.0, 0.0)),
         {"root": (0.0, 0.08, 0.11)}),
        (0.55, ov(G, body=(-16.0, 12.0, 0.0), head=(-20.0, 22.0, 0.0),
                  kasaka_jaw=(34.0, 0.0, 0.0), kasaka_tail=(30.0, 0.0, -22.0),
                  right_leg=(-6.0, 0.0, 0.0), left_leg=(-6.0, 0.0, 0.0)),
         {"root": (0.0, 0.06, 0.08)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_kasaka_lunge_bite(t: float):
    G = K_GUARD
    keys = [
        (0.00, G, {}),
        (0.25, ov(G, body=(-22.0, 0.0, 0.0), head=(-18.0, 0.0, 0.0),
                  kasaka_jaw=(42.0, 0.0, 0.0), kasaka_tail=(30.0, 0.0, 0.0),
                  right_leg=(-8.0, 0.0, 0.0), left_leg=(-8.0, 0.0, 0.0)),
         {"root": (0.0, 0.20, 0.08)}),
        (0.42, ov(G, body=(-8.0, 0.0, 0.0), head=(-10.0, 0.0, 0.0),
                  kasaka_jaw=(46.0, 0.0, 0.0), kasaka_tail=(20.0, 0.0, 0.0)),
         {"root": (0.0, -0.10, 0.12)}),
        (0.52, ov(G, body=(52.0, 0.0, 0.0), head=(22.0, 0.0, 0.0),
                  kasaka_jaw=(-2.0, 0.0, 0.0), kasaka_tail=(-25.0, 0.0, 0.0)),
         {"root": (0.0, -0.85, 0.02)}),
        (0.64, ov(G, body=(45.0, 0.0, 0.0), head=(15.0, 0.0, 0.0),
                  kasaka_jaw=(-2.0, 0.0, 0.0), kasaka_tail=(-18.0, 0.0, 0.0)),
         {"root": (0.0, -0.80, 0.02)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_kasaka_tail_whip(t: float):
    G = K_GUARD
    keys = [
        (0.00, G, {}),
        (0.25, ov(G, body=(4.0, -18.0, 0.0), head=(-2.0, -25.0, 0.0),
                  kasaka_jaw=(10.0, 0.0, 0.0), kasaka_tail=(-25.0, 0.0, 45.0)),
         {"root": (0.0, 0.05, 0.03)}),
        (0.48, ov(G, body=(10.0, 25.0, 0.0), head=(6.0, 30.0, 0.0),
                  kasaka_jaw=(25.0, 0.0, 0.0), kasaka_tail=(-15.0, 0.0, -65.0)),
         {"root": (0.25, -0.10, 0.05)}),
        (0.64, ov(G, body=(8.0, 18.0, 0.0), head=(4.0, 20.0, 0.0),
                  kasaka_jaw=(15.0, 0.0, 0.0), kasaka_tail=(-10.0, 0.0, -45.0)),
         {"root": (0.20, -0.06, 0.03)}),
        (1.00, G, {}),
    ]
    return keyed(t, keys)


def pose_kasaka_collapse(t: float):
    G = K_GUARD
    COLLAPSED = ov(G, body=(76.0, 0.0, 18.0), head=(34.0, 0.0, 12.0),
                   kasaka_jaw=(16.0, 0.0, 0.0), kasaka_tail=(55.0, 0.0, 35.0),
                   right_leg=(-28.0, 0.0, -14.0), left_leg=(-18.0, 0.0, 18.0))
    COLLAPSED2 = ov(G, body=(80.0, 0.0, 20.0), head=(38.0, 0.0, 14.0),
                    kasaka_jaw=(14.0, 0.0, 0.0), kasaka_tail=(58.0, 0.0, 38.0),
                    right_leg=(-30.0, 0.0, -16.0), left_leg=(-20.0, 0.0, 20.0))
    keys = [
        (0.00, G, {}),
        (0.25, ov(G, body=(-18.0, 0.0, 12.0), head=(-20.0, 0.0, -10.0),
                  kasaka_jaw=(35.0, 0.0, 0.0), kasaka_tail=(40.0, 0.0, 20.0),
                  right_leg=(-15.0, 0.0, -6.0), left_leg=(-15.0, 0.0, 6.0)),
         {"root": (0.10, 0.15, 0.05)}),
        (0.55, ov(G, body=(60.0, 0.0, 22.0), head=(30.0, 0.0, 12.0),
                  kasaka_jaw=(22.0, 0.0, 0.0), kasaka_tail=(62.0, 0.0, 40.0),
                  right_leg=(-30.0, 0.0, -15.0), left_leg=(-20.0, 0.0, 18.0)),
         {"root": (0.25, -0.10, -0.10)}),
        (0.78, COLLAPSED, {"root": (0.28, -0.12, -0.12)}),
        (1.00, COLLAPSED2, {"root": (0.28, -0.12, -0.12)}),
    ]
    return keyed(t, keys)


# ===========================================================================
# Action registry
# ===========================================================================
ACTIONS: dict[str, dict] = {
    # ---- boss fight Jinwoo set ----
    "boss_combo_1": {"rig": "jinwoo", "duration": 0.8, "loop": False, "fn": pose_boss_combo_1},
    "boss_combo_2": {"rig": "jinwoo", "duration": 1.0, "loop": False, "fn": pose_boss_combo_2},
    "lunge_stab": {"rig": "jinwoo", "duration": 0.7333, "loop": False, "fn": pose_lunge_stab},
    "dodge_roll": {"rig": "jinwoo", "duration": 0.5333, "loop": False, "fn": pose_dodge_roll},
    "stagger_recovery": {"rig": "jinwoo", "duration": 0.6667, "loop": False, "fn": pose_stagger_recovery},
    "arise_command_stance": {"rig": "jinwoo", "duration": 0.9333, "loop": False, "fn": pose_arise_command},
    # ---- Igris set ----
    "igris_overhead_cleave": {"rig": "igris", "duration": 1.2, "loop": False, "fn": pose_igris_overhead_cleave},
    "igris_sweeping_slash": {"rig": "igris", "duration": 0.8667, "loop": False, "fn": pose_igris_sweeping_slash},
    "igris_dash_thrust": {"rig": "igris", "duration": 0.6667, "loop": False, "fn": pose_igris_dash_thrust},
    "igris_kneel_defeat": {"rig": "igris", "duration": 1.0, "loop": False, "fn": pose_igris_kneel_defeat},
    # ---- Kasaka set ----
    "kasaka_coil_telegraph": {"rig": "kasaka", "duration": 0.7333, "loop": False, "fn": pose_kasaka_coil_telegraph},
    "kasaka_lunge_bite": {"rig": "kasaka", "duration": 0.6, "loop": False, "fn": pose_kasaka_lunge_bite},
    "kasaka_tail_whip": {"rig": "kasaka", "duration": 0.6667, "loop": False, "fn": pose_kasaka_tail_whip},
    "kasaka_collapse": {"rig": "kasaka", "duration": 0.8, "loop": False, "fn": pose_kasaka_collapse},
    # ---- daily training set ----
    "daily_run_cycle": {"rig": "daily", "duration": 1.0, "loop": True, "fn": pose_daily_run_cycle},
    "daily_pushup_cycle": {"rig": "daily", "duration": 0.8, "loop": True, "fn": pose_daily_pushup_cycle},
    "daily_situp_cycle": {"rig": "daily", "duration": 0.8, "loop": True, "fn": pose_daily_situp_cycle},
    # ---- combat rig set ----
    "jinwoo_idle": {"rig": "jinwoo", "duration": 1.0, "loop": True, "fn": pose_jinwoo_idle},
    "jinwoo_dagger_slash_1": {"rig": "jinwoo", "duration": 0.8, "loop": False, "fn": pose_boss_combo_1},
    "jinwoo_dagger_slash_2": {"rig": "jinwoo", "duration": 1.0, "loop": False, "fn": pose_boss_combo_2},
    "jinwoo_heavy_stab": {"rig": "jinwoo", "duration": 1.0, "loop": False, "fn": pose_jinwoo_heavy_stab},
    "jinwoo_guard_dodge": {"rig": "jinwoo", "duration": 0.6, "loop": False, "fn": pose_dodge_roll},
    "jinwoo_boss_finisher": {"rig": "jinwoo", "duration": 1.3, "loop": False, "fn": pose_jinwoo_boss_finisher},
    "jinwoo_arise_command": {"rig": "jinwoo", "duration": 0.9333, "loop": False, "fn": pose_arise_command},
}

SCENE_EXPORTS = {
    "combat_rig": [
        "jinwoo_idle", "jinwoo_dagger_slash_1", "jinwoo_dagger_slash_2", "jinwoo_heavy_stab",
        "jinwoo_guard_dodge", "jinwoo_boss_finisher", "jinwoo_arise_command",
    ],
    "boss_fights": [
        "boss_combo_1", "boss_combo_2", "lunge_stab", "dodge_roll", "stagger_recovery",
        "arise_command_stance",
        "igris_overhead_cleave", "igris_sweeping_slash", "igris_dash_thrust", "igris_kneel_defeat",
        "kasaka_coil_telegraph", "kasaka_lunge_bite", "kasaka_tail_whip", "kasaka_collapse",
    ],
    "daily_training": ["daily_run_cycle", "daily_pushup_cycle", "daily_situp_cycle"],
}

JSON_TAGS = {
    "boss_fights.animation.json": ("boss_fights", SCENE_EXPORTS["boss_fights"]),
    "daily_training.animation.json": ("daily_training", SCENE_EXPORTS["daily_training"]),
    "jinwoo_combat_rig.animation.json": ("jinwoo_combat_rig", SCENE_EXPORTS["combat_rig"]),
}


def sample_action(name: str, t: float) -> tuple[dict, dict]:
    spec = ACTIONS[name]
    rot, loc = spec["fn"](max(0.0, min(1.0, t)))
    rig = spec["rig"]
    bone_names = [b[0] for b in RIGS[rig]["bones"]]
    # In the boss fight Jinwoo actions share the 'jinwoo' rig.  In the daily
    # training rig there is no dagger_pivot; make sure every name maps cleanly.
    rot = {k: tuple(float(x) for x in v) for k, v in rot.items() if k in bone_names}
    loc = {k: tuple(float(x) for x in v) for k, v in loc.items() if k in bone_names}
    return rot, loc


def action_frame_count(name: str) -> int:
    return max(2, int(round(ACTIONS[name]["duration"] * FPS)))


def check_pose_bones_in_rig() -> list[str]:
    problems = []
    for name, spec in ACTIONS.items():
        rig_bones = {b[0] for b in RIGS[spec["rig"]]["bones"]}
        for k in spec["fn"](0.37)[0]:
            if k not in rig_bones:
                problems.append(f"{name}: rotation bone {k} not in rig {spec['rig']}")
        for k in spec["fn"](0.37)[1]:
            if k not in rig_bones:
                problems.append(f"{name}: loc bone {k} not in rig {spec['rig']}")
    return problems


if __name__ == "__main__":
    probs = check_pose_bones_in_rig()
    print("bone problems:", probs)
    for n, s in ACTIONS.items():
        r, l = sample_action(n, 0.5)
        print(f"{n:26s} rig={s['rig']:6s} dur={s['duration']:.4f} frames={action_frame_count(n):2d} bones={sorted(r)} loc={ {k: tuple(round(x,3) for x in v) for k,v in l.items()} }")
