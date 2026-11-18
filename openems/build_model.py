"""Build the cropped GoPro + housing + patch-coupler model in openEMS.
Global frame (mm): camera right face x=0, top face y=0, lens/front face z=0, camera spans z in [-34,0],
cropped to x,y in [-crop,0]. Patch stack frame (n,u,v): loc1 -> (x,z,y) on the right face; loc2 -> (z,x,y) on the front face.
Run with --view to write the geometry XML and open it in AppCSXCAD for the visual check."""
import config, os, sys, math, numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS

GEOM = []   # (property name, lo, hi) for each primitive, used by render_model.py
RES_MAX = float(os.environ.get("RES_MAX", 2.5))  # max cell (mm); lambda in water ~13 mm, far water is lossy
THIN_STEP = float(os.environ.get("THIN_STEP", 1.0))

def build(p, sim_path, nrts=60000, end=1e-4):
    F = config.FIXED; M = config.MAT
    C, hw, sw, gi = F["crop"], F["housing_wall"], F["shell_wall"], p["gap_in"]
    cx, cy, cz = F["cam"]; ix, iy, iz = F["internals"]
    loc, L, W, fx, gap, tw = int(p["loc"]), p["L"], p["W"], p["feed_x"], p["gap"], p["t_water"]
    G, T = F["gnd"], F["fr4_t"]

    fdtd = openEMS(NrTS=nrts, EndCriteria=end)
    fdtd.SetGaussExcite(config.F0, 0.35e9)
    fdtd.SetBoundaryCond(["PML_8"] * 6)
    csx = ContinuousStructure(); fdtd.SetCSX(csx)
    mesh = csx.GetGrid(); mesh.SetDeltaUnit(1e-3)

    GEOM.clear(); boxes = []                                    # (lo[3], hi[3]) for meshing / bounding box
    snap = lambda c: round(c * 20) / 20                 # 0.05 mm grid: avoids sliver cells
    def reg(a, b):
        a = [snap(c) for c in a]; b = [snap(c) for c in b]
        lo = [min(i, j) for i, j in zip(a, b)]; hi = [max(i, j) for i, j in zip(a, b)]; boxes.append((lo, hi)); return lo, hi
    def mat(name, key):
        er, k = M[key]; return csx.AddMaterial(name, epsilon=er, kappa=k)
    def add(prop, a, b, prio):
        lo, hi = reg(a, b); prop.AddBox(lo, hi, priority=prio); GEOM.append((prop.GetName(), prio, lo, hi))

    # ---- housing (PC): outer shell, air cavity, latch ----
    hz0, hz1 = -cz - gi - hw, gi + hw
    pc_h = mat("housing", "pc"); air_h = mat("air_gap_in", "air")
    add(pc_h, [-C - hw, -C - hw, hz0], [gi + hw, gi + hw, hz1], 1)
    add(air_h, [-C, -C, -cz - gi], [gi, gi, gi], 2)
    add(pc_h, [-C - hw, gi + hw, hz0], [gi + hw, F["latch_h"], -14.0], 1)       # latch: top rear, 10 mm above camera top
    # ---- camera shell, inner air, PEC internals ----
    add(mat("cam_shell", "pc"), [-C, -C, -cz], [0, 0, 0], 3)
    add(mat("cam_air", "air"), [-C, -C, -cz + sw], [-sw, -sw, -sw], 4)
    mx, my = (cx - ix) / 2 + sw, (cy - iy) / 2 + sw
    zc = (-cz + sw + (-sw)) / 2
    pec = csx.AddMetal("internals")
    add(pec, [-C, -C, zc - iz / 2], [-mx, -my, zc + iz / 2], 5)
    # ---- internal antenna ----
    if p.get("plate", 0):
        # FCC SAR report: plate 2.1 mm in from the right edge, 7.3 mm below the top, ~12.7 mm tall; FCC drawing: 12 x 13 mm sheet metal
        xp, zcp = -2.5, p["plate_zc"]
        ant = csx.AddMetal("antenna")
        add(ant, [xp, -20.3, zcp - 6.0], [xp, -7.3, zcp + 6.0], 6)
        zf = zcp - 4.5                                          # feed contact near one z-end, low on the plate (hatched contact area in the drawing)
        p1lo, p1hi = reg([-mx, -19.0, zf], [xp, -19.0, zf]); pdir = "x"
    else:
        y_pec_top = -my
        y_strip = -sw - 0.5
        z_feed = zc + iz / 2 - 1.5
        ant = csx.AddMetal("antenna")
        add(ant, [F["ant_x"] - F["ant_w"] / 2, y_strip, z_feed - F["ant_len"]], [F["ant_x"] + F["ant_w"] / 2, y_strip, z_feed], 6)
        p1lo, p1hi = reg([F["ant_x"], y_pec_top, z_feed], [F["ant_x"], y_strip, z_feed]); pdir = "y"
    GEOM.append(("port1", 99, p1lo, p1hi))
    port1 = fdtd.AddLumpedPort(1, config.PORT_R, p1lo, p1hi, pdir, 1.0, priority=7)

    # ---- patch stack ----
    u0, v0 = F["patch_centre"][loc]; u0 += p["dx"]; v0 += p["dy"]
    n0 = gi + hw
    tw_eff = tw if tw >= 0.1 else 0.0              # sub-0.1 mm film is not meshed (would stall the FDTD timestep)
    n1 = n0 + max(gap, tw_eff)
    g2 = lambda n, u, v: [n, v, u] if loc == 1 else [u, v, n]
    def gbox(prop, nr, ur, vr, prio):
        add(prop, g2(nr[0], ur[0], vr[0]), g2(nr[1], ur[1], vr[1]), prio)
    us = u0 - L / 2
    build = int(p.get("build", 0))
    ub0, ub1 = (us, us + p.get("board_u", 22.0)) if build else (u0 - G / 2, u0 + G / 2)   # buildable: short edge flush with the board edge
    if tw_eff > 0: gbox(mat("water_film", "water"), (n0, n0 + tw_eff), (ub0, ub1), (v0 - G / 2, v0 + G / 2), 8)
    if gap > tw_eff: gbox(mat("cling_film", "film"), (n0 + tw_eff, n1), (ub0, ub1), (v0 - G / 2, v0 + G / 2), 8)
    gbox(mat("fr4", "fr4"), (n1, n1 + T), (ub0, ub1), (v0 - G / 2, v0 + G / 2), 8)
    foil = csx.AddMetal("foil")   # PEC: skin depth (~2 um) << sheet thickness, loss is negligible; ConductingSheet went unstable
    cu = csx.AddMetal("ground")
    shortp = csx.AddMetal("short")
    gbox(foil, (n1, n1), (us, us + L), (v0 - W / 2, v0 + W / 2), 10)
    gbox(cu, (n1 + T, n1 + T), (ub0, ub1), (v0 - G / 2, v0 + G / 2), 10)
    gbox(shortp, (n1, n1 + T), (us, us), (v0 - W / 2, v0 + W / 2), 10)
    if build:   # edge-launch SMA: 3 mm foil line from the board's top edge to the patch edge, port at the board edge
        gbox(foil, (n1, n1), (us + fx - 1.5, us + fx + 1.5), (v0 + W / 2, v0 + G / 2), 10)
        a, b = reg(g2(n1, us + fx, v0 + G / 2), g2(n1 + T, us + fx, v0 + G / 2))
    else:
        a, b = reg(g2(n1, us + fx, v0), g2(n1 + T, us + fx, v0))
    GEOM.append(("port2", 99, a, b))
    port2 = fdtd.AddLumpedPort(2, config.PORT_R, a, b, "x" if loc == 1 else "z", 0, priority=11)   # passive: only port 1 is excited

    # ---- water background sized from the structure ----
    pad = p["water_pad"] + 8 * RES_MAX             # PML sits inside the box, so add its thickness
    lo = [min(bx[0][i] for bx in boxes) for i in range(3)]; hi = [max(bx[1][i] for bx in boxes) for i in range(3)]
    dlo = [snap(l - pad) for l in lo]; dhi = [snap(h + pad) for h in hi]
    mat("water", "water").AddBox(dlo, dhi, priority=0)

    # ---- mesh: lines at every face, thin layers subdivided, graded to RES_MAX ----
    for i, d in enumerate("xyz"):
        pts = sorted({round(c, 6) for bx in boxes for c in (bx[0][i], bx[1][i])})
        lines = set(pts) | {dlo[i], dhi[i]}
        for a_, b_ in zip(pts[:-1], pts[1:]):
            dd = b_ - a_
            if dd > 0.05 and dd <= 3.0:
                n = max(2, math.ceil(dd / THIN_STEP)); lines |= set(np.linspace(a_, b_, n + 1))
        mesh.AddLine(d, sorted(lines))
    mesh.SmoothMeshLines("all", RES_MAX, 1.3)
    ncells = int(np.prod([mesh.GetQtyLines(i) - 1 for i in range(3)]))
    return fdtd, csx, port1, port2, ncells

if __name__ == "__main__":
    p = dict(config.NOM)
    for a in sys.argv[1:]:
        if "=" in a: k, v = a.split("="); p[k] = float(v)
    sp = os.path.join(config.SOLVER_TMP, "view"); os.makedirs(sp, exist_ok=True)
    fdtd, csx, _, _, n = build(p, sp)
    print("cells:", n)
    xml = os.path.join(sp, "model.xml"); csx.Write2XML(xml); print("wrote", xml)
    if "--view" in sys.argv:
        from CSXCAD import AppCSXCAD_BIN; os.system('"%s" "%s"' % (AppCSXCAD_BIN, xml))
