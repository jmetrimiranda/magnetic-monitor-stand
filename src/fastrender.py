"""Fast orthographic renderer: numpy for projection/shading, C for rasterization."""
import os, ctypes, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SO = os.path.join(HERE, "librast.so")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(os.path.join(HERE, "rast.c")):
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC",
                           "-o", SO, os.path.join(HERE, "rast.c")])
_lib = ctypes.CDLL(SO)
_f = ctypes.POINTER(ctypes.c_float)
_u8 = ctypes.POINTER(ctypes.c_ubyte)
_i = ctypes.POINTER(ctypes.c_int)
_lib.raster.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, _f, _u8, _f, _u8, _i, ctypes.c_int, ctypes.c_float]


def look_at(eye, target, up=(0, 0, 1)):
    eye, target, up = (np.asarray(v, float) for v in (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f


class Cam:
    def __init__(self, eye, target, size, pts, margin=1.10, ortho_height=None, center=None):
        self.W, self.H = size
        self.r, self.u, self.f = look_at(eye, target)
        self.t = np.asarray(target, float)
        rel = pts - self.t
        xs, ys = rel @ self.r, rel @ self.u
        if ortho_height is None:
            span = max(xs.max() - xs.min(), (ys.max() - ys.min()) * self.W / self.H) * margin
            self.scale = self.W / span
            self.cx, self.cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
        else:
            self.scale = self.H / ortho_height
            self.cx, self.cy = (0.0, 0.0) if center is None else center

    def proj(self, p):
        v = np.atleast_2d(np.asarray(p, float)) - self.t
        x = (v @ self.r - self.cx) * self.scale + self.W / 2
        y = self.H / 2 - (v @ self.u - self.cy) * self.scale
        z = v @ self.f
        return np.column_stack([x, y, z])


def render(items, eye, target, size=(800, 800), extra_points=(), bg=(255, 255, 255),
           light=(0.35, -0.55, 0.85), ss=2, margin=1.10, outline=True, ortho_height=None):
    """items: list of (trimesh, rgb, alpha). Returns (PIL image, Cam at final size)."""
    pts = [m.vertices for m, _, _ in items]
    if len(extra_points):
        pts.append(np.asarray(extra_points, float))
    pts = np.vstack(pts)
    W, H = size
    cam = Cam(eye, target, (W * ss, H * ss), pts, margin, ortho_height)
    img = np.empty((H * ss, W * ss, 3), np.uint8)
    img[:] = bg
    zbuf = np.full((H * ss, W * ss), np.inf, np.float32)
    idb = np.full((H * ss, W * ss), -1, np.int32)
    L = np.asarray(light, float)
    L /= np.linalg.norm(L)
    opaque = [it for it in items if it[2] >= 1.0]
    transl = [it for it in items if it[2] < 1.0]
    transl.sort(key=lambda it: -np.mean((it[0].vertices - cam.t) @ cam.f))
    for k, (m, color, alpha) in enumerate(opaque + transl):
        P = cam.proj(m.vertices).astype(np.float32)
        N = m.face_normals
        vis = (N @ cam.f) < 0.02
        F = m.faces[vis]
        if len(F) == 0:
            continue
        Nv = N[vis]
        lam = np.clip(Nv @ L, 0, 1)
        rim = np.clip(-(Nv @ cam.f), 0, 1)
        shade = 0.42 + 0.50 * lam + 0.12 * rim
        col = np.clip(np.outer(shade, np.asarray(color, float)), 0, 255).astype(np.uint8)
        tri = np.ascontiguousarray(P[F].reshape(-1, 9))
        col = np.ascontiguousarray(col)
        _lib.raster(W * ss, H * ss, len(F), tri.ctypes.data_as(_f), col.ctypes.data_as(_u8),
                    zbuf.ctypes.data_as(_f), img.ctypes.data_as(_u8), idb.ctypes.data_as(_i),
                    k if alpha >= 1.0 else -2, ctypes.c_float(alpha))
    if outline:
        e = np.zeros(idb.shape, bool)
        e[:, 1:] |= idb[:, 1:] != idb[:, :-1]
        e[1:, :] |= idb[1:, :] != idb[:-1, :]
        zb = np.where(np.isfinite(zbuf), zbuf, 1e9)
        dz = np.zeros(idb.shape, np.float32)
        dz[:, 1:] = np.maximum(dz[:, 1:], np.abs(zb[:, 1:] - zb[:, :-1]))
        dz[1:, :] = np.maximum(dz[1:, :], np.abs(zb[1:, :] - zb[:-1, :]))
        e |= dz > 4.0
        img[e] = (img[e] * 0.30).astype(np.uint8)
    pil = Image.fromarray(img).resize((W, H), Image.LANCZOS)
    cam_final = Cam(eye, target, (W, H), pts, margin, ortho_height)
    return pil, cam_final
