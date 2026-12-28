"""Compose previews/final_pass_preview.png from the rendered previews and the
hand-authored pixel-art textures.

Plain Python + Pillow (run with the system Python, NOT Blender):

    python assets_src/blender/scripts/compose_preview_board.py

Inputs:
    previews/*.png, previews/shots/*.png     (render_previews.py, Blender EEVEE)
    baked_textures/tex_*.png                 (generate_pixel_textures.py)
    ../../src/main/resources/assets/allinonemod/textures/{entity,item}/*.png
    ../jinwoo_palette.json                   (palette / atlas swatches)
Output:
    previews/final_pass_preview.png          (2400 px wide showcase board)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
PREVIEWS = BLENDER_DIR / "previews"
SHOTS = PREVIEWS / "shots"
BAKED = BLENDER_DIR / "baked_textures"
ROOT = HERE.parents[2]
ASSETS = ROOT / "src" / "main" / "resources" / "assets" / "allinonemod" / "textures"
PALETTE_JSON = BLENDER_DIR / "jinwoo_palette.json"
OUT = PREVIEWS / "final_pass_preview.png"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import arise_atlas_layout as atlas_layout  # noqa: E402

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
W = 2400
M = 44
CW = W - 2 * M
GAP = 20

BG = (7, 8, 13)
PANEL = (15, 18, 29)
PANEL2 = (20, 24, 39)
BORDER = (40, 47, 72)
BORDER_HI = (62, 74, 112)
TEXT = (232, 237, 248)
MUTED = (144, 156, 186)
DIM = (98, 109, 138)
CYAN = (0, 217, 255)
CYAN_SOFT = (79, 227, 255)
VIOLET = (155, 92, 255)
VIOLET_DEEP = (123, 44, 255)
CRIMSON = (192, 50, 50)
GOLD = (255, 176, 58)

FONT_DIR = Path(r"C:\Windows\Fonts")


def _font(*names, fallback_size=18):
    for name in names:
        p = FONT_DIR / name
        if p.exists():
            try:
                return ImageFont.truetype(str(p), fallback_size)
            except Exception:
                pass
    return ImageFont.load_default()


_FONT_CACHE: dict[tuple, ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int):
    """Named font helper with caching."""
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    table = {
        "bold": ("segoeuib.ttf", "bahnschrift.ttf", "arialbd.ttf"),
        "semi": ("seguisb.ttf", "segoeuib.ttf", "arialbd.ttf"),
        "body": ("segoeui.ttf", "arial.ttf"),
        "italic": ("segoeuii.ttf", "segoeui.ttf", "arial.ttf"),
        "mono": ("consola.ttf", "cour.ttf"),
        "monob": ("consolab.ttf", "consola.ttf", "cour.ttf"),
    }
    f = _font(*table[kind], fallback_size=size)
    try:
        if getattr(f, "size", size) != size:
            f = ImageFont.truetype(f.path, size)
    except Exception:
        pass
    _FONT_CACHE[key] = f
    return f


def hx(value: str, alpha: int = 255) -> tuple[int, int, int, int]:
    v = value.lstrip("#")
    if len(v) == 8:
        r, g, b, a = (int(v[i:i + 2], 16) for i in (0, 2, 4, 6))
        return (r, g, b, int(a * alpha / 255))
    if len(v) == 6:
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), alpha)
    return (255, 0, 255, alpha)


def rgb(value: str) -> tuple[int, int, int]:
    return hx(value)[:3]


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def load_rgb(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")


def checker(w: int, h: int, cell: int = 16, c1=(17, 21, 34), c2=(25, 30, 48)) -> Image.Image:
    im = Image.new("RGB", (w, h), c1)
    d = ImageDraw.Draw(im)
    for yy in range(0, h, cell):
        for xx in range(0, w, cell):
            if ((xx // cell) + (yy // cell)) % 2:
                d.rectangle((xx, yy, xx + cell - 1, yy + cell - 1), fill=c2)
    return im


def fit_image(path: Path, w: int, h: int, mode: str = "cover",
              bg=(11, 13, 22), radius: int = 12, zoom: float = 1.0,
              focus=(0.5, 0.5)) -> Image.Image:
    """Load and fit an image to w x h, rounded corners + transparent bg."""
    im = load_rgb(path)
    if mode == "pixel":
        # integer nearest-neighbour upscale, centered on a checkerboard
        s = max(1, min((w - 8) // im.width, (h - 8) // im.height))
        sw, sh = im.width * s, im.height * s
        up = im.resize((sw, sh), Image.Resampling.NEAREST)
        canvas = checker(w, h, cell=max(8, min(16, max(sw, sh) // 12)))
    elif mode == "cover":
        scale = max(w / im.width, h / im.height) * zoom
        nw, nh = max(w, math.ceil(im.width * scale)), max(h, math.ceil(im.height * scale))
        up = im.resize((nw, nh), Image.Resampling.LANCZOS)
        lx = int(round((nw - w) * focus[0]))
        ly = int(round((nh - h) * focus[1]))
        up = up.crop((lx, ly, lx + w, ly + h))
        canvas = Image.new("RGB", (w, h), bg)
        sw, sh = w, h
    else:  # contain
        scale = min(w / im.width, h / im.height)
        sw, sh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
        up = im.resize((sw, sh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (w, h), bg)
    ox, oy = (w - sw) // 2, (h - sh) // 2
    if up.mode == "RGBA":
        canvas.paste(up, (ox, oy), up)
    else:
        canvas.paste(up, (ox, oy))
    if radius:
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
        out = Image.new("RGB", (w, h), bg)
        out.paste(canvas, (0, 0), mask)
        return out
    return canvas


def ellipsize(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: float) -> str:
    if max_w <= 0:
        return ""
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    t = text
    while t and draw.textlength(t + "…", font=fnt) > max_w:
        t = t[:-1]
    return (t.rstrip() + "…") if t else "…"


# ---------------------------------------------------------------------------
# Board
# ---------------------------------------------------------------------------
class Board:
    def __init__(self):
        self.img = Image.new("RGB", (W, 9600), BG)
        self.d = ImageDraw.Draw(self.img)
        self.y = 0

    # -- primitives --------------------------------------------------------
    def paste_round(self, pic: Image.Image, x: int, y: int, radius: int = 12,
                    border=BORDER, border_w: int = 1):
        w, h = pic.size
        if radius:
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
            self.img.paste(pic, (x, y), mask)
        else:
            self.img.paste(pic, (x, y))
        if border is not None and border_w:
            self.d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius, outline=border, width=border_w)

    def grad_bar(self, x: int, y: int, w: int, h: int, c1=CYAN, c2=VIOLET_DEEP):
        n = 96
        for i in range(n):
            t = i / (n - 1)
            seg = (int(round(w * i / n)), int(round(w * (i + 1) / n)))
            self.d.rectangle((x + seg[0], y, x + seg[1] - 1, y + h - 1), fill=mix(c1, c2, t))

    def text(self, x, y, s, fnt, fill=TEXT, anchor="la", max_w=None):
        if max_w is not None:
            s = ellipsize(self.d, s, fnt, max_w)
        self.d.text((x, y), s, font=fnt, fill=fill, anchor=anchor)
        return self.d.textlength(s, font=fnt)

    def pill(self, x, y, label, fg=TEXT, bg=PANEL2, outline=BORDER, dot=None, fnt=None):
        fnt = fnt or font("semi", 15)
        tw = self.d.textlength(label, font=fnt)
        pad_l = 28 if dot else 14
        w = int(tw + pad_l + 14)
        h = 34
        self.d.rounded_rectangle((x, y, x + w, y + h), 17, fill=bg, outline=outline, width=1)
        if dot:
            self.d.ellipse((x + 12, y + 13, x + 20, y + 21), fill=dot)
        self.d.text((x + pad_l, y + 7), label, font=fnt, fill=fg)
        return w

    def card(self, x, y, w, h, fill=PANEL, outline=BORDER, radius=14):
        self.d.rounded_rectangle((x, y, x + w, y + h), radius, fill=fill, outline=outline, width=1)

    # -- sections ----------------------------------------------------------
    def header(self, palette_doc: dict):
        y = 40
        self.d.text((M, y), "ARISE  ·  FINAL PASS PREVIEW", font=font("bold", 20), fill=CYAN_SOFT)
        self.d.text((W - M, y + 2), "feat/solo-leveling-build  ·  Fabric 1.21.11  ·  allinonemod",
                    font=font("mono", 17), fill=MUTED, anchor="ra")
        y += 38
        self.text(M, y, "Shadow Monarch — palette-locked assets", font("bold", 64), TEXT)
        y += 84
        self.text(M, y,
                  "Blender rigs, pixel-art textures, animation exports and four staged scenes rebuilt from the ten "
                  "supplied reference sheets — hand-authored, zero AI-generated imagery.",
                  font("body", 22), MUTED, max_w=CW)
        y += 44
        pills = [
            ("4 .blend scenes", CYAN),
            ("4 .glb exports", VIOLET),
            ("24 actions / 3 rigs", CYAN),
            ("120 colours · 52 materials", GOLD),
            ("7 entity skins", CRIMSON),
            ("5 item icons", CRIMSON),
            ("7 baked atlases", VIOLET),
        ]
        px = M
        for label, dot in pills:
            pw = self.pill(px, y, label, dot=dot)
            px += pw + 10
        y += 34 + 20
        self.grad_bar(M, y, CW, 4)
        self.y = y + 4

    def section(self, num: str, title: str, note: str = "", top: int = 30):
        y = self.y + top
        f_num = font("monob", 22)
        self.d.rounded_rectangle((M, y, M + 46, y + 40), 10, fill=(10, 30, 44), outline=CYAN, width=1)
        self.d.text((M + 23, y + 20), num, font=f_num, fill=CYAN_SOFT, anchor="mm")
        self.d.text((M + 62, y + 19), title, font=font("bold", 32), fill=TEXT, anchor="lm")
        if note:
            self.d.text((W - M, y + 21), note, font=font("body", 18), fill=MUTED, anchor="rm")
        self.y = y + 40 + 14

    # -- cards -------------------------------------------------------------
    def hero_card(self, x, y, w, h, path: Path, title: str, sub: str, tag: str):
        pic = fit_image(path, w, h, "cover", radius=0)
        # dark gradient under the caption for legibility
        bh = 112
        grad = Image.new("L", (1, bh))
        for i in range(bh):
            t = i / (bh - 1)
            grad.putpixel((0, i), int(255 * (t ** 1.35)))
        mask = grad.resize((w, bh))
        pic.paste((5, 6, 11), (0, h - bh, w, h), mask)
        self.paste_round(pic, x, y, 16, border=BORDER_HI, border_w=1)
        # accent corner line
        self.d.rounded_rectangle((x + 18, y + 16, x + 18 + int(self.d.textlength(tag, font=font("mono", 14))) + 18, y + 16 + 26),
                                 8, fill=(8, 10, 18), outline=BORDER, width=1)
        self.d.text((x + 27, y + 29), tag, font=font("mono", 14), fill=CYAN_SOFT, anchor="lm")
        self.d.text((x + 22, y + h - 74), title, font=font("bold", 27), fill=TEXT)
        self.text(x + 22, y + h - 38, sub, font("body", 17), MUTED, max_w=w - 44)

    def thumb(self, x, y, w, path: Path, title: str, sub: str = "", img_h: int | None = None,
              title_size: int = 18, sub_size: int = 13, mode: str = "cover", cap_h: int = 48,
              badge: str | None = None, zoom: float = 1.0, focus=(0.5, 0.5)):
        h = img_h if img_h is not None else int(round(w * 9 / 16))
        if not path.exists():
            self.card(x, y, w, h, fill=(40, 16, 24), outline=CRIMSON)
            self.d.text((x + w // 2, y + h // 2), "missing: " + path.name, font=font("mono", 14), fill=TEXT, anchor="mm")
        else:
            pic = fit_image(path, w, h, mode, radius=12, zoom=zoom, focus=focus)
            self.paste_round(pic, x, y, 12, border=BORDER)
        if badge:
            fb = font("monob", 13)
            bw = int(self.d.textlength(badge, font=fb)) + 16
            self.d.rounded_rectangle((x + 8, y + 8, x + 8 + bw, y + 30), 6, fill=(7, 9, 16), outline=BORDER, width=1)
            self.d.text((x + 16, y + 19), badge, font=fb, fill=CYAN_SOFT, anchor="lm")
        ty = y + h + 9
        self.text(x + 2, ty, title, font("semi", title_size), TEXT, max_w=w - 4)
        if sub:
            self.text(x + 2, ty + title_size + 6, sub, font("mono", sub_size), MUTED, max_w=w - 4)
        return y + h + cap_h

    def swatch_chip(self, x, y, w, h, name: str, hexv: str, role: str):
        self.card(x, y, w, h)
        c = rgb(hexv)
        self.d.rounded_rectangle((x + 12, y + 12, x + 12 + 62, y + 12 + 66), 12, fill=c, outline=(70, 80, 110), width=1)
        tx = x + 86
        self.text(tx, y + 13, role, font("semi", 17), TEXT, max_w=w - 96)
        self.text(tx, y + 38, hexv.upper(), font("monob", 16), CYAN_SOFT, max_w=w - 96)
        self.text(tx, y + 61, name, font("mono", 12), DIM, max_w=w - 96)

    def finish(self, foot_left: str, foot_right: str):
        y = self.y + 34
        self.grad_bar(M, y, CW, 2, CYAN, VIOLET_DEEP)
        y += 18
        self.text(M, y, foot_left, font("mono", 15), DIM, max_w=int(CW * 0.62))
        self.text(W - M, y, foot_right, font("mono", 15), DIM, anchor="ra")
        y += 30 + 34
        self.img = self.img.crop((0, 0, W, y))
        self.img.save(OUT, "PNG", optimize=True)
        return OUT


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------
def build_board() -> Path:
    palette_doc = json.loads(PALETTE_JSON.read_text(encoding="utf-8"))
    colors: dict[str, str] = palette_doc["colors"]
    materials: dict[str, dict] = palette_doc["materials"]
    b = Board()

    # ---------------- header ----------------
    b.header(palette_doc)

    # ---------------- 01 palette ----------------
    b.section("01", "Palette", "120 colours · 52 materials · 12 VFX — jinwoo_palette.json (locked from reference sheets 01–10)",
              top=34)
    key_chips = [
        ("accent_violet_blue", "Monarch violet"),
        ("accent_cyan", "Monarch cyan"),
        ("venom_glow", "Dagger venom"),
        ("blood_red", "Crimson blood stain"),
        ("skin", "Skin"),
        ("hair", "Hair"),
        ("coat_base", "Coat charcoal"),
        ("dagger_blade", "Dagger steel"),
    ]
    cgap = 14
    cw = (CW - cgap * (len(key_chips) - 1)) // len(key_chips)
    for i, (key, role) in enumerate(key_chips):
        x = M + i * (cw + cgap)
        hexv = colors.get(key) or materials.get(key, {}).get("base_color", "#ff00ff")
        b.swatch_chip(x, b.y, cw, 90, key, hexv, role)
    y = b.y + 90 + 14
    # full 120-colour strip (2 rows x 60)
    n = len(colors)
    cols = 60
    rows = max(1, math.ceil(n / cols))
    chip_gap = 4
    chip_w = (CW - chip_gap * (cols - 1)) // cols
    chip_h = 20
    x0 = M + (CW - (cols * chip_w + chip_gap * (cols - 1))) // 2
    for i, (key, hexv) in enumerate(colors.items()):
        r, c = divmod(i, cols)
        x = x0 + c * (chip_w + chip_gap)
        yy = y + r * (chip_h + chip_gap)
        b.d.rounded_rectangle((x, yy, x + chip_w - 1, yy + chip_h - 1), 4, fill=rgb(hexv), outline=(26, 31, 48), width=1)
    y += rows * (chip_h + chip_gap) + 6
    b.text(M, y, "Full 120-colour palette — every swatch above is read live from jinwoo_palette.json and shared by the "
                 "Blender materials, pixel textures and animation exports.", font("body", 15), DIM, max_w=CW)
    b.y = y + 26

    # ---------------- 02 staged scenes (hero 2x2) ----------------
    b.section("02", "Staged scenes", "four Blender scenes · EEVEE · every rig, prop and UI panel built procedurally in build_scenes.py")
    hw = (CW - GAP) // 2
    hh = 640
    heroes = [
        (SHOTS / "combat_hero.png", "Combat arena — ARISE",
         "Jinwoo in the command pose: shadow army, red portal, cyan-flame pillars and the THREE COMMANDMENTS tablet",
         "scenes/jinwoo_combat_rig.blend"),
        (PREVIEWS / "weapons_preview.png", "Weapons hall — six showcase blades",
         "Jinwoo dagger · Kasaka fang · Knight Killer · Demon King daggers · Kamish's Wrath · Igris longsword",
         "weapons/arise_weapons.blend"),
        (PREVIEWS / "boss_fights_preview.png", "Boss arena — Igris & Kasaka",
         "Blood-Red Commander Igris (greatsword + kite shield) and Kasaka, Venom-Fang flank Jinwoo",
         "boss_fights/arise_boss_fights.blend"),
        (PREVIEWS / "daily_training_preview.png", "Daily training grounds",
         "10 km run · 100 push-ups · 100 sit-ups — System UI panels, run lane boards, training mat and gym props",
         "daily_training/arise_daily_training.blend"),
    ]
    for i, (path, title, sub, tag) in enumerate(heroes):
        x = M + (i % 2) * (hw + GAP)
        y = b.y + (i // 2) * (hh + GAP)
        b.hero_card(x, y, hw, hh, path, title, sub, tag)
    b.y += 2 * hh + GAP + 6

    # ---------------- 03 close-ups ----------------
    b.section("03", "Character close-ups", "Jinwoo · Igris · Kasaka — rig, palette and pixel-art UV fidelity")
    cw4 = (CW - 3 * GAP) // 4
    ch4 = int(round(cw4 * 680 / 960))
    closeups = [
        (SHOTS / "combat_closeup.png", "Jinwoo — combat arena", "ARISE command · coat, mantle, blood stain, gauntlet"),
        (SHOTS / "boss_closeup_jinwoo.png", "Jinwoo — boss arena", "Arise command stance · cyan eyes, dagger raised"),
        (SHOTS / "boss_closeup_igris.png", "Igris — Blood-Red Commander", "Overhead cleave wind-up · cyan eyes, steel horns, plume"),
        (SHOTS / "boss_closeup_kasaka.png", "Kasaka — Venom-Fang", "Coiled telegraph · hood, fangs, venom spines"),
    ]
    for i, (path, title, sub) in enumerate(closeups):
        x = M + i * (cw4 + GAP)
        b.thumb(x, b.y, cw4, path, title, sub, img_h=ch4, title_size=20, sub_size=13, cap_h=56)
    b.y += ch4 + 56 + 4

    # ---------------- 04 Jinwoo combat rig ----------------
    b.section("04", "Jinwoo combat rig — 7 actions", "jinwoo_combat_rig.animation.json · 8 bones · 30 fps · includes dagger_pivot")
    cw4 = (CW - 3 * GAP) // 4
    ch16 = int(round(cw4 * 9 / 16))
    combat_actions = [
        ("preview_action_jinwoo_idle.png", "Idle", "jinwoo_idle · f8"),
        ("preview_action_jinwoo_dagger_slash_1.png", "Dagger Slash I", "jinwoo_dagger_slash_1 · f9"),
        ("preview_action_jinwoo_dagger_slash_2.png", "Dagger Slash II", "jinwoo_dagger_slash_2 · f22"),
        ("preview_action_jinwoo_heavy_stab.png", "Heavy Stab", "jinwoo_heavy_stab · f16"),
        ("preview_action_jinwoo_guard_dodge.png", "Guard / Dodge", "jinwoo_guard_dodge · f9"),
        ("preview_action_jinwoo_boss_finisher.png", "Boss Finisher", "jinwoo_boss_finisher · f23"),
        ("shots/combat_finisher_slam.png", "Boss Finisher — slam impact", "jinwoo_boss_finisher · f31"),
        ("preview_action_jinwoo_arise_command.png", "Arise Command", "jinwoo_arise_command · f14"),
    ]
    for i, (rel, title, sub) in enumerate(combat_actions):
        x = M + (i % 4) * (cw4 + GAP)
        y = b.y + (i // 4) * (ch16 + 46 + 16)
        b.thumb(x, y, cw4, PREVIEWS / rel, title, sub, img_h=ch16)
    b.y += 2 * (ch16 + 46) + 16 + 4

    # ---------------- 05 boss fights ----------------
    b.section("05", "Boss fights — 14 actions", "boss_fights.animation.json · jinwoo_rig 8 bones · igris_rig 8 bones · kasaka_rig 7 bones")
    cw6 = (CW - 5 * GAP) // 6
    ch6 = int(round(cw6 * 9 / 16))
    boss_actions = [
        (PREVIEWS / "preview_action_boss_combo_1.png", "Boss Combo I", "jinwoo · boss_combo_1 f9", None),
        (PREVIEWS / "preview_action_boss_combo_2.png", "Boss Combo II", "jinwoo · boss_combo_2 f22", None),
        (PREVIEWS / "preview_action_lunge_stab.png", "Lunge Stab", "jinwoo · lunge_stab f11", None),
        (PREVIEWS / "preview_action_dodge_roll.png", "Dodge Roll", "jinwoo · dodge_roll f8", None),
        (PREVIEWS / "preview_action_stagger_recovery.png", "Stagger Recovery", "jinwoo · stagger_recovery f4", None),
        (PREVIEWS / "preview_action_arise_command_stance.png", "Arise Command Stance", "jinwoo · arise_command_stance f14", None),
        (PREVIEWS / "preview_action_igris_overhead_cleave.png", "Overhead Cleave", "igris · igris_overhead_cleave f20", None),
        (PREVIEWS / "preview_action_igris_sweeping_slash.png", "Sweeping Slash", "igris · igris_sweeping_slash f14", None),
        (PREVIEWS / "preview_action_igris_dash_thrust.png", "Dash Thrust", "igris · igris_dash_thrust f10", None),
        (PREVIEWS / "preview_action_igris_kneel_defeat.png", "Kneel — Defeat", "igris · igris_kneel_defeat f22", None),
        (SHOTS / "boss_igris_cleave_impact.png", "Overhead Cleave — impact", "igris · igris_overhead_cleave f20", "IMPACT"),
        (SHOTS / "boss_kasaka_bite_impact.png", "Kasaka — bite impact", "kasaka · kasaka_lunge_bite f9", "IMPACT"),
        (PREVIEWS / "preview_action_kasaka_coil_telegraph.png", "Coil Telegraph", "kasaka · kasaka_coil_telegraph f8", None),
        (PREVIEWS / "preview_action_kasaka_lunge_bite.png", "Lunge Bite", "kasaka · kasaka_lunge_bite f9", None),
        (PREVIEWS / "preview_action_kasaka_tail_whip.png", "Tail Whip", "kasaka · kasaka_tail_whip f10", None),
        (PREVIEWS / "preview_action_kasaka_collapse.png", "Collapse", "kasaka · kasaka_collapse f19", None),
        (PREVIEWS / "boss_fights_preview_front.png", "Boss arena — front view", "turnaround · all three rigs idle guards", None),
        (PREVIEWS / "boss_fights_preview_side.png", "Boss arena — side view", "turnaround · crimson gate + braziers", None),
    ]
    for i, (path, title, sub, badge) in enumerate(boss_actions):
        x = M + (i % 6) * (cw6 + GAP)
        y = b.y + (i // 6) * (ch6 + 42 + 14)
        b.thumb(x, y, cw6, path, title, sub, img_h=ch6, title_size=16, sub_size=12, cap_h=42, badge=badge)
    b.y += 3 * (ch6 + 42) + 2 * 14 + 4

    # ---------------- 06 daily training ----------------
    b.section("06", "Daily training — 10 km run · 100 push-ups · 100 sit-ups",
              "daily_training.animation.json · 7 bones · clean floor contact on every cycle")
    cw4 = (CW - 3 * GAP) // 4
    ch16 = int(round(cw4 * 9 / 16))
    training_shots = [
        (PREVIEWS / "preview_action_daily_run_cycle.png", "Daily run — 10 km", "daily_run_cycle · f8", None),
        (SHOTS / "training_run_34.png", "Run cycle — 3/4 view", "daily_run_cycle · f8", None),
        (PREVIEWS / "preview_action_daily_situp_cycle.png", "Sit-up cycle — arena view", "daily_situp_cycle · f12", None),
        (SHOTS / "training_ui.png", "System UI walls", "DAILY QUEST · SECRET QUEST · QUEST ACCEPTED!", None),
        (SHOTS / "training_pushup_side_top.png", "Push-up — top plank (side)", "daily_pushup_cycle · f0 · hands + feet planted", "FLOOR CONTACT"),
        (SHOTS / "training_pushup_side_bottom.png", "Push-up — bottom (side)", "daily_pushup_cycle · f12 · chest lowered, hands planted", "FLOOR CONTACT"),
        (SHOTS / "training_situp_side_lying.png", "Sit-up — lying flat (side)", "daily_situp_cycle · f0 · back flat on the floor", "FLOOR CONTACT"),
        (SHOTS / "training_situp_side_top.png", "Sit-up — top (side)", "daily_situp_cycle · f12 · hips planted, torso raised", "FLOOR CONTACT"),
        (PREVIEWS / "preview_action_daily_pushup_cycle.png", "Push-up cycle — arena view", "daily_pushup_cycle · f12", None),
        (SHOTS / "training_pushup_34.png", "Push-up — 3/4 view", "daily_pushup_cycle · f12", None),
        (SHOTS / "training_situp_34.png", "Sit-up — 3/4 view", "daily_situp_cycle · f12", None),
        (PREVIEWS / "daily_training_preview_front.png", "Training grounds — front view", "run lane, mat, gym props", None),
    ]
    for i, (path, title, sub, badge) in enumerate(training_shots):
        x = M + (i % 4) * (cw4 + GAP)
        y = b.y + (i // 4) * (ch16 + 46 + 16)
        b.thumb(x, y, cw4, path, title, sub, img_h=ch16, badge=badge)
    b.y += 3 * (ch16 + 46) + 2 * 16 + 4

    # ---------------- 07 weapons ----------------
    b.section("07", "Weapons — six showcase blades", "weapon atlases 64×64 · 16×16 item textures · pedestals, halos and labels from arise_weapons.blend")
    cw6 = (CW - 5 * GAP) // 6
    ph = int(round(cw6 * 800 / 640))
    weapons = [
        ("jinwoo_dagger", "Jinwoo Dagger", "JINWOO DAGGER", "rig + baked atlas", None),
        ("kasaka_fang", "Kasaka Fang", "KASAKA FANG", "item: kasaka_fang", "kasaka_fang"),
        ("knight_killer", "Knight Killer", "KNIGHT KILLER", "item texture only", "knight_killer"),
        ("demon_king_daggers", "Demon King Daggers", "DEMON KING DAGGERS", "item texture only", "demon_king_daggers"),
        ("kamish_wrath", "Kamish's Wrath", "KAMISH WRATH", "item texture only", "kamish_wrath"),
        ("igris_longsword", "Igris Longsword", "IGRIS LONGSWORD", "item texture only", "igris_longsword"),
    ]
    for i, (key, title, _label, sub, icon_key) in enumerate(weapons):
        x = M + i * (cw6 + GAP)
        y = b.y
        b.thumb(x, y, cw6, SHOTS / f"weapon_{key}.png", title, sub, img_h=ph, title_size=19, sub_size=13,
                mode="cover", cap_h=56)
        if icon_key:
            ip = ASSETS / "item" / f"{icon_key}.png"
            if ip.exists():
                icon = fit_image(ip, 40, 40, "pixel", radius=6)
                b.paste_round(icon, x + cw6 - 44, y + ph + 8, 6, border=BORDER)
    b.y += ph + 56 + 10

    # pedestal pairs row
    pw3 = (CW - 2 * GAP) // 3
    ph3 = int(round(pw3 * 600 / 960))
    pairs = [
        ("weapons_pair_left.png", "Pedestals — left pair", "Jinwoo Dagger + Kasaka Fang"),
        ("weapons_pair_mid.png", "Pedestals — middle pair", "Knight Killer + Demon King Daggers"),
        ("weapons_pair_right.png", "Pedestals — right pair", "Kamish's Wrath + Igris Longsword"),
    ]
    for i, (fname, title, sub) in enumerate(pairs):
        x = M + i * (pw3 + GAP)
        b.thumb(x, b.y, pw3, SHOTS / fname, title, sub, img_h=ph3, title_size=18, sub_size=13, cap_h=48)
    b.y += ph3 + 48 + 4

    # ---------------- 08 textures & baked atlases ----------------
    b.section("08", "Pixel-art textures & baked atlases",
              "64×64 Minecraft skin UV layouts · 16×16 item icons · 128×128 atlas (52 materials) + six 64×64 weapon atlases")
    # entity skins
    b.text(M, b.y, "Entity skins — 64×64 UV layouts  (nearest ×4, checkerboard shows alpha)", font("semi", 19), CYAN_SOFT)
    b.y += 32
    skins = [
        ("sung_jinwoo", "Jinwoo — player skin"),
        ("blood_red_igris", "Igris — blood-red knight"),
        ("kasaka_venom_fang", "Kasaka — venom fang"),
        ("shadow_corpse", "Shadow corpse"),
        ("goblin", "Goblin"),
        ("lycan", "Lycan"),
        ("placeholder", "Placeholder"),
    ]
    egap = 16
    ew = (CW - egap * (len(skins) - 1)) // len(skins)
    eimg_h = 300
    for i, (stem, title) in enumerate(skins):
        x = M + i * (ew + egap)
        y = b.y
        p = ASSETS / "entity" / f"{stem}.png"
        if p.exists():
            pic = fit_image(p, ew, eimg_h, "pixel", radius=12)
            b.paste_round(pic, x, y, 12, border=BORDER)
        else:
            b.card(x, y, ew, eimg_h, fill=(40, 16, 24), outline=CRIMSON)
        b.text(x + 2, y + eimg_h + 9, title, font("semi", 18), TEXT, max_w=ew - 4)
        b.text(x + 2, y + eimg_h + 35, f"entity/{stem}.png · 64×64", font("mono", 12), MUTED, max_w=ew - 4)
    b.y += eimg_h + 58 + 18

    # item icons + baked weapon atlases
    b.text(M, b.y, "Item textures — 16×16  (×8)", font("semi", 19), CYAN_SOFT)
    atlas_x = M + 1024
    b.text(atlas_x, b.y, "Baked weapon atlases — 64×64  (×3, four 32 px quadrants per blade)", font("semi", 19), CYAN_SOFT)
    b.y += 32
    row_h = 204
    items = [
        ("kasaka_fang", "Kasaka Fang"),
        ("knight_killer", "Knight Killer"),
        ("demon_king_daggers", "Demon King Daggers"),
        ("kamish_wrath", "Kamish's Wrath"),
        ("igris_longsword", "Igris Longsword"),
    ]
    igap = 10
    iw = (1024 - igap * (len(items) - 1)) // len(items)
    for i, (key, title) in enumerate(items):
        x = M + i * (iw + igap)
        y = b.y
        p = ASSETS / "item" / f"{key}.png"
        pic = fit_image(p, iw, row_h, "pixel", radius=12)
        b.paste_round(pic, x, y, 12, border=BORDER)
        b.text(x + 2, y + row_h + 9, title, font("semi", 16), TEXT, max_w=iw - 4)
        b.text(x + 2, y + row_h + 33, f"{key}.png · 16×16", font("mono", 11), MUTED, max_w=iw - 4)
    # baked weapon atlases
    atl_keys = ["jinwoo_dagger", "kasaka_fang", "knight_killer", "demon_king_daggers", "kamish_wrath", "igris_longsword"]
    agap = 10
    aw = (CW - 1024 - agap * (len(atl_keys) - 1)) // len(atl_keys)
    for i, key in enumerate(atl_keys):
        x = atlas_x + i * (aw + agap)
        y = b.y
        p = BAKED / f"tex_{key}.png"
        pic = fit_image(p, aw, row_h, "pixel", radius=12)
        b.paste_round(pic, x, y, 12, border=BORDER)
        label = atlas_layout.WEAPONS.get(key, {}).get("label", key.upper())
        b.text(x + 2, y + row_h + 9, label, font("semi", 15), TEXT, max_w=aw - 4)
        b.text(x + 2, y + row_h + 33, f"tex_{key}.png", font("mono", 11), MUTED, max_w=aw - 4)
    b.y += row_h + 34 + 24

    # atlas + 52 material legend
    atlas_p = BAKED / "tex_arise_atlas.png"
    asz = 384
    pic = fit_image(atlas_p, asz, asz, "pixel", radius=14)
    b.paste_round(pic, M, b.y, 14, border=BORDER)
    tx = M + asz + 28
    tw = W - M - tx
    ly = b.y
    b.text(tx, ly, "Shared material atlas — tex_arise_atlas.png", font("semi", 19), CYAN_SOFT, max_w=tw)
    b.text(tx, ly + 28, "128×128 · 8×8 grid of 16 px tiles · 52 atlas materials · bound to every rig mesh via atlas:<name>",
           font("body", 15), MUTED, max_w=tw)
    mat_names = atlas_layout.atlas_material_names()
    lcols = 11
    lrows = math.ceil(len(mat_names) / lcols)
    lgap_x, lgap_y = 10, 12
    lw = (tw - lgap_x * (lcols - 1)) // lcols
    lh = 56
    ly0 = ly + 58
    for i, mname in enumerate(mat_names):
        r, c = divmod(i, lcols)
        x = tx + c * (lw + lgap_x)
        y = ly0 + r * (lh + lgap_y)
        hexv = colors.get(mname) or materials.get(mname, {}).get("base_color", "#ff00ff")
        b.d.rounded_rectangle((x, y, x + lw - 1, y + 32), 7, fill=rgb(hexv), outline=(46, 54, 82), width=1)
        b.d.text((x + 1, y + 36), ellipsize(b.d, mname, font("mono", 11), lw - 2), font=font("mono", 11), fill=TEXT)
    legend_bottom = ly0 + lrows * (lh + lgap_y) - lgap_y
    atlas_bottom = b.y + asz
    b.y = max(legend_bottom, atlas_bottom) + 4

    # ---------------- footer ----------------
    foot_left = ("Arise · Fabric 1.21.11 · branch feat/solo-leveling-build · assets_src/blender/scripts/"
                 "{build_scenes.py → render_previews.py → compose_preview_board.py}")
    foot_right = "Blender 5.3 EEVEE · pixel art hand-authored from the 10 reference sheets · 0 AI-generated images"
    return b.finish(foot_left, foot_right)


if __name__ == "__main__":
    out = build_board()
    im = Image.open(out)
    print(f"wrote {out} ({im.width}x{im.height}, {out.stat().st_size / 1024:.0f} KB)")
