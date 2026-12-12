"""Small geometry helpers on top of manifold3d + shapely."""
import numpy as np
from manifold3d import Manifold, CrossSection, FillRule, OpType
from shapely.geometry import Polygon, Point, MultiPolygon, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity

SEG = 128


def cs(geom):
    """shapely (Multi)Polygon -> CrossSection."""
    if geom.is_empty:
        raise ValueError("empty geometry")
    geoms = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    contours = []
    for g in geoms:
        if g.geom_type != "Polygon" or g.area < 1e-9:
            continue
        g = orient(g, 1.0)
        contours.append(np.array(g.exterior.coords[:-1], dtype=float))
        for h in g.interiors:
            contours.append(np.array(h.coords[:-1], dtype=float))
    return CrossSection(contours, FillRule.Positive)


def extrude(geom, h, z0=0.0):
    return Manifold.extrude(cs(geom), h).translate((0, 0, z0))


def revolve(points_rz, segs=SEG):
    """points_rz: list of (r, z) forming a closed polygon (r >= 0)."""
    return Manifold.revolve(cs(Polygon(points_rz)), segs)


def cyl(r, h, z0=0.0, segs=SEG, center=(0, 0)):
    return Manifold.cylinder(h, r, r, segs).translate((center[0], center[1], z0))


def cube(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def union(parts):
    parts = [p for p in parts if p is not None]
    return Manifold.batch_boolean(parts, OpType.Add)


def frame(ex, ey, ez, origin=(0, 0, 0)):
    ex, ey, ez = (np.asarray(v, float) for v in (ex, ey, ez))
    R = np.column_stack([ex, ey, ez])
    d = np.linalg.det(R)
    assert d > 0.999, f"frame not right-handed (det={d})"
    M = np.zeros((3, 4))
    M[:, :3] = R
    M[:, 3] = origin
    return M


def place(m, ex, ey, ez, origin=(0, 0, 0)):
    return m.transform(frame(ex, ey, ez, origin))


def teardrop(r, tip=None, res=24):
    """2D teardrop (circle + 45deg roof) pointing +y. tip: clip height."""
    c = Point(0, 0).buffer(r, resolution=res)
    k = r / np.sqrt(2)
    tri = Polygon([(-k, k), (k, k), (0, r * np.sqrt(2))])
    g = unary_union([c, tri])
    if tip is not None:
        g = g.intersection(sbox(-2 * r, -2 * r, 2 * r, tip))
    return g


def hexagon(af, pointy_up=True, center=(0, 0)):
    R = af / np.sqrt(3)
    a0 = 90 if pointy_up else 0
    pts = [(center[0] + R * np.cos(np.radians(a0 + 60 * k)),
            center[1] + R * np.sin(np.radians(a0 + 60 * k))) for k in range(6)]
    return Polygon(pts)


def half_plane(a, b, d, big=2000.0):
    """Region a*x + b*y <= d as a big polygon."""
    n = np.array([a, b], float)
    nn = np.linalg.norm(n)
    n /= nn
    dd = d / nn
    p0 = n * dd
    t = np.array([-n[1], n[0]])
    pts = [p0 + t * big, p0 - t * big, p0 - t * big - n * big, p0 + t * big - n * big]
    return Polygon(pts)


def rot2(geom, th, center=(0, 0)):
    return affinity.rotate(geom, th, origin=center, use_radians=True)


def to_trimesh(m):
    import trimesh
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    f = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(vertices=v, faces=f, process=False)
