"""Illustrated assembly guide: 3 PNG sheets per language in docs/assembly-guide/<lang>/."""
import os, math, json, glob
import numpy as np
import trimesh
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont
import stand as S
from geom import to_trimesh, frame, cyl, cube, extrude, hexagon, revolve
import fastrender as FR

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTD = os.path.join(ROOT, "build")                       # report + render meshes from build.py
GUIDE = os.path.join(ROOT, "docs", "assembly-guide")
LANG = "en"
OUT = os.path.join(GUIDE, LANG)


def tx(pt, en):
    """Pick the string for the current language."""
    return en if LANG == "en" else pt


def set_lang(lang):
    global LANG, OUT
    LANG = lang
    OUT = os.path.join(GUIDE, lang)
    os.makedirs(OUT, exist_ok=True)
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

GRAY = (172, 177, 184)      # already assembled
DARK = (118, 124, 133)      # already assembled, neighbouring part
NEW = (240, 130, 44)        # printed part being added in this step
HW = (70, 125, 205)         # hardware
STEEL = (200, 202, 208)     # magnet
RED = (0.86, 0.12, 0.12)
EX, EY, EZ = np.eye(3)
PANEL = (760, 800)

th_end = float(np.load(os.path.join(HERE, "sweep_end.npy")))
TUBE = {k: to_trimesh(S.build_tube(k, sweep_end=th_end)) for k in "ABCD"}
RING = {k: to_trimesh(S.build_ring(k)) for k in "ABC"}
HEAD = to_trimesh(S.build_head())
KNOB = to_trimesh(S.build_knob())
LEG = to_trimesh(S.build_leg())
PAD = to_trimesh(S.build_pad())
REPORT = json.load(open(os.path.join(OUTD, "report.json")))


# ----------------------------------------------------------------------------- transforms
def Mf(ex, ey, ez, o=(0, 0, 0)):
    M = np.eye(4)
    M[:3, :4] = frame(ex, ey, ez, o)
    return M


def T(t):
    M = np.eye(4)
    M[:3, 3] = t
    return M


def tr(m, M=None, t=None):
    c = m.copy()
    if M is not None:
        c.apply_transform(M)
    if t is not None:
        c.apply_translation(t)
    return c


def to_manifold(tm):
    from manifold3d import Manifold, Mesh
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                         tri_verts=np.asarray(tm.faces, np.uint32)))


def clip_below(m, z):
    """Keep the part of mesh m above the plane z."""
    return to_trimesh(to_manifold(m).trim_by_plane((0, 0, 1), z))


# ----------------------------------------------------------------------------- hardware meshes
def bolt_m4(L=25.0, pointy=False):
    """Underside of head at z=0, head to z=2.8, shank to z=-L."""
    return to_trimesh(extrude(hexagon(7.0, pointy_up=pointy), 2.8) + cyl(2.0, L, -L, segs=32))


def nut_m4(pointy=False):
    return to_trimesh(extrude(hexagon(7.0, pointy_up=pointy), 3.2) - cyl(2.0, 6, -1, segs=32))


def nyloc_m4(pointy=False):
    m = extrude(hexagon(7.0, pointy_up=pointy), 3.4) + cyl(3.3, 1.6, 3.39, segs=40)
    return to_trimesh(m - cyl(2.0, 8, -1, segs=32))


def csk_m5(L=25.0):
    """Top of head at z=0, tip at z=-L (Phillips)."""
    head = revolve([(0, -2.75), (2.5, -2.75), (5.0, 0), (0, 0)], segs=64)
    m = head + cyl(2.5, L - 2.7, -L, segs=32)
    m = m - cube(-3.2, 3.2, -0.45, 0.45, -1.4, 1) - cube(-0.45, 0.45, -3.2, 3.2, -1.4, 1)
    return to_trimesh(m)


def nut_m5():
    return to_trimesh(extrude(hexagon(8.0, pointy_up=False), 4.0) - cyl(2.5, 6, -1, segs=32))


def pot_magnet():
    """Back at z=0, front (countersunk) at z=8."""
    body = cyl(16.0, 8.0, 0, segs=128)
    cs_ = revolve([(0, 8.01), (5.3, 8.01), (2.8, 5.5), (2.8, -0.1), (0, -0.1)], segs=64)
    groove = revolve([(13.2, 7.6), (13.9, 7.6), (13.9, 8.1), (13.2, 8.1)], segs=128)
    return to_trimesh(body - cs_ - groove)


def washer_m12():
    return to_trimesh(cyl(22.0, 2.0, 0, segs=128) - cyl(6.75, 4, -1, segs=64))


def bumper():
    from manifold3d import Manifold
    return to_trimesh(Manifold.sphere(4.0, 64).scale((1, 1, 0.6)).trim_by_plane((0, 0, 1), 0.0))


def box(sx, sy, sz, c=(0, 0, 0)):
    b = trimesh.creation.box(extents=(sx, sy, sz))
    b.apply_translation(c)
    return b


# ----------------------------------------------------------------------------- assembly helpers
def collapsed_z():
    zA = 0.0
    zB = zA + S.L["A"] + S.STACK - S.L["B"]
    zC = zB + S.L["B"] + S.STACK - S.L["C"]
    zD = zC + S.L["C"] - (S.L["D"] - S.SOCKET_DEPTH)
    return dict(A=zA, B=zB, C=zC, D=zD)


def partial_z(ext):
    zc = collapsed_z()
    st = REPORT["stops"]
    z = dict(A=0.0)
    for o, i in (("A", "B"), ("B", "C"), ("C", "D")):
        lo, hi = st[i]
        z[i] = z[o] + (zc[i] - zc[o]) + ext * (hi - lo)
    return z


def ring_z(key, zb):
    return zb + S.L[key] - S.BEAD - S.RING_H


def knob_M(key, z_ring, out=0.0):
    info = S.ring_info(key)
    er, et = info["er"], info["et"]
    c = er * info["rbolt"] + EZ * (info["zbolt"] + z_ring) + et * (info["t_knob_face"] - out)
    return Mf(np.cross(EZ, -et), EZ, -et, c)


def knob_with_bolt(key, z_ring, out=0.0):
    M = knob_M(key, z_ring, out)
    return tr(KNOB, M), tr(bolt_m4(pointy=True), M @ T((0, 0, S.KNOB_UNDERHEAD)))


def leg_M(az, th, out=0.0):
    er, et, ez = S.az_frame(az)
    d = np.sin(th) * er - np.cos(th) * ez
    n = np.cos(th) * er + np.sin(th) * ez
    P = er * (S.R_PIV + out) + ez * S.PIVOT_ZA
    return Mf(d, n, -et, P + et * (S.LEG_T / 2)), P, er, et


def render_tilt(items, eye, target, tilt_deg, extra_points=(), **kw):
    """Render with the scene rotated about the view axis (tall parts drawn on the diagonal)."""
    f = np.asarray(target, float) - np.asarray(eye, float)
    f /= np.linalg.norm(f)
    th = np.radians(tilt_deg)
    K = np.array([[0, -f[2], f[1]], [f[2], 0, -f[0]], [-f[1], f[0], 0]])
    R = np.eye(3) * np.cos(th) + np.sin(th) * K + (1 - np.cos(th)) * np.outer(f, f)
    t = np.asarray(target, float)
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = t - R @ t
    items2 = [(tr(m, M), c, a) for m, c, a in items]
    ex = [R @ (np.asarray(p, float) - t) + t for p in extra_points]
    img, cam = FR.render(items2, eye, target, extra_points=ex, **kw)

    class _C:
        def proj(self, p):
            p = np.atleast_2d(np.asarray(p, float))
            return cam.proj((p - t) @ R.T + t)
    return img, _C()


def inset(img, sub, xy, border=(150, 150, 150)):
    d = ImageDraw.Draw(img)
    x, y = xy
    d.rounded_rectangle((x - 3, y - 3, x + sub.width + 2, y + sub.height + 2), radius=10, fill=(255, 255, 255),
                        outline=border, width=3)
    img.paste(sub, (x, y))
    return img


# ----------------------------------------------------------------------------- 2D overlay (cairo)
def overlay(img, draw_fn):
    W, H = img.size
    rgb = np.array(img.convert("RGB"))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    stride = surf.get_stride()
    buf = np.ndarray(shape=(H, stride // 4, 4), dtype=np.uint8, buffer=surf.get_data())
    buf[:, :W, 0] = rgb[..., 2]
    buf[:, :W, 1] = rgb[..., 1]
    buf[:, :W, 2] = rgb[..., 0]
    buf[:, :W, 3] = 255
    surf.mark_dirty()
    ctx = cairo.Context(surf)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    draw_fn(ctx)
    surf.flush()
    out = np.ndarray(shape=(H, stride // 4, 4), dtype=np.uint8, buffer=surf.get_data())
    return Image.fromarray(out[:, :W, :3][..., ::-1].copy())


def _tri(ctx, x1, y1, ang, L, Wd):
    ca, sa = math.cos(ang), math.sin(ang)
    ctx.move_to(x1, y1)
    ctx.line_to(x1 - L * ca + Wd / 2 * sa, y1 - L * sa - Wd / 2 * ca)
    ctx.line_to(x1 - L * ca - Wd / 2 * sa, y1 - L * sa + Wd / 2 * ca)
    ctx.close_path()


def arrow2(ctx, p0, p1, both=False, color=RED, w=6.0):
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(ang), math.sin(ang)
    L, Wd = 22.0, 19.0
    xs1, ys1 = x1 - 0.8 * L * ca, y1 - 0.8 * L * sa
    xs0, ys0 = (x0 + 0.8 * L * ca, y0 + 0.8 * L * sa) if both else (x0, y0)
    for col, lw, g in (((1, 1, 1), w + 5, 2.5), (color, w, 0.0)):
        ctx.set_source_rgb(*col)
        ctx.set_line_width(lw)
        ctx.move_to(xs0, ys0)
        ctx.line_to(xs1, ys1)
        ctx.stroke()
        _tri(ctx, x1 + g * ca, y1 + g * sa, ang, L + 2 * g, Wd + 2 * g)
        ctx.fill()
        if both:
            _tri(ctx, x0 - g * ca, y0 - g * sa, ang + math.pi, L + 2 * g, Wd + 2 * g)
            ctx.fill()


def arrow3(ctx, cam, a, b, **kw):
    arrow2(ctx, cam.proj(a)[0], cam.proj(b)[0], **kw)


def curved_arrow(ctx, c, r, a0, a1, color=RED, w=6.0):
    """Arc from angle a0 to a1 (radians, screen coords), head at a1."""
    sgn = 1.0 if a1 > a0 else -1.0
    for col, lw in (((1, 1, 1), w + 5), (color, w)):
        ctx.set_source_rgb(*col)
        ctx.set_line_width(lw)
        ctx.new_path()
        if sgn > 0:
            ctx.arc(c[0], c[1], r, a0, a1 - 0.30)
        else:
            ctx.arc_negative(c[0], c[1], r, a0, a1 + 0.30)
        ctx.stroke()
    x1, y1 = c[0] + r * math.cos(a1), c[1] + r * math.sin(a1)
    tang = a1 + sgn * math.pi / 2
    for col, g in (((1, 1, 1), 2.5), (color, 0.0)):
        ctx.set_source_rgb(*col)
        _tri(ctx, x1 + g * math.cos(tang), y1 + g * math.sin(tang), tang, 22 + 2 * g, 18 + 2 * g)
        ctx.fill()


def _te(ctx, txt):
    xb, yb, w, h, xa, ya = ctx.text_extents(txt)
    return type("TE", (), dict(x_bearing=xb, y_bearing=yb, width=w, height=h))


def _font(ctx, size, bold=True):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def halo_text(ctx, x, y, txt, size=21, color=(0.1, 0.1, 0.1), bold=True):
    _font(ctx, size, bold)
    ctx.move_to(x, y)
    ctx.text_path(txt)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(6)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*color)
    ctx.fill()


def _rrect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def label(ctx, p, q, txt, size=20):
    """Dot at p, leader to q, text in a white box beside q (kept inside the image)."""
    W = ctx.get_target().get_width()
    H = ctx.get_target().get_height()
    p = np.asarray(p, float)[:2]
    q = np.asarray(q, float)[:2]
    _font(ctx, size)
    e = _te(ctx, txt)
    pad = 7
    bw, bh = e.width + 2 * pad, size + 2 * pad - 2
    right = q[0] >= p[0]
    bx = q[0] if right else q[0] - bw
    bx = min(max(bx, 6), W - 6 - bw)
    by = min(max(q[1] - bh / 2, 6), H - 6 - bh)
    for col, lw in (((1, 1, 1), 5.0), ((0.12, 0.12, 0.12), 2.0)):
        ctx.set_source_rgb(*col)
        ctx.set_line_width(lw)
        ctx.move_to(*p)
        ctx.line_to(min(max(q[0], bx), bx + bw), by + bh / 2)
        ctx.stroke()
    ctx.set_source_rgb(1, 1, 1)
    ctx.arc(p[0], p[1], 6, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgb(0.12, 0.12, 0.12)
    ctx.arc(p[0], p[1], 4, 0, 2 * math.pi)
    ctx.fill()
    _rrect(ctx, bx, by, bw, bh, 7)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.55, 0.55, 0.55)
    ctx.set_line_width(1.5)
    ctx.stroke()
    ctx.set_source_rgb(0.1, 0.1, 0.1)
    ctx.move_to(bx + pad - e.x_bearing, by + bh / 2 - e.height / 2 - e.y_bearing)
    ctx.show_text(txt)


def label3(ctx, cam, p, dq, txt, size=21):
    pp = cam.proj(p)[0]
    label(ctx, pp, pp[:2] + np.asarray(dq, float), txt, size)


def badge(ctx, p, txt, r=19, fill=RED):
    ctx.new_path()
    ctx.set_source_rgb(1, 1, 1)
    ctx.arc(p[0], p[1], r + 3, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgb(*fill)
    ctx.arc(p[0], p[1], r, 0, 2 * math.pi)
    ctx.fill()
    _font(ctx, r * 1.15)
    e = _te(ctx, txt)
    ctx.set_source_rgb(1, 1, 1)
    ctx.move_to(p[0] - e.width / 2 - e.x_bearing, p[1] - e.height / 2 - e.y_bearing)
    ctx.show_text(txt)


def tag(ctx, txt):
    """Big multiplier tag in the top-right corner (e.g. 'x3')."""
    W = ctx.get_target().get_width()
    _font(ctx, 40)
    e = _te(ctx, txt)
    w, h = e.width + 30, 58
    x0, y0 = W - w - 18, 16
    r = 14
    ctx.new_path()
    ctx.arc(x0 + w - r, y0 + r, r, -math.pi / 2, 0)
    ctx.arc(x0 + w - r, y0 + h - r, r, 0, math.pi / 2)
    ctx.arc(x0 + r, y0 + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()
    ctx.set_source_rgb(0.15, 0.15, 0.15)
    ctx.fill()
    ctx.set_source_rgb(1, 1, 1)
    ctx.move_to(x0 + 15 - e.x_bearing, y0 + h / 2 - e.height / 2 - e.y_bearing)
    ctx.show_text(txt)


def dashed(ctx, p0, p1, color=(1, 1, 1), w=2.5):
    ctx.set_source_rgb(*color)
    ctx.set_line_width(w)
    ctx.set_dash([12, 8])
    ctx.move_to(float(p0[0]), float(p0[1]))
    ctx.line_to(float(p1[0]), float(p1[1]))
    ctx.stroke()
    ctx.set_dash([])


# ----------------------------------------------------------------------------- steps
def step1():
    key = "B"
    info = S.ring_info(key)
    er, et = info["er"], info["et"]
    t_face = S.RING_SLIT / 2 + S.LUG_T
    o = er * info["rbolt"] + EZ * info["zbolt"]
    out = 16.0
    t_nut = t_face - S.NUT_M4_DEPTH + out
    nut = tr(nut_m4(pointy=True), Mf(np.cross(EZ, et), EZ, et, o + et * t_nut))
    items = [(RING[key], NEW, 1.0), (nut, HW, 1.0)]
    img, cam = FR.render(items, eye=(560, -430, 330), target=(8, -8, 9), size=PANEL, margin=1.22)

    def draw(ctx):
        arrow3(ctx, cam, o + et * (t_nut + 3.2 + 16) - EZ * 9, o + et * (t_face + 1.5) - EZ * 9)
        label3(ctx, cam, o + et * (t_nut + 1.6) + EZ * 2, (70, -110), tx('porca M4', 'M4 nut'))
        label3(ctx, cam, o + et * (t_face - 0.3) + EZ * 2.5 - er * 1.5, (-60, -150), tx('sextavado da orelha', 'hex pocket in the ear'))
        tag(ctx, "×3")
    return overlay(img, draw), (tx('Porca M4 nos anéis', 'M4 nuts into the rings'),
            tx('Encaixe uma porca M4 no sextavado da orelha de cada anel (A, B e C). Se ficar folgada, prenda com um pingo de super bonder.', 'Press an M4 nut into the hex pocket in the ear of each ring (A, B and C). If it is loose, hold it with a drop of super glue.'))


def step2():
    lift = 34.0
    b = tr(bolt_m4(pointy=True), T((0, 0, S.KNOB_UNDERHEAD + lift)))
    items = [(KNOB, NEW, 1.0), (b, HW, 1.0)]
    img, cam = FR.render(items, eye=(420, -520, 380), target=(0, 0, 24), size=PANEL, margin=1.55)

    def draw(ctx):
        arrow3(ctx, cam, (15, 0, S.KNOB_UNDERHEAD + lift - 2), (15, 0, S.KNOB_H + 3))
        label3(ctx, cam, (-1.5, 0, S.KNOB_UNDERHEAD + lift - 12), (-120, -40), "M4 × 25")
        label3(ctx, cam, (-8.5, 0, S.KNOB_H - 3), (-90, 70), tx('lado largo', 'wide side'))
        tag(ctx, "×3")
    return overlay(img, draw), (tx('Parafuso nos knobs', 'Bolts into the knobs'),
            tx('Enfie um M4 × 25 em cada knob pelo lado largo: a cabeça sextavada fica presa por dentro e a rosca sai pela haste. Um pingo de super bonder segura no lugar.', 'Push an M4 × 25 bolt into each knob from the wide side: the hex head locks inside and the thread comes out through the stem. A drop of super glue keeps it in place.'))


def mast_insert(outer, inner_list, title, text):
    zc = collapsed_z()
    zi0 = -55.0 if outer != "A" else -60.0
    k0 = inner_list[0]
    items = [(tr(TUBE[k0], t=(0, 0, zi0)), NEW, 1.0)]
    zcur = zi0
    prev = k0
    for k in inner_list[1:]:
        zcur += zc[k] - zc[prev]
        prev = k
        items.append((tr(TUBE[k], t=(0, 0, zcur)), DARK, 1.0))
    items.append((TUBE[outer], GRAY, 0.40))
    rr = (40.0 if outer == "A" else S.OD[outer] / 2 + 12)
    img, cam = render_tilt(items, (480, -650, 260), (0, 0, 50), -33.0, size=PANEL, margin=1.06,
                           extra_points=[(rr + 12, 0, zi0 - 14), (-rr - 30, 0, zi0)])

    def draw(ctx):
        arrow3(ctx, cam, (rr, 0, zi0 - 10), (rr, 0, zi0 + 80))
        label3(ctx, cam, (-S.FLANGE_OD[k0] / 2, 0, zi0 + 4), (-30, 70), tx(f"flange do {k0}", f"flange of {k0}"))
        label3(ctx, cam, (-S.OD[outer] / 2, 0, S.L[outer] - 10), (-40, -50), tx(f"tubo {outer}", f"tube {outer}"))
        label3(ctx, cam, (-S.OD[k0] / 2, 0, -12), (-70, 30), tx(f"tubo {k0}", f"tube {k0}"))
        p = cam.proj((rr + 3, 0, zi0 + 20))[0]
        label(ctx, p, p[:2] + np.array([45.0, 35.0]), tx('entra por baixo', 'goes in from below'))
    return overlay(img, draw), (title, text)


def step3():
    return mast_insert("C", ["D"], tx('Tubo D por dentro do C', 'Tube D into tube C'),
                       tx('Passe o tubo D por BAIXO do C, ponta fina primeiro, e empurre até sair em cima. A flange do D fica presa dentro do C: ele não sai mais por cima.', 'Push tube D into C from BELOW, thin end first, until it comes out at the top. The flange of D stays trapped inside C: it can no longer come out the top.'))


def step4():
    return mast_insert("B", ["C", "D"], tx('Tubo C por dentro do B', 'Tube C into tube B'),
                       tx('Do mesmo jeito: passe o C (já com o D dentro) por BAIXO do B, até sair em cima. A flange do C fica presa dentro do B.', 'Same thing: push C (with D inside) into B from BELOW until it comes out at the top. The flange of C stays trapped inside B.'))


def step5():
    return mast_insert("A", ["B", "C", "D"], tx('Tubo B por dentro do A', 'Tube B into tube A'),
                       tx('Passe o B (com C e D dentro) por BAIXO do tubo A, entrando pelo fundo do hub, até sair em cima. Os 4 tubos agora estão encaixados.', 'Push B (with C and D inside) into tube A from BELOW, through the bottom of the hub, until it comes out at the top. All 4 tubes are now nested.'))


def mast_items(ext, ring_cols=None, ring_lift=None, knobs=(), knob_out=0.0):
    z = partial_z(ext)
    items = [(tr(TUBE[k], t=(0, 0, z[k])), GRAY, 1.0) for k in "ABCD"]
    rz = {k: ring_z(k, z[k]) for k in "ABC"}
    for k, col in (ring_cols or {}).items():
        items.append((tr(RING[k], t=(0, 0, rz[k] + (ring_lift or {}).get(k, 0.0))), col, 1.0))
    for k in knobs:
        kk, bb = knob_with_bolt(k, rz[k], out=knob_out)
        items += [(kk, NEW, 1.0), (bb, HW, 1.0)]
    return items, z, rz


def step6():
    lift = {"A": 34.0, "B": 34.0, "C": 34.0}
    items, z, rz = mast_items(0.35, ring_cols={k: NEW for k in "ABC"}, ring_lift=lift)
    img, cam = FR.render(items, eye=(560, -600, 330), target=(0, 0, 150), size=PANEL, margin=1.06)

    def draw(ctx):
        for i, k in enumerate("ABC"):
            ri, ro = S.ring_dims(k)
            x = ro + 16
            arrow3(ctx, cam, (x, 0, rz[k] + lift[k] + S.RING_H - 2), (x, 0, rz[k] + S.RING_H * 0.55))
            p = cam.proj((x, 0, rz[k] + lift[k] + S.RING_H + 4))[0]
            badge(ctx, p[:2] + np.array([34.0, -4.0]), str(i + 1))
        tag(ctx, "A → B → C")
    return overlay(img, draw), (tx('Anéis de trava', 'Lock rings'),
            tx('Desça os anéis por cima, nesta ordem: 1 = anel A (o maior), 2 = anel B, 3 = anel C. Empurre cada um sobre o ressalto do topo do seu tubo até estalar no canal. O anel gira: deixe as orelhas para trás.', 'Slide the rings down from the top in this order: 1 = ring A (the largest), 2 = ring B, 3 = ring C. Push each one over the ridge at the top of its tube until it snaps into the groove. The ring can turn: leave the ears at the back.'))


def step7():
    out = 24.0
    items, z, rz = mast_items(0.35, ring_cols={k: DARK for k in "ABC"}, knobs="ABC", knob_out=out)
    zcut = rz["A"] - 22
    items = [(clip_below(m, zcut), c, a) for m, c, a in items]
    img, cam = FR.render(items, eye=(-560, -620, 300), target=(0, -10, 150), size=PANEL, margin=1.06)

    def draw(ctx):
        for k in "ABC":
            info = S.ring_info(k)
            er, et = info["er"], info["et"]
            c = er * info["rbolt"] + EZ * (info["zbolt"] + rz[k]) + et * info["t_knob_face"]
            arrow3(ctx, cam, c - et * (out + S.KNOB_H + 18) + EZ * 15, c - et * 2 + EZ * 15)
        c = S.ring_info("A")
        p = c["er"] * c["rbolt"] + EZ * (c["zbolt"] + rz["A"]) + c["et"] * (c["t_knob_face"] - out - 10)
        label3(ctx, cam, p - EZ * 8, (-30, 110), tx('lado sem porca', 'side without nut'))
    return overlay(img, draw), (tx('Knobs nos anéis', 'Knobs onto the rings'),
            tx('Rosqueie um knob em cada anel, pelo lado sem porca: o parafuso atravessa as duas orelhas e pega na porca. Deixe frouxo por enquanto.', 'Screw a knob into each ring from the side without the nut: the bolt passes through both ears and catches the nut. Leave them loose for now.'))


def head_cut_items(zt, lift_head, with_bolt=False):
    z = partial_z(0.35)
    return [(clip_below(tr(TUBE["D"], t=(0, 0, z["D"])), zt - 62), GRAY, 1.0)]


def step8():
    z = partial_z(0.35)
    zt = z["D"] + S.L["D"]
    hb = zt - S.SOCKET_DEPTH
    lift = 36.0
    zc = hb + lift + S.SOCKET_DEPTH / 2
    items = head_cut_items(zt, lift)
    items.append((tr(HEAD, t=(0, 0, hb + lift)), NEW, 1.0))
    xb = S.SIDE_FLAT_X + 26.0
    items.append((tr(bolt_m4(), Mf(EY, EZ, EX, (xb, 0, zc))), HW, 1.0))         # shank toward -X
    xn = -S.SIDE_FLAT_X - 22.0
    items.append((tr(nut_m4(pointy=True), Mf(-EZ, EY, EX, (xn, 0, zc))), HW, 1.0))
    img, cam = FR.render(items, eye=(520, 470, 300), target=(0, 0, zt + 10), size=PANEL, margin=1.04)

    def draw(ctx):
        arrow3(ctx, cam, (0, -24, hb + lift - 4), (0, -24, hb + 8))
        arrow3(ctx, cam, (xb + 6, 0, zc + 11), (S.SIDE_FLAT_X + 4, 0, zc + 11))
        arrow3(ctx, cam, (xn - 16, 0, zc - 11), (-S.SIDE_FLAT_X - 3, 0, zc - 11))
        label3(ctx, cam, (xb - 12, 0, zc - 1.5), (-40, 100), "M4 × 25")
        label3(ctx, cam, (xn + 1.6, 0, zc - 4), (40, 100), tx('porca M4', 'M4 nut'))
        label3(ctx, cam, (0, 8, zt - 30), (110, 40), tx('tubo D', 'tube D'))
    return overlay(img, draw), (tx('Cabeça no tubo D', 'Head onto tube D'),
            tx('Encaixe a ponta do tubo D no furo de baixo da cabeça e gire até os furos alinharem. Porca M4 no sextavado de um lado, M4 × 25 pelo outro. Aperte com chave 7 mm.', 'Fit the top of tube D into the hole under the head and turn it until the holes line up. M4 nut in the hex pocket on one side, M4 × 25 from the other. Tighten with a 7 mm wrench.'))


def step9():
    hb = 0.0
    zc = hb + S.HEAD_ZH
    yf = S.HEAD_YF
    zt = hb + S.SOCKET_DEPTH
    items = [(tr(HEAD, t=(0, 0, hb)), GRAY, 1.0),
             (clip_below(tr(TUBE["D"], t=(0, 0, zt - S.L["D"])), zt - 40), GRAY, 1.0),
             (tr(bolt_m4(), Mf(EY, EZ, EX, (S.SIDE_FLAT_X, 0, hb + S.SOCKET_DEPTH / 2))), DARK, 1.0)]
    ym = yf - S.MAG_POCKET + 26.0                         # magnet pulled 26 mm out of its recess
    items.append((tr(pot_magnet(), Mf(EX, -EZ, EY, (0, ym, zc))), STEEL, 1.0))
    ys = ym + S.MAG_T + 30.0
    items.append((tr(csk_m5(), Mf(EX, -EZ, EY, (0, ys, zc))), HW, 1.0))
    yn = S.HEAD_YB - 24.0
    items.append((tr(nut_m5(), Mf(EX, -EZ, EY, (0, yn, zc))), HW, 1.0))
    img, cam = FR.render(items, eye=(650, 170, 230), target=(0, 15, zc - 5), size=PANEL, margin=1.08)

    def draw(ctx):
        arrow3(ctx, cam, (0, ym + 4, zc + 23), (0, yf + 2, zc + 23))
        arrow3(ctx, cam, (0, ys - 4, zc + 12), (0, ym + S.MAG_T + 3, zc + 12))
        arrow3(ctx, cam, (0, yn - 4, zc + 12), (0, S.HEAD_YB - 2, zc + 12))
        label3(ctx, cam, (0, ym + 4, zc - 14), (25, 120), tx('ímã Ø32 (escareado para fora)', 'Ø32 magnet (countersink out)'))
        label3(ctx, cam, (0, ys - 14, zc - 1.5), (20, -150), tx('M5 × 25 cabeça chata', 'M5 × 25 flat head'))
        label3(ctx, cam, (0, yn + 2, zc - 4), (-20, 110), tx('porca M5', 'M5 nut'))
    return overlay(img, draw), (tx('Ímã na cabeça', 'Magnet into the head'),
            tx('Empurre a porca M5 pelo sextavado de trás até o fundo. Coloque o ímã no rebaixo da frente, escareado para fora, e aperte o M5 × 25 pela frente. (Opcional: cole o pad de TPU na face do ímã.)', 'Push the M5 nut into the hex hole at the back, all the way in. Put the magnet in the front recess, countersink facing out, and tighten the M5 × 25 from the front. (Optional: glue the TPU pad onto the magnet face.)'))


def step10():
    items = [(TUBE["A"], GRAY, 1.0)]
    for az in (210.0, 330.0):
        M, _, _, _ = leg_M(az, S.TH_OPEN)
        items.append((tr(LEG, M), DARK, 1.0))
    Ml, P, er, et = leg_M(90.0, S.TH_OPEN)
    items.append((tr(LEG, Ml), NEW, 1.0))
    # bolt head on the +et side (plain face); nyloc nut on the -et side (hex recess)
    xb = S.CLEVIS_HALF + 22.0
    items.append((tr(bolt_m4(), Mf(np.cross(EZ, et), EZ, et, P + et * xb)), HW, 1.0))
    xn = S.CLEVIS_HALF - 2.0 + 22.0
    items.append((tr(nyloc_m4(pointy=True), Mf(np.cross(EZ, -et), EZ, -et, P - et * xn)), HW, 1.0))
    img, cam = FR.render(items, eye=P + np.array([170.0, 600.0, 330.0]), target=P + np.array([0.0, 22.0, -22.0]),
                         size=PANEL, ortho_height=150)

    def draw(ctx):
        arrow3(ctx, cam, P + et * (xb + 9) + EZ * 10, P + et * (S.CLEVIS_HALF + 2) + EZ * 10)
        arrow3(ctx, cam, P - et * (xn + 13) + EZ * 10, P - et * (S.CLEVIS_HALF + 2) + EZ * 10)
        label3(ctx, cam, P + et * (xb - 12) - EZ * 1.5, (30, -95), "M4 × 25")
        label3(ctx, cam, P - et * (xn + 1.7) - EZ * 3, (-20, -100), tx('parlock M4', 'M4 nyloc nut'))
        tag(ctx, "×3")
    main = overlay(img, draw)

    # detail: silicone bumper on the flat face of the tip
    c, s_ = math.cos(S.TH_OPEN), math.sin(S.TH_OPEN)
    foot = (Ml @ np.array([S.LEG_L, 0, S.LEG_T / 2, 1.0]))[:3]
    nrm = Ml[:3, :3] @ np.array([c, -s_, 0.0])
    bump = tr(bumper(), Mf(EX, np.cross(nrm, EX), nrm, foot + nrm * 11))
    sub_items = [(tr(LEG, Ml), NEW, 1.0), (bump, (225, 225, 215), 1.0)]
    simg, scam = FR.render(sub_items, eye=foot + np.array([600.0, -60.0, 120.0]), target=foot + np.array([0, -8.0, -4.0]),
                           size=(330, 250), ortho_height=46)

    def sdraw(ctx):
        arrow3(ctx, scam, foot + nrm * 22 + EY * 8, foot + nrm * 2.5 + EY * 8)
        label3(ctx, scam, foot + nrm * 12.2 - EY * 3.5, (-25, 35), tx('pé de silicone', 'silicone bumper'))
    sub = overlay(simg, sdraw)
    inset(main, sub, (16, PANEL[1] - sub.height - 16))
    return main, (tx('Pernas e pés', 'Legs and feet'),
            tx('Cada perna entre as orelhas do hub: M4 × 25 pela face lisa e a parlock no lado do rebaixo sextavado. Aperte até a perna ficar firme, mas ainda abrindo com a mão. Cole um pé de silicone na face plana da ponta de cada perna.', 'Each leg goes between the ears of the hub: M4 × 25 from the plain face, nyloc nut on the side with the hex recess. Tighten until the leg is firm but still opens by hand. Stick a silicone bumper on the flat face at the tip of each leg.'))


def step11():
    mon = box(355, 9.3, 220, (0, 4.65, 0))
    vhb = box(40, 1.0, 40, (0, -36.5, 0))
    items = [(mon, (62, 64, 70), 1.0), (vhb, (232, 220, 186), 1.0),
             (tr(washer_m12(), Mf(EX, EZ, -EY, (0, -68, 0))), HW, 1.0)]
    img, cam = FR.render(items, eye=(-330, -760, 260), target=(0, 0, 0), size=PANEL, margin=1.06)

    def draw(ctx):
        dashed(ctx, cam.proj((-177.5, -0.1, 0))[0], cam.proj((177.5, -0.1, 0))[0])
        dashed(ctx, cam.proj((0, -0.1, -110))[0], cam.proj((0, -0.1, 110))[0])
        p0, p1 = cam.proj((0, -100, 0))[0], cam.proj((0, -0.1, 0))[0]
        dashed(ctx, p0, p1, color=(0.86, 0.12, 0.12), w=3)
        arrow3(ctx, cam, (0, -66, 40), (0, -3, 40))
        label3(ctx, cam, (24, -70, 0), (90, -80), tx('arruela larga M12', 'wide M12 washer'))
        label3(ctx, cam, (-18, -37, -18), (-60, 120), tx('fita VHB', 'VHB tape'))
        label3(ctx, cam, (0, -0.1, -60), (150, 60), tx('centro da traseira', 'center of the back'))
    return overlay(img, draw), (tx('Arruela no monitor', 'Washer on the monitor'),
            tx('Limpe a traseira com álcool isopropílico. Cole a arruela com a fita VHB bem no centro (fora da parte móvel do kickstand), pressione 30 s e espere 24 h antes de pendurar.', 'Clean the back of the monitor with isopropyl alcohol. Stick the washer with VHB tape right in the center (away from the moving part of the kickstand), press for 30 s and wait 24 h before hanging the monitor.'))


def step12():
    items = []
    for f in sorted(glob.glob(os.path.join(OUTD, "_render", "open__*.stl"))):
        items.append((trimesh.load(f), GRAY, 1.0))
    mz = REPORT["magnet_max"]
    y0 = S.HEAD_YF - S.MAG_POCKET + S.MAG_T + 3.0
    items.append((box(355, 9.3, 220, (0, y0 + 4.65, mz)), (60, 62, 68), 1.0))
    items.append((box(343, 0.6, 196, (0, y0 + 9.3 + 0.3, mz + 4)), (52, 72, 104), 1.0))
    img, cam = FR.render(items, eye=(-430, 700, 300), target=(0, 0, 280), size=PANEL, margin=1.04)
    zo = REPORT["z_open"]

    def draw(ctx):
        zB = zo["B"] + S.L["B"]
        zr = ring_z("B", zo["B"]) + S.RING_H / 2
        info = S.ring_info("B")
        kc = info["er"] * info["rbolt"] + EZ * zr + info["et"] * (info["t_knob_face"] - S.KNOB_H - 2)
        kp = cam.proj(kc)[0]
        curved_arrow(ctx, kp, 30, -2.2, 1.0)
        label(ctx, kp[:2] + np.array([-24.0, 20.0]), kp[:2] + np.array([-70.0, 80.0]), tx('afrouxe / aperte', 'loosen / tighten'))
        a = cam.proj((-50, -100, zo["B"] + 40))[0]
        b = cam.proj((-50, -100, zo["D"] + 60))[0]
        arrow2(ctx, a, b, both=True)
        halo_text(ctx, a[0] + 16, (a[1] + b[1]) / 2, tx('altura', 'height'), 22)
        label3(ctx, cam, (0, 128, 2), (40, 50), tx('uma perna para frente', 'one leg forward'))
    return overlay(img, draw), (tx('Pronto: como usar', 'Done: how to use'),
            tx('Abra as pernas até o batente, com uma perna para frente, embaixo da tela. Altura: afrouxe o knob, suba ou desça e aperte. Para tirar o monitor, deslize ou gire a tela em vez de puxar reto. Retrato: ímã a 25 cm ou mais.', 'Open the legs to the stop, with one leg forward, under the screen. Height: loosen the knob, slide up or down and tighten. To remove the monitor, slide or twist it off instead of pulling straight. Portrait: magnet at 25 cm or higher.'))


# ----------------------------------------------------------------------------- sheets
def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def panel(num, img, title, text):
    W, H = PANEL
    top, cap_h = 92, 182
    P = Image.new("RGB", (W, top + H + cap_h), (255, 255, 255))
    d = ImageDraw.Draw(P)
    d.ellipse((20, 18, 80, 78), fill=NEW)
    fnum = ImageFont.truetype(FB, 32)
    s = str(num)
    d.text((50 - d.textlength(s, font=fnum) / 2, 28), s, font=fnum, fill=(255, 255, 255))
    d.text((98, 28), title, font=ImageFont.truetype(FB, 31), fill=(25, 25, 25))
    P.paste(img, (0, top))
    fc = ImageFont.truetype(FN, 23)
    y = top + H + 10
    lines = wrap(d, text, fc, W - 46)
    assert len(lines) <= 5, (title, lines)
    for line in lines:
        d.text((23, y), line, font=fc, fill=(45, 45, 45))
        y += 32
    d.rectangle((0, 0, P.width - 1, P.height - 1), outline=(214, 214, 208), width=2)
    return P


def sheet(title, subtitle, panels, fname, cols=3):
    pw, ph = panels[0].size
    gap = 26
    rows = math.ceil(len(panels) / cols)
    Wt = cols * pw + (cols + 1) * gap
    Ht = 140 + rows * ph + (rows + 1) * gap
    Sh = Image.new("RGB", (Wt, Ht), (243, 243, 239))
    d = ImageDraw.Draw(Sh)
    d.text((gap + 4, 30), title, font=ImageFont.truetype(FB, 46), fill=(25, 25, 25))
    d.text((gap + 6, 92), subtitle, font=ImageFont.truetype(FN, 26), fill=(85, 85, 85))
    for i, p in enumerate(panels):
        r, c = divmod(i, cols)
        Sh.paste(p, (gap + c * (pw + gap), 140 + gap + r * (ph + gap)))
    Sh.save(os.path.join(OUT, fname))
    return Sh


def parts_scene(Wt):
    """All printed parts, assembled orientation, one scale."""
    row1 = [(tx("tubo A + hub", "tube A + hub"), TUBE["A"], "1"), (tx("tubo B", "tube B"), TUBE["B"], "2"),
            (tx("tubo C", "tube C"), TUBE["C"], "3"), (tx("tubo D", "tube D"), TUBE["D"], "4"),
            (tx("cabeça", "head"), HEAD, "5"), (tx("pad TPU (opcional)", "TPU pad (optional)"), PAD, "8")]
    leg_flat = tr(LEG, Mf(EX, EZ, -EY))
    row2 = [(tx("perna", "leg"), leg_flat, "6", "×3"), ("knob", KNOB, "7", "×3"), (tx("anel A", "ring A"), RING["A"], "9"),
            (tx("anel B", "ring B"), RING["B"], "10"), (tx("anel C", "ring C"), RING["C"], "11")]
    items, labs = [], []
    gap = 30.0

    def lay(row, y):
        widths = [m.bounds[1][0] - m.bounds[0][0] for _, m, *_ in row]
        x = -(sum(widths) + gap * (len(row) - 1)) / 2
        for (name, m, num, *mult), w in zip(row, widths):
            b = m.bounds
            mm = tr(m, t=(x - b[0][0], y - (b[0][1] + b[1][1]) / 2, -b[0][2]))
            items.append((mm, GRAY if num != "8" else (120, 120, 125), 1.0))
            labs.append((f"{num}  {name}" + (f"  {mult[0]}" if mult else ""), np.array([x + w / 2, y - 40, 0.0])))
            x += w + gap
    lay(row1, 0.0)
    lay(row2, -150.0)
    img, cam = FR.render(items, eye=(0, -900, 420), target=(0, -75, 40), size=(Wt, 1000), margin=1.05,
                         extra_points=[l[1] - np.array([0, 30, 0]) for l in labs])
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FB, 25)
    for txt, p in labs:
        q = cam.proj(p)[0]
        w = d.textlength(txt, font=f)
        d.text((q[0] - w / 2, q[1] - 6), txt, font=f, fill=(30, 30, 30))
    return img


def hardware_sheet():
    hw = [
        (tx("7× parafuso M4 × 25", "7× M4 × 25 bolt"), tx("cabeça sextavada", "hex head"), bolt_m4(), HW, True),
        (tx("4× porca M4", "4× M4 nut"), tx("sextavada comum", "regular hex"), nut_m4(), HW, False),
        (tx("3× porca parlock M4", "3× M4 nyloc nut"), tx("com anel de nylon", "nylon insert"), nyloc_m4(), HW, False),
        (tx("1× parafuso M5 × 25", "1× M5 × 25 screw"), tx("cabeça chata", "flat (countersunk) head"), csk_m5(), HW, True),
        (tx("1× porca M5", "1× M5 nut"), tx("sextavada", "hex"), nut_m5(), HW, False),
        (tx("1× ímã com copo Ø32", "1× Ø32 pot magnet"), tx("furo escareado M5", "M5 countersunk hole"), pot_magnet(), STEEL, False),
        (tx("1× arruela larga M12", "1× wide M12 washer"), tx("aço zincado Ø44", "zinc-plated steel, Ø44"), washer_m12(), HW, False),
        (tx("3× pé de silicone Ø8", "3× Ø8 silicone bumper"), tx("adesivo", "self-adhesive"), bumper(), (232, 232, 224), False),
        (tx("fita dupla face VHB", "VHB double-sided tape"), "3M 4910", box(40, 40, 1.0, (0, 0, 0.5)), (232, 220, 186), False),
    ]
    cells = []
    cw, chh = 420, 330
    for name, sub, m, col, lay in hw:
        mm = tr(m, Mf(EY, EZ, EX)) if lay else m
        img, _ = FR.render([(mm, col, 1.0)], eye=(300, -420, 260), target=mm.bounds.mean(axis=0),
                           size=(cw, 240), margin=1.5)
        c = Image.new("RGB", (cw, chh), (255, 255, 255))
        c.paste(img, (0, 0))
        d = ImageDraw.Draw(c)
        f1, f2 = ImageFont.truetype(FB, 24), ImageFont.truetype(FN, 21)
        d.text((cw / 2 - d.textlength(name, font=f1) / 2, 248), name, font=f1, fill=(25, 25, 25))
        d.text((cw / 2 - d.textlength(sub, font=f2) / 2, 282), sub, font=f2, fill=(95, 95, 95))
        d.rectangle((0, 0, cw - 1, chh - 1), outline=(220, 220, 214), width=2)
        cells.append(c)
    Wt = 2384
    pimg = parts_scene(Wt - 52)
    cols = 5
    rows = math.ceil(len(cells) / cols)
    gx = (Wt - cols * cw) // (cols + 1)
    y_parts = 200
    y_hw = y_parts + pimg.height + 40
    Ht = y_hw + 60 + rows * (chh + 24) + 150
    Sh = Image.new("RGB", (Wt, Ht), (243, 243, 239))
    d = ImageDraw.Draw(Sh)
    d.text((30, 30), tx('Montagem do suporte — o que você precisa', 'Stand assembly — what you need'), font=ImageFont.truetype(FB, 46), fill=(25, 25, 25))
    d.text((32, 92), tx('Folha 1 de 3  •  peças impressas (na posição de montagem) e ferragens (fora de escala)', 'Sheet 1 of 3  •  printed parts (in assembly orientation) and hardware (not to scale)'),
           font=ImageFont.truetype(FN, 26), fill=(85, 85, 85))
    d.text((30, 150), tx('Peças impressas', 'Printed parts'), font=ImageFont.truetype(FB, 34), fill=NEW)
    Sh.paste(pimg, (26, y_parts))
    d.text((30, y_hw), tx('Ferragens', 'Hardware'), font=ImageFont.truetype(FB, 34), fill=NEW)
    for i, c in enumerate(cells):
        r, k = divmod(i, cols)
        n_in_row = min(cols, len(cells) - r * cols)
        gx_r = (Wt - n_in_row * cw) // (n_in_row + 1)
        Sh.paste(c, (gx_r + k * (cw + gx_r), y_hw + 60 + r * (chh + 24)))
    yt = y_hw + 60 + rows * (chh + 24) + 16
    d.text((30, yt), tx('Ferramentas: chave 7 mm (ou alicate), chave Phillips, super bonder, álcool isopropílico.', 'Tools: 7 mm wrench (or pliers), Phillips screwdriver, super glue, isopropyl alcohol.'),
           font=ImageFont.truetype(FN, 28), fill=(40, 40, 40))
    d.text((30, yt + 46), tx('Cores nos passos:  laranja = peça impressa que você está colocando  •  azul = ferragem  •  cinza = já montado  •  seta vermelha = movimento', 'Colors in the steps:  orange = printed part being added  •  blue = hardware  •  gray = already assembled  •  red arrow = movement'), font=ImageFont.truetype(FN, 25), fill=(85, 85, 85))
    Sh.save(os.path.join(OUT, tx("1_pecas_e_ferragens.png", "1_parts_and_hardware.png")))
    return Sh


STEPS = [step1, step2, step3, step4, step5, step6, step7, step8, step9, step10, step11, step12]

if __name__ == "__main__":
    import sys
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    langs = [a for a in sys.argv[1:] if not a.isdigit()] or ["en", "pt-br"]
    for lang in langs:
        set_lang(lang)
        pdir = os.path.join(OUTD, "guide_panels", lang)
        os.makedirs(pdir, exist_ok=True)
        panels = []
        for i, fn in enumerate(STEPS):
            if only and (i + 1) not in only:
                continue
            img, (t, txt) = fn()
            p = panel(i + 1, img, t, txt)
            p.save(os.path.join(pdir, f"step_{i + 1:02d}.png"))
            panels.append(p)
            print(lang, "ok", i + 1, t)
        if not only:
            hardware_sheet()
            sheet(tx("Montagem — passos 1 a 6", "Assembly — steps 1 to 6"),
                  tx("Folha 2 de 3  •  preparar as peças e encaixar os tubos", "Sheet 2 of 3  •  prepare the parts and nest the tubes"),
                  panels[:6], tx("2_passos_1-6.png", "2_steps_1-6.png"))
            sheet(tx("Montagem — passos 7 a 12", "Assembly — steps 7 to 12"),
                  tx("Folha 3 de 3  •  travas, cabeça, ímã, pernas e monitor", "Sheet 3 of 3  •  locks, head, magnet, legs and monitor"),
                  panels[6:], tx("3_passos_7-12.png", "3_steps_7-12.png"))
    print("done")
