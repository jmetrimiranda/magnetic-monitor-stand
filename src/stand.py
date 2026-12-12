"""
Magnetic telescoping stand for portable monitors - 3D-printable version (Bambu Lab A1).
All dimensions in mm.

Assembly coordinates: X = right, Y = front (monitor side), Z = up,
origin on the mast axis, z = 0 on the table plane (where the feet rest).
"""
import numpy as np
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from geom import (cs, extrude, revolve, cyl, cube, union, place, frame, teardrop,
                  hexagon, half_plane, rot2, SEG)
from manifold3d import Manifold

# ----------------------------------------------------------------------------- params
LIP_CLR = 0.6        # diametral clearance: inner tube vs. lip (bushing) of the outer tube
FLANGE_CLR = 0.8     # diametral clearance: bottom flange vs. bore of the outer tube
BORE_OVER = 3.0      # bore = inner tube OD + 3.0
WALL = 2.2           # parede dos tubos
COLLAR_EXTRA = 4.0   # collar (clamp) = OD + 4 (v1 only)

OD = {"D": 16.0}
OD["C"] = OD["D"] + BORE_OVER + 2 * WALL
OD["B"] = OD["C"] + BORE_OVER + 2 * WALL
OD["A"] = OD["B"] + BORE_OVER + 2 * WALL
BORE = {"A": OD["B"] + BORE_OVER, "B": OD["C"] + BORE_OVER, "C": OD["D"] + BORE_OVER, "D": 8.0}
LIP = {"A": OD["B"] + LIP_CLR, "B": OD["C"] + LIP_CLR, "C": OD["D"] + LIP_CLR}
HC = {"A": 24.0, "B": 24.0, "C": 24.0}          # height of the lip (bushing) at the top of each tube
FLANGE_OD = {"B": BORE["A"] - FLANGE_CLR, "C": BORE["B"] - FLANGE_CLR, "D": BORE["C"] - FLANGE_CLR}
HF = 10.0                                       # altura da flange inferior
SOCKET_DEPTH = 16.0                             # how deep tube D goes into the head
LEDGE = (BORE_OVER - LIP_CLR) / 2               # 45 deg conical step (1.2)

# tube tops: groove for the LOCK RING (separate part, fitted after the tubes are nested)
RING_H = 18.0                   # lock ring height
BEAD = 2.0                      # bead above the groove (retains the ring)
GROOVE_DEPTH = 0.6
GROOVE_H = RING_H + 0.4
TUBE_SLIT = 3.0                 # vertical slit at the top of the tube
RING_CLR = 0.2                  # ring ID = groove bottom + 0.2
RING_WALL = 3.5
RING_SLIT = 4.0
STACK = BEAD + RING_H           # how far a tube sticks out of the outer one when collapsed (ring resting)
L = {"A": 120.0}
L["B"] = L["A"] + STACK - 1
L["C"] = L["B"] + STACK - 1
L["D"] = L["C"] - 1 + SOCKET_DEPTH

# lock ring
LUG_T = 6.0
LUG_R = 9.5
LUG_AZ = 270.0                  # ears at the back (-Y)
BOLT_D = 4.4                    # M4 clearance hole
NUT_M4_AF = 7.3
NUT_M4_DEPTH = 3.5

# tripod
A_Z0 = 6.0                      # bottom of tube A above the table
PIVOT_ZA = 52.0                 # leg pivot height (tube A coordinates)
HP = A_Z0 + PIVOT_ZA            # pivot height above the table (58)
R_PIV = 26.0
LEG_L = 120.0                   # pivot -> foot center
TH_OPEN = np.arccos(HP / LEG_L)  # ~61.1 deg
LEG_T = 8.0                     # thickness (along the pivot axis)
LEG_H0, LEG_H1 = 6.0, 4.5       # leg half-height at the pivot / at the foot
CLEVIS_GAP = 8.5
CLEVIS_HALF = CLEVIS_GAP / 2 + 4.5
LEG_AZ = [90.0, 210.0, 330.0]   # one leg forward (under the monitor)

# magnetic head (Ø32 pot magnet, M5 countersunk hole)
MAG_D = 32.6
MAG_POCKET = 6.0
MAG_T = 8.0                     # magnet thickness (Ø32 x 8 mm, M5 countersunk hole)
HEAD_R = 21.0
HEAD_YB = -11.0                 # face traseira
HEAD_YF = 18.0                  # face frontal
HEAD_ZH = 24.0                  # magnet center above the bottom of the head
SOCKET_D = OD["D"] + 0.3
M5_HOLE = 5.6
NUT_M5_AF = 8.3

# knob (thin stem at the ear + wider grip further out, clear of the ring)
SIDE_FLAT_X = 12.0              # flat sides of the head at the cross bolt (neck plane)
SIDE_FLAT_Z = 16.0              # height of the side recess (bolt at z=8: room for a 7 mm ring wrench)
SIDE_FLAT_Y = 7.0               # recess runs from the back to y=7 at the neck, then a 45 deg ramp

KNOB_R = 9.0
KNOB_STEM_R = 5.0
KNOB_STEM_H = 7.0
KNOB_H = 15.0
KNOB_UNDERHEAD = 8.8            # material under the bolt head (sized for M4x25)
HEXHEAD_AF = 7.25


# ----------------------------------------------------------------------------- tube profiles (r, z)
def tube_profile(key):
    """Closed polygon (r, z) for the revolved body of tube key."""
    Lk = L[key]
    rb = OD[key] / 2
    inner = []
    outer = []
    if key == "D":
        ri = BORE["D"] / 2
        inner = [(ri + 0.5, 0), (ri, 0.5), (ri, Lk - 0.5), (ri + 0.5, Lk)]
        rf = FLANGE_OD["D"] / 2
        outer = [(rb - 0.8, Lk), (rb, Lk - 0.8), (rb, HF), (rf, HF - (rf - rb)), (rf, 0.5), (rf - 0.5, 0)]
    else:
        ri = BORE[key] / 2
        rl = LIP[key] / 2
        zcb = Lk - HC[key]
        rg = rb - GROOVE_DEPTH
        zg1 = Lk - BEAD                 # top of the groove (under the bead)
        zg0 = zg1 - GROOVE_H            # bottom of the groove
        cb = 0.9 if key in FLANGE_OD else 0.3   # inner chamfer at the bottom
        inner = [(ri + cb, 0), (ri, cb), (ri, zcb - LEDGE), (rl, zcb), (rl, Lk - 0.6), (rl + 0.6, Lk)]
        # top: chamfered bead (ring lead-in), groove, then the plain tube
        outer = [(rb - 0.8, Lk), (rb, Lk - 0.8), (rb, zg1), (rg, zg1), (rg, zg0), (rb, zg0)]
        if key in FLANGE_OD:
            rf = FLANGE_OD[key] / 2
            outer += [(rb, HF), (rf, HF - (rf - rb)), (rf, 0.5), (rf - 0.5, 0)]
        else:
            outer += [(rb, 0.3), (rb - 0.3, 0)]
    return inner + outer


D_FLAT = 1.6                    # depth of the flat on the lying-down tube D (mm)


def build_tube_D_flat():
    """Tube D to print LYING DOWN: solid, with a D_FLAT mm flat along the -X side (on the bed).
    Same outer profile, flange and cross hole as the regular tube D.
    Steepest overhang ~53 deg just above the flat: prints without supports."""
    Lk = L["D"]
    rb = OD["D"] / 2
    rf = FLANGE_OD["D"] / 2
    prof = [(0, 0), (rf - 0.5, 0), (rf, 0.5), (rf, HF - (rf - rb)), (rb, HF), (rb, Lk - 0.8), (rb - 0.8, Lk), (0, Lk)]
    body = revolve(prof).rotate((0, 0, 0.7))
    flat = cube(-40, -(rb - D_FLAT), -40, 40, -1, Lk + 1)
    hole = place(cyl(BOLT_D / 2, 40, -20, segs=48), (0, 1, 0), (0, 0, 1), (1, 0, 0),
                 origin=(0, 0, Lk - SOCKET_DEPTH / 2))
    return body - flat - hole


def tube_D_flat_print_orientation(m):
    """Flat on the bed (z=0), tube axis along X, cross hole vertical."""
    return place(m, (0, 0, 1), (0, -1, 0), (1, 0, 0), origin=(-L["D"] / 2, 0, OD["D"] / 2 - D_FLAT))


def tube_profile_poly(key):
    return Polygon(tube_profile(key))


# ----------------------------------------------------------------------------- clamp (collar) features
def az_frame(az_deg):
    """Return (e_r, e_t, e_z) for an azimuth."""
    a = np.radians(az_deg)
    er = np.array([np.cos(a), np.sin(a), 0.0])
    et = np.array([-np.sin(a), np.cos(a), 0.0])
    ez = np.array([0, 0, 1.0])
    return er, et, ez


def tube_slit(key):
    """Vertical slit through the top (lip + groove) of the tube, at LUG_AZ."""
    Lk = L[key]
    rl = LIP[key] / 2
    rb = OD[key] / 2
    zcb = Lk - HC[key]
    er, et, ez = az_frame(LUG_AZ)
    slit2d = sbox(rl - 1.0, zcb - 4.0, rb + 1.0, Lk + 1.0)
    return place(extrude(slit2d, TUBE_SLIT), er, ez, -et, origin=et * (TUBE_SLIT / 2))


def ring_dims(key):
    rg = OD[key] / 2 - GROOVE_DEPTH
    ri = rg + RING_CLR / 2
    ro = ri + RING_WALL
    return ri, ro


def ring_info(key):
    ri, ro = ring_dims(key)
    er, et, ez = az_frame(LUG_AZ)
    return dict(rbolt=ro + 4.6, zbolt=RING_H / 2, t_knob_face=-(RING_SLIT / 2 + LUG_T), er=er, et=et,
                ri=ri, ro=ro)


def build_ring(key):
    """Lock ring (separate part) for the top of tube key. Local: z=0 bottom face, ears at LUG_AZ."""
    ri, ro = ring_dims(key)
    info = ring_info(key)
    er, et, ez = az_frame(LUG_AZ)
    c = 0.6
    ring = revolve([(ri + c, 0), (ro - 0.4, 0), (ro, 0.4), (ro, RING_H - 0.4), (ro - 0.4, RING_H),
                    (ri + c, RING_H), (ri, RING_H - c), (ri, c)])
    lugs = []
    for t0 in (RING_SLIT / 2, -RING_SLIT / 2 - LUG_T):
        rect = sbox(ro - 1.5, t0, ro + LUG_R, t0 + LUG_T)
        rect = rect.buffer(-1.5, join_style=1).buffer(1.5, join_style=1)
        lugs.append(place(extrude(rect, RING_H), er, et, ez))
    m = ring + union(lugs)
    cuts = []
    slit2d = sbox(ri - 1.0, -RING_SLIT / 2, ro + LUG_R + 1.0, RING_SLIT / 2)
    cuts.append(place(extrude(slit2d, RING_H + 2, -1), er, et, ez))
    rbolt, zb = info["rbolt"], info["zbolt"]
    span = RING_SLIT / 2 + LUG_T + 2.0
    hole = extrude(teardrop(BOLT_D / 2), 2 * span)
    cuts.append(place(hole, -er, ez, et, origin=er * rbolt + ez * zb - et * span))
    hx = extrude(hexagon(NUT_M4_AF, pointy_up=True), NUT_M4_DEPTH + 1.0)
    t_face = RING_SLIT / 2 + LUG_T
    cuts.append(place(hx, -er, ez, et, origin=er * rbolt + ez * zb + et * (t_face - NUT_M4_DEPTH)))
    return m - union(cuts)


# ----------------------------------------------------------------------------- legs
def leg_profile():
    """2D profile of a leg in local (s, w): s along leg from pivot, w toward upper face."""
    ell = LEG_L
    s_end = ell + 25
    hh = lambda s: LEG_H0 - (LEG_H0 - LEG_H1) * s / ell
    body = Polygon([(0, -LEG_H0), (s_end, -hh(s_end)), (s_end, hh(s_end)), (0, LEG_H0)])
    knuckle = Point(0, 0).buffer(LEG_H0, resolution=48)
    g = unary_union([body, knuckle])
    c, s = np.cos(TH_OPEN), np.sin(TH_OPEN)
    g = g.intersection(half_plane(c, -s, HP))          # foot flat on the table when open
    g = g.buffer(-1.2, join_style=1).buffer(1.2, join_style=1)
    return g


def leg_to_uv(geom, th):
    """local (s, w) -> swing plane (u = radial, v = z - pivot)."""
    a, b, d, e = np.sin(th), np.cos(th), -np.cos(th), np.sin(th)
    return affinity.affine_transform(geom, [a, b, d, e, R_PIV, 0.0])


def build_leg():
    prof = leg_profile()
    ch = 0.5
    parts = [extrude(prof.buffer(-ch, join_style=1), 0.4, 0.0),
             extrude(prof, LEG_T - 0.8, 0.4),
             extrude(prof.buffer(-ch, join_style=1), 0.4, LEG_T - 0.4)]
    leg = union(parts)
    leg = leg - cyl(BOLT_D / 2, LEG_T + 2, -1, segs=48)
    return leg  # local: x=s, y=w, z in [0, LEG_T]


# ----------------------------------------------------------------------------- hub (on tube A)
CLEVIS_POLY = Polygon([(17.5, 17.5 - (R_PIV + 8.5 * np.sqrt(2))),
                       (37.0, 37.0 - (R_PIV + 8.5 * np.sqrt(2))),
                       (37.0, 12.0), (17.5, 12.0)]).buffer(-1.5, join_style=1).buffer(1.5, join_style=1)
RING_PROFILE = [(18.0, PIVOT_ZA - 16), (OD["A"] / 2, PIVOT_ZA - 16),
                (23.0, PIVOT_ZA - 16 + (23.0 - OD["A"] / 2)), (23.0, PIVOT_ZA + 10),
                (21.0, PIVOT_ZA + 12), (18.0, PIVOT_ZA + 12)]


SWEEP_BUF = 0.45                # clearance between leg and hub while folding


def swept_leg_uv(th_end, buf=SWEEP_BUF, th_start=0.0, step_deg=0.5):
    prof = leg_profile()
    n = int(np.ceil(np.degrees(th_end - th_start) / step_deg)) + 1
    ths = np.linspace(th_start, th_end, n)
    g = unary_union([leg_to_uv(prof, t) for t in ths]).buffer(buf, resolution=16)
    return g.intersection(sbox(10, -40, 60, 30)).simplify(0.01)


def hub_section_uv(swept):
    """2D section of the hub material between the clevis plates (u, v)."""
    rz = Polygon(RING_PROFILE)
    ring_uv = affinity.translate(rz, 0, -PIVOT_ZA)
    wall_uv = sbox(BORE["A"] / 2, -PIVOT_ZA, OD["A"] / 2, L["A"] - PIVOT_ZA)
    mat = unary_union([CLEVIS_POLY, ring_uv, wall_uv])
    return mat.difference(swept)


def stop_angle(th_end, buf=SWEEP_BUF):
    """First angle (beyond th_end) where the leg hits the hub section."""
    sec = hub_section_uv(swept_leg_uv(th_end, buf))
    prof = leg_profile()
    lo, hi = th_end, th_end + np.radians(15)
    if leg_to_uv(prof, hi).intersection(sec).area < 1e-3:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if leg_to_uv(prof, mid).intersection(sec).area > 1e-3:
            hi = mid
        else:
            lo = mid
    return lo


def calibrate_sweep_end():
    """Find sweep end so that the mechanical stop lands at TH_OPEN."""
    lo, hi = TH_OPEN - np.radians(6), TH_OPEN
    for _ in range(25):
        mid = (lo + hi) / 2
        st = stop_angle(mid)
        if st is None or st > TH_OPEN:
            hi = mid
        else:
            lo = mid
    return lo


def build_tube(key, sweep_end=None):
    body = revolve(tube_profile(key))
    if key == "D":
        # cross hole for the head bolt (near the top), local X axis
        td = extrude(teardrop(BOLT_D / 2), 30)
        hole = place(td, (0, -1, 0), (0, 0, 1), (-1, 0, 0), origin=(15, 0, L["D"] - SOCKET_DEPTH / 2))
        return body - hole
    m = body
    if key == "A":
        ring = revolve(RING_PROFILE)
        parts = [m, ring]
        cuts_hub = []
        swept = swept_leg_uv(sweep_end)
        swept_m = extrude(swept, CLEVIS_GAP, -CLEVIS_GAP / 2)
        clevis_m = extrude(CLEVIS_POLY, 2 * CLEVIS_HALF, -CLEVIS_HALF)
        pivot_hole = extrude(teardrop(BOLT_D / 2), 2 * CLEVIS_HALF + 4, -CLEVIS_HALF - 2)
        pivot_hole = pivot_hole.translate((R_PIV, 0, 0))
        nut_rec = extrude(hexagon(7.3, pointy_up=True, center=(R_PIV, 0)), 3.0, CLEVIS_HALF - 2.0)
        for az in LEG_AZ:
            er, et, ez = az_frame(az)
            # local x=u -> er, y=v -> ez, z=t -> er x ez = -et
            o = ez * PIVOT_ZA
            parts.append(place(clevis_m, er, ez, -et, o))
            cuts_hub.append(place(swept_m, er, ez, -et, o))
            cuts_hub.append(place(pivot_hole, er, ez, -et, o))
            cuts_hub.append(place(nut_rec, er, ez, -et, o))
        m = union(parts) - union(cuts_hub)
        # re-open bore (ring/clevis must not intrude) — bore cylinder
        m = m - revolve(tube_inner_void("A"))
    m = m - tube_slit(key)
    return m


def tube_inner_void(key):
    """(r,z) polygon of the inner void (bore+lip) to guarantee clean bore after unions."""
    Lk = L[key]
    ri = BORE[key] / 2
    rl = LIP[key] / 2
    zcb = Lk - HC[key]
    cb = 0.9 if key in FLANGE_OD else 0.3
    return [(0, -1), (ri + cb + 1, -1), (ri, cb), (ri, zcb - LEDGE), (rl, zcb),
            (rl, Lk - 0.6), (rl + 0.6 + 1, Lk + 1), (0, Lk + 1)]


# ----------------------------------------------------------------------------- head
def build_head():
    """Local coords = assembled orientation; origin on mast axis, z=0 at head bottom."""
    # neck: box with 3 mm chamfered vertical edges (prints fine lying on its back)
    yn = 13.0
    nk = Polygon([(-9, HEAD_YB), (9, HEAD_YB), (12, HEAD_YB + 3), (12, yn - 3), (9, yn),
                  (-9, yn), (-12, yn - 3), (-12, HEAD_YB + 3)])
    neck = extrude(nk, HEAD_ZH)
    # cylinder along Y
    disc = Point(0, 0).buffer(HEAD_R, resolution=64)
    cylm = extrude(disc, HEAD_YF - HEAD_YB)  # local z along cylinder axis
    # local x->X, y->Z, z->-Y (right handed)
    cylm = place(cylm, (1, 0, 0), (0, 0, 1), (0, -1, 0), origin=(0, HEAD_YF, HEAD_ZH))
    head = neck + cylm
    # 1 mm chamfer on the front edge
    ch = 1.0
    ring_pts2 = [(HEAD_R - ch, 0.001), (HEAD_R + 1, 0.001), (HEAD_R + 1, -ch - 1)]
    ring2 = revolve(ring_pts2).rotate((0, 0, 0.7))   # offset vertices from the cylinder (avoids degenerate triangles)
    ring2 = place(ring2, (1, 0, 0), (0, 0, -1), (0, 1, 0), origin=(0, HEAD_YF, HEAD_ZH))
    head = head - ring2
    cuts = []
    # magnet pocket (opens at front face)
    pocket = extrude(Point(0, 0).buffer(MAG_D / 2, resolution=64), MAG_POCKET + 1)
    cuts.append(place(pocket, (1, 0, 0), (0, 0, -1), (0, 1, 0), origin=(0, HEAD_YF - MAG_POCKET, HEAD_ZH)))
    # M5 through hole (along Y) and M5 nut pocket from the back
    y_tip = HEAD_YF + 1.0 - 20.0           # M5 screw tip reference (sets the nut pocket depth)
    nut_end = y_tip + 4.0
    hole = extrude(Point(0, 0).buffer(M5_HOLE / 2, resolution=24), HEAD_YF - HEAD_YB + 2)
    cuts.append(place(hole, (1, 0, 0), (0, 0, -1), (0, 1, 0), origin=(0, HEAD_YB - 1, HEAD_ZH)))
    nutp = extrude(hexagon(NUT_M5_AF, pointy_up=False), nut_end - HEAD_YB + 1)
    cuts.append(place(nutp, (1, 0, 0), (0, 0, -1), (0, 1, 0), origin=(0, HEAD_YB - 1, HEAD_ZH)))
    # socket for tube D (vertical), teardrop toward +Y (print up), chamfered mouth
    sock2d = teardrop(SOCKET_D / 2, tip=SOCKET_D / 2 + 1.5)
    cuts.append(extrude(sock2d, SOCKET_DEPTH + 1, -1))
    mouth = revolve([(0, -1), (SOCKET_D / 2 + 1.8, -1), (SOCKET_D / 2 - 0.3, 1.1), (0, 1.1)], segs=90).rotate((0, 0, 1.1))
    cuts.append(mouth)
    # cross bolt M4 along X at z = SOCKET_DEPTH/2 (teardrop toward +Y)
    td = extrude(teardrop(BOLT_D / 2), 40)
    # local x -> Z? we need hole axis along X: local z -> X ; local y -> +Y ; local x -> Y x X = -Z
    cuts.append(place(td, (0, 0, -1), (0, 1, 0), (1, 0, 0), origin=(-20, 0, SOCKET_DEPTH / 2)))
    # M4 nut pocket on -X face, axis along X, pointy toward +Y
    hx = extrude(hexagon(NUT_M4_AF, pointy_up=True), NUT_M4_DEPTH + 1)
    cuts.append(place(hx, (0, 0, -1), (0, 1, 0), (1, 0, 0), origin=(-SIDE_FLAT_X - 1, 0, SOCKET_DEPTH / 2)))
    # v2.1: flat recesses on both sides at the cross-bolt height. Without them the head's cylinder
    # covered the hex pocket (the nut could not go in) and the M4 head sat on the cylinder (x~17),
    # so an M4x25 could not reach the nut. Open to the back and bottom (7 mm wrench fits);
    # 45 deg ramp at the front so it still prints lying down without supports.
    for sgn in (1.0, -1.0):
        yb = HEAD_YB - 2.0
        far = 40.0
        side = Polygon([(sgn * SIDE_FLAT_X, yb), (sgn * far, yb),
                        (sgn * far, SIDE_FLAT_Y + (far - SIDE_FLAT_X)), (sgn * SIDE_FLAT_X, SIDE_FLAT_Y)])
        cuts.append(extrude(side, SIDE_FLAT_Z + 1.0, -1.0))
    head = head - union(cuts)
    return head


def head_print_orientation(m):
    # assembled (x,y,z) -> print (x, -z, y - HEAD_YB): rotate +90 deg about X then lift
    return place(m, (1, 0, 0), (0, 0, 1), (0, -1, 0), origin=(0, 0, -HEAD_YB))


# ----------------------------------------------------------------------------- knob
def build_knob():
    base = Point(0, 0).buffer(KNOB_R, resolution=64)
    notches = [Point(KNOB_R * 1.12 * np.cos(a), KNOB_R * 1.12 * np.sin(a)).buffer(2.4, resolution=24)
               for a in np.radians(np.arange(0, 360, 72) + 36)]
    outline = base.difference(unary_union(notches)).buffer(-0.8, join_style=1).buffer(0.8, join_style=1)
    grip_h = KNOB_H - KNOB_STEM_H
    body = union([extrude(outline, grip_h - 0.6, KNOB_STEM_H),
                  extrude(outline.buffer(-0.6, join_style=1), 0.6, KNOB_H - 0.6)])
    stem = extrude(Point(0, 0).buffer(KNOB_STEM_R, resolution=48), KNOB_STEM_H + 0.01, 0)
    k = body + stem
    k = k - cyl(BOLT_D / 2, KNOB_H + 2, -1, segs=32)
    k = k - extrude(hexagon(HEXHEAD_AF, pointy_up=True), KNOB_H - KNOB_UNDERHEAD + 1, KNOB_UNDERHEAD)
    return k  # local: z=0 contact face, z=KNOB_H top (hex pocket)


def build_pad():
    return extrude(Point(0, 0).buffer(15.8, resolution=64), 0.6)
