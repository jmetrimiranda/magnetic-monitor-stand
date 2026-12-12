"""Preview images for the README: overview and print-ready parts, in English and Portuguese."""
import json, os, sys
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
import render as R
import stand as S

ROOT = R.ROOT
OUT = R.OUT
IMG = os.path.join(ROOT, "docs", "images")
STL = os.path.join(ROOT, "stl")
os.makedirs(IMG, exist_ok=True)
info = json.load(open(os.path.join(OUT, "report.json")))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

TEXT = {
    "en": dict(
        title="Magnetic telescoping monitor stand — 3D-printable (Bambu Lab A1)",
        sub="Magnet center: {a:.0f} to {b:.0f} cm  •  collapsed: {c:.0f} cm  •  feet {d:.0f} cm from the center",
        caps=("Open, full height (15.6\" monitor shown transparent)", "From behind: orange lock rings",
              "Collapsed for travel"),
        parts_title="Parts already oriented for printing (no supports)",
        labels={"01": "1  Tube A + hub", "02": "2  Tube B", "03": "3  Tube C", "04": "4  Tube D",
                "05": "5  Magnet head", "06": "6  Leg (x3)", "07": "7  Knob (x3)", "09": "9  Ring A",
                "10": "10  Ring B", "11": "11  Ring C", "08": "8  TPU pad (opt.)"},
    ),
    "pt-br": dict(
        title="Suporte magnético telescópico — versão impressa (Bambu Lab A1)",
        sub="Centro do ímã: {a:.0f} a {b:.0f} cm  •  fechado: {c:.0f} cm  •  pés a {d:.0f} cm do centro",
        caps=("Aberto, altura máxima (monitor 15,6\" transparente)", "Visto por trás: anéis de trava laranja",
              "Fechado para transporte"),
        parts_title="Peças já orientadas para imprimir (sem suporte)",
        labels={"01": "1  Tubo A + hub", "02": "2  Tubo B", "03": "3  Tubo C", "04": "4  Tubo D",
                "05": "5  Cabeça do ímã", "06": "6  Perna (x3)", "07": "7  Knob (x3)", "09": "9  Anel A",
                "10": "10  Anel B", "11": "11  Anel C", "08": "8  Pad TPU (opc.)"},
    ),
}


def font(sz, bold=True):
    return ImageFont.truetype(FONT if bold else FONT_R, sz)


def pose_items(pose, extra=()):
    items = [(m, R.color_for(n), 1.0) for n, m in R.load_pose(pose)]
    items += list(extra)
    return items


mz_max = info["magnet_max"]
mz_min = info["magnet_min"]

# renders (language independent)
mon, scr = R.monitor_mesh(mz_max)
ex = [(R.magnet_mesh(mz_max, 18.0), R.COLORS["magnet"], 1.0), (R.ground(360), (226, 226, 221), 1.0),
      (mon, (20, 20, 24), 0.30), (scr, (40, 80, 150), 0.18)]
img1, _ = R.render(pose_items("open", ex), eye=(-520, 900, 520), target=(0, 0, 270), size=(900, 1200))
ex2 = [(R.magnet_mesh(mz_max, 18.0), R.COLORS["magnet"], 1.0), (R.ground(360), (226, 226, 221), 1.0),
       (mon, (36, 36, 40), 1.0)]
img2, _ = R.render(pose_items("open", ex2), eye=(650, -800, 450), target=(0, 0, 270), size=(900, 1200))
z_mag_closed = info["z_closed"]["D"] + S.L["D"] - S.SOCKET_DEPTH + S.HEAD_ZH
img3, _ = R.render(pose_items("closed", [(R.magnet_mesh(z_mag_closed, 18.0), R.COLORS["magnet"], 1.0)]),
                   eye=(-600, 700, 300), target=(0, 0, 70), size=(600, 1200), ortho_height=560)

layout = [
    ("01_tube_A_base_with_hub", (0, 0)), ("02_tube_B", (95, 0)), ("03_tube_C", (160, 0)),
    ("04_tube_D", (215, 0)), ("05_magnet_head", (275, 0)), ("06_leg_x3", (-60, -100)),
    ("07_knob_x3", (28, -100)), ("09_lock_ring_A", (95, -100)), ("10_lock_ring_B", (160, -100)),
    ("11_lock_ring_C", (220, -100)), ("08_antislip_pad_TPU_optional", (282, -100)),
]
items, anchors = [], []
for name, (x, y) in layout:
    m = trimesh.load(os.path.join(STL, name + ".stl"))
    c = m.bounds.mean(axis=0)
    m.apply_translation((x - c[0], y - c[1], 0))
    col = (224, 122, 38) if ("knob" in name or "ring" in name) else ((200, 200, 205) if "pad" in name else (64, 70, 78))
    items.append((m, col, 1.0))
    anchors.append((m.bounds, name[:2]))
plate = trimesh.creation.box(extents=(490, 270, 1.0))
plate.apply_translation((112, -48, -0.6))
img4, cam = R.render(items + [(plate, (228, 228, 224), 1.0)], eye=np.array([90, -700, 520]),
                     target=np.array([110, -30, 40]), size=(1800, 1000))
r, u, f, scale, cx, cy, Wd, Hd, tgt = cam


def proj(p):
    v = np.asarray(p) - tgt
    return ((v @ r - cx) * scale + Wd / 2, Hd / 2 - (v @ u - cy) * scale)


for lang, T in TEXT.items():
    W = 900 + 900 + 600
    canvas = Image.new("RGB", (W, 1330), (246, 246, 244))
    canvas.paste(img1, (0, 110))
    canvas.paste(img2, (900, 110))
    canvas.paste(img3, (1800, 110))
    d = ImageDraw.Draw(canvas)
    d.text((30, 25), T["title"], fill=(25, 25, 25), font=font(38))
    for x, t in zip((30, 930, 1830), T["caps"]):
        d.text((x, 1290), t, fill=(60, 60, 60), font=font(24, False))
    d.text((30, 75), T["sub"].format(a=mz_min / 10, b=mz_max / 10, c=info["closed_length"] / 10,
                                     d=np.mean(info["R_feet"]) / 10), fill=(80, 80, 80), font=font(24, False))
    canvas.save(os.path.join(IMG, f"overview_{lang}.png"))

    im = img4.copy()
    d4 = ImageDraw.Draw(im)
    for b, key in anchors:
        lab = T["labels"][key]
        px, py = proj(((b[0][0] + b[1][0]) / 2, b[0][1] - 4, 0))
        tw = d4.textlength(lab, font=font(24))
        d4.text((px - tw / 2, py + 8), lab, fill=(30, 30, 30), font=font(24))
    d4.text((30, 25), T["parts_title"], fill=(25, 25, 25), font=font(36))
    im.save(os.path.join(IMG, f"parts_{lang}.png"))
print("ok")
