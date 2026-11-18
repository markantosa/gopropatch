"""openEMS model of the ACTUAL housing (measured from photos) + camera + antenna plate + edge-fed patch board.
Parameters in config.CASE2 (camera frame: x right seen from the lens end, y up with camera top = 0, z toward the lens with camera front = 0).
Build parameters (p): L, W, feed_x, gap (cling-film layer), t_water, dx, dy (patch offset from the antenna-plate centre), plate_zc (plate depth centre), water_pad.
Run: python build_case_v2.py [k=v ...] [--view]   (writes the geometry XML and, with --view, opens it in AppCSXCAD)"""
import config, os, sys, math, numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS

RES_MAX = float(os.environ.get("RES_MAX", 2.5))
THIN_STEP = float(os.environ.get("THIN_STEP", 1.0))
MESH_TOL = float(os.environ.get("MESH_TOL", 0.4))      # mm; features closer than this share one mesh line (error <= 0.2 mm)
GEOM = []                                            # (name, priority, lo, hi) for render_case_v2.py
HARD = {"antenna", "foil", "ground", "short", "internals", "port1", "port2"}


def case_name(p):
    f = lambda v: ("%g" % v).replace(".", "p").replace("-", "m")
    n = "c2_L%s_fx%s_g%s_w%s_dx%s_dy%s_z%s" % (f(p["L"]), f(p["feed_x"]), f(p["gap"]), f(p["t_water"]), f(p["dx"]), f(p["dy"]), f(p["plate_zc"]))
    if "hw" in p and abs(p["hw"] - config.CASE2["housing_wall"]) > 1e-9: n += "_hw%s" % f(p["hw"])
    return n


def build(p, sim_path, nrts=15000, end=1e-4):
    K = config.CASE2; M = config.MAT
    Cx, Cy = K["crop_x"], K["crop_y"]; sw = K["shell_wall"]; hw = p.get("hw", K["housing_wall"])   # hw: clear wall thickness (the rest of the 5.15 mm is air gap)
    sm = K["side_margin"]; gi = sm - hw                       # air gap between camera wall and housing wall
    cw, ch, cd = K["cam"]
    L, W, fx, gap, tw = p["L"], p["W"], p["feed_x"], p["gap"], p["t_water"]
    T, G = config.FIXED["fr4_t"], config.FIXED["gnd"]

    fdtd = openEMS(NrTS=nrts, EndCriteria=end)
    fdtd.SetGaussExcite(config.F0, 0.35e9)
    fdtd.SetBoundaryCond(["PML_8"] * 6)
    csx = ContinuousStructure(); fdtd.SetCSX(csx)
    mesh = csx.GetGrid(); mesh.SetDeltaUnit(1e-3)

    GEOM.clear(); boxes = []
    snap = lambda c: round(c * 20) / 20
    def reg(a, b):
        a = [snap(c) for c in a]; b = [snap(c) for c in b]
        lo = [min(i, j) for i, j in zip(a, b)]; hi = [max(i, j) for i, j in zip(a, b)]; boxes.append((lo, hi)); return lo, hi
    def mat(name, key):
        er, k = M[key]; return csx.AddMaterial(name, epsilon=er, kappa=k)
    def add(prop, a, b, prio):
        lo, hi = reg(a, b); prop.AddBox(lo, hi, priority=prio); GEOM.append((prop.GetName(), prio, lo, hi))

    # ---------------- housing (clear polycarbonate) ----------------
    pc = mat("housing", "pc"); air = mat("air_gap_in", "air")
    add(pc, [-Cx - hw, -Cy - hw, K["hz_rear"]], [sm, sm, K["hz_front"]], 1)                      # outer body (cropped corner, end caps at the crop planes)
    add(air, [-Cx, -Cy, K["cav_rear"]], [gi, gi, K["cav_front"]], 2)                              # cavity around the camera
    L_ = K["latch"]; add(mat("latch", "pc"), [-Cx - hw, sm, L_["z0"]], [sm, L_["y1"], L_["z1"]], 1)  # black latch over the top rear
    B = K["bezel"]; add(mat("bezel", "pc"), [-Cx - hw, B["y0"], B["z0"]], [sm + B["x_over"], B["y1"], B["z1"]], 1)   # lens bezel frame
    Bu = K["button"]; add(mat("button_frame", "pc"), [sm, Bu["yc"] - Bu["h"] / 2, Bu["zc"] - Bu["w"] / 2], [sm + Bu["prot"], Bu["yc"] + Bu["h"] / 2, Bu["zc"] + Bu["w"] / 2], 1)

    # ---------------- camera: shell, inner air, PEC block ----------------
    add(mat("cam_shell", "pc"), [-Cx, -Cy, -cd], [0, 0, 0], 3)
    add(mat("cam_air", "air"), [-Cx, -Cy, -cd + sw], [-sw, -sw, -sw], 4)
    P = K["pec_block"]; pec = csx.AddMetal("internals")
    add(pec, [-Cx, -Cy, P["z0"]], [P["x"], P["ytop"], P["z1"]], 5)

    # ---------------- antenna plate (FCC drawing, SAR report) ----------------
    A = K["plate"]; zc = p["plate_zc"]
    ant = csx.AddMetal("antenna")
    add(ant, [A["x"], A["y0"], zc - A["dz"] / 2], [A["x"], A["y1"], zc + A["dz"] / 2], 6)
    zf = zc - A["dz"] / 2 + 1.5                                              # feed contact near the rear end, low on the plate
    p1lo, p1hi = reg([P["x"], A["feed_y"], zf], [A["x"], A["feed_y"], zf])
    GEOM.append(("port1", 99, p1lo, p1hi))
    port1 = fdtd.AddLumpedPort(1, config.PORT_R, p1lo, p1hi, "x", 1.0, priority=7)

    # ---------------- patch board on the housing's +x face (edge-fed, short flush with the board edge) ----------------
    n0 = sm
    tw_eff = tw if tw >= 0.1 else 0.0
    n1 = n0 + max(gap, tw_eff)
    u0 = zc + p["dx"]; v0 = K["patch_v0"] + p["dy"]
    us = u0 - L / 2
    ub0, ub1 = us, us + K["board_u"]
    vb0, vb1 = v0 - W / 2 - K["board_bot_margin"], v0 + W / 2 + K["board_top_margin"]
    g2 = lambda n, u, v: [n, v, u]
    def gbox(prop, nr, ur, vr, prio): add(prop, g2(nr[0], ur[0], vr[0]), g2(nr[1], ur[1], vr[1]), prio)
    if tw_eff > 0: gbox(mat("water_film", "water"), (n0, n0 + tw_eff), (ub0, ub1), (vb0, vb1), 8)
    if gap > tw_eff: gbox(mat("cling_film", "film"), (n0 + tw_eff, n1), (ub0, ub1), (vb0, vb1), 8)
    gbox(mat("fr4", "fr4"), (n1, n1 + T), (ub0, ub1), (vb0, vb1), 8)
    foil = csx.AddMetal("foil"); cu = csx.AddMetal("ground"); shortp = csx.AddMetal("short")
    gbox(foil, (n1, n1), (us, us + L), (v0 - W / 2, v0 + W / 2), 10)
    gbox(cu, (n1 + T, n1 + T), (ub0, ub1), (vb0, vb1), 10)
    gbox(shortp, (n1, n1 + T), (us, us), (v0 - W / 2, v0 + W / 2), 10)
    gbox(foil, (n1, n1), (us + fx - 1.5, us + fx + 1.5), (v0 + W / 2, vb1), 10)             # 3 mm feed line to the board's top edge
    a, b = reg(g2(n1, us + fx, vb1), g2(n1 + T, us + fx, vb1))
    GEOM.append(("port2", 99, a, b))
    port2 = fdtd.AddLumpedPort(2, config.PORT_R, a, b, "x", 0, priority=11)

    # ---------------- water background, mesh ----------------
    pad = p["water_pad"] + 8 * RES_MAX
    lo = [min(bx[0][i] for bx in boxes) for i in range(3)]; hi = [max(bx[1][i] for bx in boxes) for i in range(3)]
    dlo = [snap(l - pad) for l in lo]; dhi = [snap(h + pad) for h in hi]
    mat("water", "water").AddBox(dlo, dhi, priority=0)
    need = {}
    for i, d in enumerate("xyz"):
        pts = sorted({round(c, 6) for bx in boxes for c in (bx[0][i], bx[1][i])})
        hard = {round(v, 6) for nm, pr, lo_, hi_ in GEOM if nm in HARD for v in (lo_[i], hi_[i])}      # metal and port planes: must keep an exact mesh line
        cl = []                                                         # merge lines closer than MESH_TOL: avoids sliver cells (tiny timestep, bad grading)
        for c in pts:
            if cl and c - cl[-1][-1] < MESH_TOL: cl[-1].append(c)
            else: cl.append([c])
        pts = []
        for g in cl:
            hv = [c for c in g if c in hard]
            pts += hv if hv else [round(float(np.mean(g)), 3)]          # a cluster containing sheet planes keeps those exact values (dielectric faces move by <= 0.4 mm)
        need[i] = sorted(hard)
        lines = set(pts) | {dlo[i], dhi[i]}
        for a_, b_ in zip(pts[:-1], pts[1:]):
            dd = b_ - a_
            if 0.05 < dd <= 3.0: lines |= set(np.linspace(a_, b_, (1 if dd < 0.8 else max(2, math.ceil(dd / THIN_STEP))) + 1))   # layers under 0.8 mm get one cell (keeps the timestep up)
        mesh.AddLine(d, sorted(lines))
    mesh.SmoothMeshLines("all", RES_MAX, 1.3)
    bad = []                                                             # every metal / port plane must sit exactly on a mesh line, or openEMS silently drops the primitive
    for i, d in enumerate("xyz"):
        ln = np.array(mesh.GetLines(i)); bad += [(d, v) for v in need[i] if np.min(np.abs(ln - v)) > 1e-3]
    if bad: raise RuntimeError("metal/port planes not on mesh lines (would be dropped): %s" % bad[:6])
    ncells = int(np.prod([mesh.GetQtyLines(i) - 1 for i in range(3)]))
    return fdtd, csx, port1, port2, ncells


DEFAULTS = dict(L=13.0, W=20.0, feed_x=4.0, gap=1.0, t_water=0.01, dx=0.0, dy=0.0, plate_zc=-17.0, water_pad=15.0)

if __name__ == "__main__":
    p = dict(DEFAULTS)
    for a in sys.argv[1:]:
        if "=" in a: k, v = a.split("="); p[k] = float(v)
    sp = os.path.join(config.SOLVER_TMP, "view_c2"); os.makedirs(sp, exist_ok=True)
    fdtd, csx, _, _, n = build(p, sp)
    print("case:", case_name(p), " cells:", n)
    xml = os.path.join(sp, "model.xml"); csx.Write2XML(xml); print("wrote", xml)
    if "--view" in sys.argv:
        from CSXCAD import AppCSXCAD_BIN; os.system('"%s" "%s"' % (AppCSXCAD_BIN, xml))
