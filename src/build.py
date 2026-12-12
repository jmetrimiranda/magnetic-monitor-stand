"""Builds all parts, assemblies, runs checks, exports STLs."""
import os, json, time
import numpy as np
from shapely import affinity
import trimesh
import stand as S
from geom import place, to_trimesh, union, cube

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build")          # intermediate files (render meshes, report)
STL_DIR = os.path.join(ROOT, "stl")        # print-ready parts
ASM_DIR = os.path.join(ROOT, "assembly")   # assembled stand (multi-body STL)
for _d in (OUT, STL_DIR, ASM_DIR):
    os.makedirs(_d, exist_ok=True)

t0 = time.time()
_cal = os.path.join(HERE, "sweep_end.npy")
if os.path.exists(_cal):
    th_end = float(np.load(_cal))
else:  # calibrate the leg stop (takes ~10 s)
    th_end = S.calibrate_sweep_end()
    np.save(_cal, th_end)

# ----------------------------------------------------------------------------- parts (local frames)
parts = {}
for k in "ABCD":
    parts["tube_" + k] = S.build_tube(k, sweep_end=th_end)
for k in "ABC":
    parts["ring_" + k] = S.build_ring(k)
parts["leg"] = S.build_leg()
parts["head"] = S.build_head()
parts["knob"] = S.build_knob()
parts["pad"] = S.build_pad()
for n, m in parts.items():
    print(f"{n:10s} status={m.status()} vol={m.volume()/1000:7.2f} cm3 genus={m.genus()}")
print("build time", round(time.time() - t0, 1))

# ----------------------------------------------------------------------------- telescoping stops (2D, exact for axisymmetric)
def feasible_range(outer, inner, down=True):
    Po = S.tube_profile_poly(outer)
    Pi = S.tube_profile_poly(inner)
    def ok(d):
        return Po.intersection(affinity.translate(Pi, 0, d)).area < 1e-4
    # a feasible guess: inner bottom slightly above outer bottom
    d0 = 2.0
    assert ok(d0), (outer, inner)

    def scan(direction):
        prev = d0
        d = d0
        while True:
            d = d + direction * 0.5
            if not ok(d):
                break
            prev = d
            assert abs(d - d0) < 500
        lo, hi = prev, d          # lo feasible, hi infeasible
        for _ in range(50):
            mid = (lo + hi) / 2
            if ok(mid):
                lo = mid
            else:
                hi = mid
        return lo
    return (scan(-1) if down else None), scan(+1)

stops = {}
for o, i in (("A", "B"), ("B", "C"), ("C", "D")):
    _, dmax = feasible_range(o, i, down=False)          # inner tube flange hits the outer lip
    if i == "D":
        dmin = S.L["C"] - (S.L["D"] - S.SOCKET_DEPTH)  # head resting on top of C
    else:
        dmin = S.L[o] + S.STACK - S.L[i]               # ring of tube i resting on top of tube o
    stops[i] = (dmin, dmax)
print("stops (inner bottom relative to outer bottom):", {k: tuple(round(x, 2) for x in v) for k, v in stops.items()})


def mast_positions(ext=1.0):
    """z of the bottom of each tube in world coords; ext in [0,1] for each joint."""
    zA = S.A_Z0
    zB = zA + stops["B"][0] + ext * (stops["B"][1] - stops["B"][0])
    zC = zB + stops["C"][0] + ext * (stops["C"][1] - stops["C"][0])
    zD = zC + stops["D"][0] + ext * (stops["D"][1] - stops["D"][0])
    return dict(A=zA, B=zB, C=zC, D=zD)


def magnet_center(z):
    head_bottom = z["D"] + S.L["D"] - S.SOCKET_DEPTH
    return head_bottom + S.HEAD_ZH


zmin = mast_positions(0.0)
zmax = mast_positions(1.0)
print("magnet center height: min %.1f  max %.1f mm" % (magnet_center(zmin), magnet_center(zmax)))


# ----------------------------------------------------------------------------- placement helpers
def leg_world(th, az):
    er, et, ez = S.az_frame(az)
    d = np.sin(th) * er - np.cos(th) * ez
    n = np.cos(th) * er + np.sin(th) * ez
    P = er * S.R_PIV + ez * S.HP
    return place(parts["leg"], d, n, -et, origin=P + et * (S.LEG_T / 2))


def ring_z(key, z_tube_bottom):
    """z of the ring bottom face (against the bead above the groove)."""
    return z_tube_bottom + S.L[key] - S.BEAD - S.RING_H


def knob_world(key, z_ring_bottom):
    info = S.ring_info(key)
    er, et = info["er"], info["et"]
    c = er * info["rbolt"] + np.array([0, 0, info["zbolt"] + z_ring_bottom]) + et * info["t_knob_face"]
    # knob local z -> -et, local y -> ez, local x -> ez x (-et) = er? check: y x z = x
    ez = np.array([0, 0, 1.0])
    ex = np.cross(ez, -et)
    return place(parts["knob"], ex, ez, -et, origin=c)


def assemble(th, ext):
    z = mast_positions(ext)
    items = {}
    for k in "ABCD":
        items["tube_" + k] = parts["tube_" + k].translate((0, 0, z[k]))
    head_bottom = z["D"] + S.L["D"] - S.SOCKET_DEPTH
    items["head"] = parts["head"].translate((0, 0, head_bottom))
    for i, az in enumerate(S.LEG_AZ):
        items[f"leg_{i+1}"] = leg_world(th, az)
    for k in "ABC":
        zr = ring_z(k, z[k])
        items["ring_" + k] = parts["ring_" + k].translate((0, 0, zr))
        items["knob_" + k] = knob_world(k, zr)
    return items, z


open_items, z_open = assemble(S.TH_OPEN, 1.0)
closed_items, z_closed = assemble(0.0, 0.0)

# ----------------------------------------------------------------------------- checks
report = {}

def ivol(a, b):
    return (a ^ b).volume()

chk = {}
for name, items in (("open", open_items), ("closed", closed_items)):
    keys = list(items)
    worst = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            v = ivol(items[keys[i]], items[keys[j]])
            if v > 0.5:
                worst.append((keys[i], keys[j], round(v, 2)))
    chk[name] = worst
print("interferences > 0.5 mm3:", chk)

# leg stop check (3D): leg at open+2deg should collide with hub
tubeA = parts["tube_A"].translate((0, 0, S.A_Z0))
leg_checks = {}
for deg in [0, 15, 30, 45, np.degrees(S.TH_OPEN) - 0.3, np.degrees(S.TH_OPEN) + 1.5, np.degrees(S.TH_OPEN) + 3]:
    v = ivol(tubeA, leg_world(np.radians(deg), 90.0))
    leg_checks[round(float(deg), 2)] = round(v, 3)
print("leg vs hub interference by angle:", leg_checks)

# mast at intermediate extension
mid_items, _ = assemble(S.TH_OPEN, 0.5)
mid_bad = [(a, b, round(ivol(mid_items[a], mid_items[b]), 2)) for a, b in
           (("tube_A", "tube_B"), ("tube_B", "tube_C"), ("tube_C", "tube_D"), ("tube_D", "head"))
           if ivol(mid_items[a], mid_items[b]) > 0.5]
print("mid-extension interferences:", mid_bad)

# clearances
gap_leg_tube = leg_world(0.0, 90.0).min_gap(tubeA, 5.0)
print("folded leg -> tube A min gap: %.2f mm" % gap_leg_tube)

# footprint
feet = []
for az in S.LEG_AZ:
    m = leg_world(S.TH_OPEN, az)
    tm = to_trimesh(m)
    v = tm.vertices[tm.vertices[:, 2] < 0.05]
    feet.append(v.mean(axis=0))
feet = np.array(feet)
R_feet = np.linalg.norm(feet[:, :2], axis=1)
print("foot centers radius:", np.round(R_feet, 1), "min z of open legs:", round(min(to_trimesh(open_items[f'leg_{i}']).vertices[:,2].min() for i in (1,2,3)), 3))

# folded length
def zextent(items):
    zs = []
    for m in items.values():
        tm = to_trimesh(m)
        zs += [tm.vertices[:, 2].min(), tm.vertices[:, 2].max()]
    return min(zs), max(zs)
zc0, zc1 = zextent(closed_items)
zo0, zo1 = zextent(open_items)
print("closed length %.1f mm (z %.1f..%.1f); open top z %.1f" % (zc1 - zc0, zc0, zc1, zo1))

# assembly path (what the first version got wrong!)
path = {}
for o, i in (("A", "B"), ("B", "C"), ("C", "D")):
    rmax_above = max(r for r, zz in S.tube_profile(i) if zz > S.HF + 0.01)
    path[f"{i} slides up through {o} (bore and lip)"] = bool(
        rmax_above < S.LIP[o] / 2 and S.FLANGE_OD[i] / 2 < S.BORE[o] / 2)
    path[f"flange of {i} stops at the lip of {o}"] = bool(S.FLANGE_OD[i] / 2 > S.LIP[o] / 2)
for k, inner in (("A", "B"), ("B", "C"), ("C", "D")):
    ri, ro = S.ring_dims(k)
    path[f"ring {k} slides down over tube {inner}"] = bool(ri > S.OD[inner] / 2 + 0.3)
    path[f"ring {k} retained by the bead ({S.OD[k]/2 - ri:.2f} mm)"] = bool(0.3 < S.OD[k] / 2 - ri < 0.8)
print("assembly path:", path)
assert all(path.values())

# hardware: every nut goes into its hex pocket from outside, every bolt head seats,
# and every bolt passes all the way through its nut (v2.1: the magnet head failed this)
from geom import cyl as _cyl0, extrude as _ext, hexagon as _hex
EX = np.array([1.0, 0, 0]); EY = np.array([0, 1.0, 0]); EZ = np.array([0, 0, 1.0])
NUT_T, NYLOC_T, M4_LEN, M5_LEN = 3.2, 5.0, 25.0, 25.0

def _inter(a, b):
    return (a ^ b).volume()

fasteners = {}
head = parts["head"]
zb_ = S.SOCKET_DEPTH / 2
x_nut_in = -S.SIDE_FLAT_X - 1 + S.NUT_M4_DEPTH + 1            # fundo do sextavado (-8.5)
sweep = place(_ext(_hex(7.0, pointy_up=True), 40 + x_nut_in - 0.1), -EZ, EY, EX, origin=(-40, 0, zb_))
fasteners["head: M4 nut inserts from the side"] = _inter(sweep, head) < 0.5
sweep = place(_cyl0(4.1, 28, 0, segs=48), -EZ, EY, EX, origin=(S.SIDE_FLAT_X + 0.05, 0, zb_))
fasteners["head: M4 bolt head clear on the side"] = _inter(sweep, head) < 0.5
sweep = place(_cyl0(6.0, 5, 0, segs=48), -EZ, EY, EX, origin=(S.SIDE_FLAT_X + 0.05, 0, zb_))
fasteners["head: 7 mm ring wrench fits the M4"] = _inter(sweep, head) < 0.5
ann = place(_cyl0(4.0, 0.45, 0, segs=48) - _cyl0(2.5, 1, -0.2, segs=48), -EZ, EY, EX,
            origin=(S.SIDE_FLAT_X - 0.5, 0, zb_))
fasteners["head: M4 bolt head sits flat at x=12"] = _inter(ann, head) > 0.9 * ann.volume()
tip = S.SIDE_FLAT_X - M4_LEN
fasteners[f"head: M4x25 passes through the nut (tip {tip:.1f}, nut ends at {x_nut_in - NUT_T:.1f})"] = \
    tip <= x_nut_in - NUT_T - 0.5
y_nut_end = S.HEAD_YF + 1.0 - 20.0 + 4.0                      # fundo do sextavado M5 (ver build_head)
sweep = place(_ext(_hex(8.0, pointy_up=False), y_nut_end - 0.1 + 40), EX, -EZ, EY, origin=(0, -40, S.HEAD_ZH))
fasteners["head: M5 nut inserts from the back"] = _inter(sweep, head) < 0.5
tip5 = S.HEAD_YF - S.MAG_POCKET + S.MAG_T - M5_LEN
fasteners[f"head: M5x25 passes through the nut (tip {tip5:.1f}, nut ends at {y_nut_end - 4.0:.1f})"] = \
    tip5 <= y_nut_end - 4.0 - 0.5
for k in "ABC":
    info = S.ring_info(k)
    er, et = info["er"], info["et"]
    t_face = S.RING_SLIT / 2 + S.LUG_T
    t_in = t_face - S.NUT_M4_DEPTH
    o = er * info["rbolt"] + EZ * info["zbolt"]
    sweep = place(_ext(_hex(7.0, pointy_up=True), 30), -er, EZ, et, origin=o + et * (t_in + 0.1))
    fasteners[f"ring {k}: M4 nut inserts into the ear"] = _inter(sweep, parts["ring_" + k]) < 0.5
    tip = info["t_knob_face"] - S.KNOB_UNDERHEAD + M4_LEN
    fasteners[f"ring {k}: knob M4x25 passes through the nut"] = tip >= t_in + NUT_T
for az in S.LEG_AZ:
    er, et, ez = S.az_frame(az)
    o = ez * S.PIVOT_ZA
    nut0 = S.CLEVIS_HALF - 2.0
    sweep = place(_ext(_hex(7.0, pointy_up=True, center=(S.R_PIV, 0)), 30, nut0 + 0.1), er, ez, -et, o)
    fasteners[f"leg {az:.0f} deg: nyloc nut fits the recess"] = _inter(sweep, parts["tube_A"]) < 0.5
    sweep = place(_cyl0(4.1, 30, -S.CLEVIS_HALF - 30.05, segs=48, center=(S.R_PIV, 0)), er, ez, -et, o)
    fasteners[f"leg {az:.0f} deg: M4 bolt head clear"] = _inter(sweep, parts["tube_A"]) < 0.5
    fasteners[f"leg {az:.0f} deg: M4x25 passes the nyloc"] = -S.CLEVIS_HALF + M4_LEN >= nut0 + NYLOC_T + 1.0
print("hardware:", fasteners)
assert all(fasteners.values()), [k for k, v in fasteners.items() if not v]

# alternative tube D (prints lying down): must fit exactly like the regular D
parts["tube_D_flat"] = S.build_tube_D_flat()
Dflat = parts["tube_D_flat"]
d_alt = {}
for name, items, zz in (("open", open_items, z_open), ("closed", closed_items, z_closed),
                        ("mid", mid_items, mast_positions(0.5))):
    Dm = Dflat.translate((0, 0, zz["D"]))
    d_alt[f"flat D: no interference ({name})"] = all(
        ivol(Dm, m) < 0.5 for k, m in items.items() if k != "tube_D")
lo_, hi_ = stops["D"]
v_past = ivol(Dflat.translate((0, 0, z_open["C"] + hi_ + 1.0)), open_items["tube_C"])
v_past_round = ivol(parts["tube_D"].translate((0, 0, z_open["C"] + hi_ + 1.0)), open_items["tube_C"])
d_alt[f"flat D: flange still stops at C ({v_past:.0f} of {v_past_round:.0f} mm3 of the round D)"] = \
    v_past > 0.6 * v_past_round
print("lying-down tube D:", d_alt)
assert all(d_alt.values()), [k for k, v in d_alt.items() if not v]

from geom import cyl as _cyl
knob_gap = {}
for k in "ABC":
    info = S.ring_info(k)
    er, et = info["er"], info["et"]; ez = np.array([0, 0, 1.0])
    c = er * info["rbolt"] + ez * info["zbolt"] + et * info["t_knob_face"]
    grip = place(_cyl(S.KNOB_R, S.KNOB_H - S.KNOB_STEM_H, S.KNOB_STEM_H, segs=64), np.cross(ez, -et), ez, -et, origin=c)
    stem = place(_cyl(S.KNOB_STEM_R, S.KNOB_STEM_H - 1.0, 1.0, segs=64), np.cross(ez, -et), ez, -et, origin=c)
    zr = -S.L[k] + S.BEAD + S.RING_H   # tube placed so the ring sits at z=0
    tube = parts["tube_" + k].translate((0, 0, -S.L[k] + S.BEAD + S.RING_H))
    both = tube + parts["ring_" + k]
    knob_gap[k] = (round(grip.min_gap(both, 10), 2), round(stem.min_gap(both, 10), 2))
print("knob rotation clearance (grip, stem):", knob_gap)

# ----------------------------------------------------------------------------- export
def export(m, path):
    tm = to_trimesh(m)
    tm.export(path)
    return tm

def drop_to_bed(m):
    tm = to_trimesh(m)
    zmin_ = tm.vertices[:, 2].min()
    return m.translate((0, 0, -zmin_))

print_parts = {
    "01_tube_A_base_with_hub": parts["tube_A"],
    "02_tube_B": parts["tube_B"],
    "03_tube_C": parts["tube_C"],
    "04_tube_D": parts["tube_D"],
    "04_tube_D_ALT_print_lying_down": S.tube_D_flat_print_orientation(parts["tube_D_flat"]),
    "05_magnet_head": S.head_print_orientation(parts["head"]),
    "06_leg_x3": parts["leg"],
    "07_knob_x3": place(parts["knob"], (1, 0, 0), (0, -1, 0), (0, 0, -1), origin=(0, 0, S.KNOB_H)),
    "08_antislip_pad_TPU_optional": parts["pad"],
    "09_lock_ring_A": parts["ring_A"],
    "10_lock_ring_B": parts["ring_B"],
    "11_lock_ring_C": parts["ring_C"],
}

PARTS_DIR = STL_DIR
bed = {}
for name, m in print_parts.items():
    m = drop_to_bed(m)
    tm = export(m, os.path.join(PARTS_DIR, name + ".stl"))
    ext = tm.bounds[1] - tm.bounds[0]
    bed[name] = dict(size=[round(x, 1) for x in ext], vol_cm3=round(m.volume() / 1000, 2),
                     watertight=bool(tm.is_watertight), tris=len(tm.faces))
    print(f"{name:40s} size={bed[name]['size']} vol={bed[name]['vol_cm3']} watertight={tm.is_watertight}")

# assemblies (printed parts only)
# multi-body STL (each part is its own closed shell; no boolean union needed)
for fname, items in (("assembly_open.stl", open_items), ("assembly_closed.stl", closed_items)):
    trimesh.util.concatenate([to_trimesh(m) for m in items.values()]).export(os.path.join(ASM_DIR, fname))

# also save separate placed meshes for rendering
REN = os.path.join(OUT, "_render")
os.makedirs(REN, exist_ok=True)
for name, items in (("open", open_items), ("closed", closed_items)):
    for k, m in items.items():
        export(m, os.path.join(REN, f"{name}__{k}.stl"))

info = dict(path=path, fasteners=fasteners, tube_D_flat=d_alt, knob_gap=knob_gap, stops=stops, z_open=z_open, z_closed=z_closed,
            magnet_min=magnet_center(zmin), magnet_max=magnet_center(zmax),
            closed_length=zc1 - zc0, R_feet=list(map(float, R_feet)),
            leg_checks=leg_checks, interferences=chk, mid_bad=mid_bad, bed=bed,
            gap_leg_tube=gap_leg_tube, th_open_deg=float(np.degrees(S.TH_OPEN)))
with open(os.path.join(OUT, "report.json"), "w") as f:
    json.dump(info, f, indent=1, default=float)
print("total time", round(time.time() - t0, 1))
