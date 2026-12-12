"""Simple numpy z-buffer renderer for preview images (no OpenGL needed)."""
import os, glob
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build")
REN = os.path.join(OUT, "_render")

COLORS = {
    "tube_A": (52, 58, 64), "tube_B": (73, 80, 87), "tube_C": (95, 102, 110), "tube_D": (120, 127, 135),
    "head": (40, 44, 48), "leg": (60, 66, 72), "knob": (224, 122, 38), "ring": (224, 122, 38), "monitor": (30, 30, 34),
    "magnet": (190, 190, 196), "screen": (40, 80, 140),
}


def look_at(eye, target, up=(0, 0, 1)):
    eye, target, up = map(lambda v: np.asarray(v, float), (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f


def render(meshes, eye, target, size=(1200, 1400), fov_scale=None, bg=(246, 246, 244),
           light=(0.4, -0.6, 0.8), ortho_height=None, shadow_plane=True, outline=True):
    """meshes: list of (trimesh, rgb, alpha). Returns PIL image. Orthographic projection."""
    W, H = size
    r, u, f = look_at(eye, target)
    light = np.asarray(light, float)
    light /= np.linalg.norm(light)
    allv = np.vstack([m.vertices for m, _, _ in meshes])
    rel = allv - np.asarray(target)
    xs, ys = rel @ r, rel @ u
    if ortho_height is None:
        span = max(xs.max() - xs.min(), (ys.max() - ys.min()) * W / H) * 1.08
        scale = W / span
        cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
    else:
        scale = H / ortho_height
        cx, cy = 0, 0
    img = np.zeros((H, W, 3), float)
    img[:] = np.array(bg) / 255.0
    zbuf = np.full((H, W), np.inf)
    idbuf = np.full((H, W), -1, int)
    overlay = []  # translucent layers drawn after
    opaque = [(m, c, a) for (m, c, a) in meshes if a >= 1.0]
    transl = [(m, c, a) for (m, c, a) in meshes if a < 1.0]

    def raster(mesh, color, alpha, mid, write_z=True):
        V = mesh.vertices - np.asarray(target)
        px = (V @ r - cx) * scale + W / 2
        py = H / 2 - (V @ u - cy) * scale
        pz = V @ f
        F = mesh.faces
        N = mesh.face_normals
        # back-face culling (ortho): normal facing camera has n.f < 0
        vis = (N @ f) < 0.02
        lam = np.clip(N @ light, 0, 1)
        rim = np.clip(-(N @ f), 0, 1)
        shade = 0.38 + 0.55 * lam + 0.12 * rim
        col = np.clip(np.outer(shade, np.array(color) / 255.0), 0, 1)
        tri_x, tri_y, tri_z = px[F], py[F], pz[F]
        for i in np.where(vis)[0]:
            x0, x1, x2 = tri_x[i]
            y0, y1, y2 = tri_y[i]
            minx = max(int(np.floor(min(x0, x1, x2))), 0)
            maxx = min(int(np.ceil(max(x0, x1, x2))), W - 1)
            miny = max(int(np.floor(min(y0, y1, y2))), 0)
            maxy = min(int(np.ceil(max(y0, y1, y2))), H - 1)
            if minx > maxx or miny > maxy:
                continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
            w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any():
                continue
            z = w0 * tri_z[i][0] + w1 * tri_z[i][1] + w2 * tri_z[i][2]
            sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
            upd = inside & (z < sub_z)
            if not upd.any():
                continue
            sub_img = img[miny:maxy + 1, minx:maxx + 1]
            if alpha >= 1.0:
                sub_img[upd] = col[i]
                sub_z[upd] = z[upd]
                idbuf[miny:maxy + 1, minx:maxx + 1][upd] = mid
            else:
                sub_img[upd] = sub_img[upd] * (1 - alpha) + col[i] * alpha

    for k, (m, c, a) in enumerate(opaque):
        raster(m, c, a, k)
    # translucent: sort far to near by centroid depth
    transl.sort(key=lambda t: -np.mean((t[0].vertices - np.asarray(target)) @ f))
    for m, c, a in transl:
        raster(m, c, a, -2, write_z=False)
    if outline:
        e = np.zeros((H, W), bool)
        e[:, 1:] |= idbuf[:, 1:] != idbuf[:, :-1]
        e[1:, :] |= idbuf[1:, :] != idbuf[:-1, :]
        zb = np.where(np.isfinite(zbuf), zbuf, 1e9)
        dz = np.zeros((H, W))
        dz[:, 1:] = np.maximum(dz[:, 1:], np.abs(zb[:, 1:] - zb[:, :-1]))
        dz[1:, :] = np.maximum(dz[1:, :], np.abs(zb[1:, :] - zb[:-1, :]))
        e |= dz > (6.0)
        img[e] = img[e] * 0.35
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)), (r, u, f, scale, cx, cy, W, H, target)


def color_for(name):
    for k, v in COLORS.items():
        if name.startswith(k):
            return v
    return (90, 90, 90)


def load_pose(pose):
    meshes = []
    for fpath in sorted(glob.glob(os.path.join(REN, f"{pose}__*.stl"))):
        name = os.path.basename(fpath).split("__")[1][:-4]
        meshes.append((name, trimesh.load(fpath)))
    return meshes


def monitor_mesh(center_z, y_back=20.0, w=355, h=220, t=9.3):
    box = trimesh.creation.box(extents=(w, t, h))
    box.apply_translation((0, y_back + t / 2, center_z))
    screen = trimesh.creation.box(extents=(w - 12, 0.6, h - 14))
    screen.apply_translation((0, y_back + t + 0.3, center_z + 2))
    return box, screen


def magnet_mesh(center_z, y_front):
    c = trimesh.creation.cylinder(radius=16, height=7, sections=64)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))
    c.apply_translation((0, y_front - 3.5 + 1.0, center_z))
    return c


def ground(size=330, z=-0.5):
    g = trimesh.creation.box(extents=(size, size, 1.0))
    g.apply_translation((0, 0, z))
    return g


def label(img, text, xy, size=30, color=(30, 30, 30)):
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        font = ImageFont.load_default()
    d.text(xy, text, fill=color, font=font)
    return img
