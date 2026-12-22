"""Case for the printed patch mount ('patch mount.stl') on a GoPro Hero13.

Takes the found sleeve 'gopro_protection_case.stl' and:
  * cuts a notch in its +x wall / top-right corner where the mount sits,
  * adds C-rails + bottom stop so the mount slides in from above and is held against the camera.
Frames: case = STL frame (x right, y up, z from open back to front).
        mount = mount STL frame: x_m long axis (cap end at -22, tray end at +13.8),
        z_m thickness (+z_m points at the camera, wall plane z_m ~ 1.1), y_m width (+-8.9).
Run: python build_patch_case.py     (numpy, trimesh, manifold3d)
"""
import os, numpy as np, trimesh
import manifold3d as mf

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- measured from the sleeve STL ----
X_IN, Y_TOP = 163.75, 153.25      # inner face of the +x wall, inner face of the top wall (= camera top)
Z_FRONT = 34.5                    # front end of the sleeve on the lens-bump side

# ---- mount geometry from 'patch mount.stl' ----
WALL_ZM = 1.1                     # camera wall plane in mount z (slot top 0.8 + ~0.3 PTFE)
TOP_XM = -9.0                     # mount x where the camera top plane is (end of the corner curve)
HALF_W = 8.9                      # mount half width (y_m)
X_PLATE_IN, X_PLATE_OUT = -1.6, -6.0   # base plate z_m range
XM_MIN, XM_MAX = -22.0, 13.8
CAP_ZM = 10.5

# ---- placement / clearances ----
ZC = 13.5        # case z of the mount centre = centre of the sleeve's button window (z 7..20); mount spans z 4.6..22.4
CLR = 0.25       # sliding clearance
LIP = 1.5        # rail lip overlap on the plate edge (sideways)
LIP_T = 2.0      # lip thickness (outward)
GUIDE = 2.4      # side guide wall thickness
STOP_T = 2.5     # bottom stop height
RAIL_TOP = 155.25 # rails end flush with the sleeve's top wall (cap + cable continue freely above)
Y_TOP_OUT = 155.25 # outer face of the sleeve top wall
X_WALL_OUT = 165.75 # outer face of the sleeve +x wall
FIL = 2.0        # concave fillet radius where the rails meet the sleeve walls

def x_c(zm): return X_IN + WALL_ZM - zm       # mount z_m -> case x
def y_c(xm): return Y_TOP - (xm - TOP_XM)     # mount x_m -> case y

def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def load(path):
    t = trimesh.load(path)
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                               tri_verts=np.asarray(t.faces, np.uint32)))

def to_trimesh(m):
    mm = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=True)
    t.merge_vertices()
    return t

def mount_profile():
    """(x_m, z_m) outline of the mount at y_m=5 (same as y_m=0 apart from the cable window)."""
    t = trimesh.load(os.path.join(HERE, "patch mount.stl"))
    s = t.section(plane_origin=[0, 5, 0], plane_normal=[0, 1, 0])
    loop = max(s.discrete, key=lambda e: len(e))
    return loop[:, [0, 2]]

def extrude_mount(poly_xz, half=HALF_W):
    """Profile (x_m,z_m) -> solid in CASE coordinates (proper rotation: y_m -> -z_c)."""
    p = mf.CrossSection([np.asarray(poly_xz, float)])
    m = mf.Manifold.extrude(p, 2 * half).translate([0, 0, -half])   # local (a=x_m, b=z_m, c=y_m)
    # x_c = -b + X0 ; y_c = -a + Y0 ; z_c = -c + ZC   (det = +1)
    M = [[0, -1, 0, X_IN + WALL_ZM], [-1, 0, 0, Y_TOP + TOP_XM], [0, 0, -1, ZC]]
    return m.transform(np.array(M, float))

def camera_corner_solid(poly_xz):
    """Camera's top-right corner = the mount's concave curve; camera is everything z_m>=1.1 / x_m>=-9 behind it."""
    pts = poly_xz[(poly_xz[:, 0] > TOP_XM - 0.05) & (poly_xz[:, 0] < -1.9) & (poly_xz[:, 1] > WALL_ZM - 0.05) & (poly_xz[:, 1] < CAP_ZM + 0.05)]
    # the curve points, ordered from the top end (x=-9) to the wall end (x=-2)
    curve = pts[np.argsort(pts[:, 0])]
    curve = curve[curve[:, 1] > WALL_ZM + 0.01]
    curve = curve[np.argsort(curve[:, 0])]
    poly = np.vstack([[TOP_XM, 60], curve, [curve[-1, 0], WALL_ZM], [60, WALL_ZM], [60, 60]])
    return extrude_mount(poly, half=30) ^ box(92.25, X_IN, 102.75, Y_TOP, 0.5, 34.0)

def rrect(x0, x1, y0, y1):
    return mf.CrossSection([np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)])

def round_convex(cs, r):
    """Fillet every convex corner of a 2D section (open = shrink then grow, round joins)."""
    return cs.offset(-r, mf.JoinType.Round, 2.0, 24).offset(r, mf.JoinType.Round, 2.0, 24)

def prism_xz(cs, y0, y1):
    """2D section in (x, z) extruded along y."""
    m = mf.Manifold.extrude(cs, y1 - y0)                # local (a=x, b=z, c=y)
    return m.transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]], float))

def prism_xy(cs, z0, z1):
    return mf.Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])

def cavity_prism():
    """The sleeve's inner cavity as a solid, from the z=3 section of the sleeve STL (clean, no windows)."""
    t = trimesh.load(os.path.join(HERE, "gopro_protection_case.stl"))
    sec = t.section(plane_origin=[0, 0, 3.0], plane_normal=[0, 0, 1])
    loops = [np.asarray(e)[:, :2] for e in sec.discrete]
    def span(p): return (p[:, 0].max() - p[:, 0].min()) * (p[:, 1].max() - p[:, 1].min())
    inner = sorted(loops, key=span)[0]
    # grown 0.05 mm so the fill's inner face sits inside the sleeve wall (no coincident faces -> no slivers)
    return prism_xy(mf.CrossSection([inner]).offset(0.05, mf.JoinType.Round, 2.0, 48), -1.0, 40.0)

def build():
    """Sleeve + one smooth boss on the +x wall. The mount slides into a pocket in the boss from the top;
    the boss's solid outer plate takes the camera's squeeze."""
    case = load(os.path.join(HERE, "gopro_protection_case.stl"))
    zlo, zhi = ZC - HALF_W - CLR, ZC + HALF_W + CLR     # pocket width (mount + clearance)
    z_end = zhi + GUIDE                                  # boss front face
    y_stop = y_c(XM_MAX) - CLR                           # pocket floor (mount rests on it)
    y_bot = y_stop - STOP_T                              # boss underside
    x_pocket = x_c(X_PLATE_OUT) + CLR                    # pocket outer face (plate outer face + clearance)
    x_out = x_pocket + LIP_T                             # boss outer face
    x0 = X_IN + 0.65                                     # boss starts inside the sleeve wall
    R, RB = 1.6, 2.2                                     # convex radii (side edges, underside/top edges)

    # 1. cut the notch through the sleeve (right wall, top wall tail, corner) over the pocket width
    case = case - box(x_c(CAP_ZM) - 0.3, 175, y_stop, 175, zlo, zhi)

    # 2. boss = one rounded solid. Plan section (x, z) = block + wall strip; closing makes the concave
    #    fillet into the wall, opening rounds the outer convex corners. Same in the (x, y) section.
    wall_z = rrect(X_IN, X_WALL_OUT, -3.0, 45.0)
    blk_z = rrect(x0, x_out, -3.0, z_end)
    sec_z = round_convex((blk_z + wall_z).offset(FIL, mf.JoinType.Round, 2.0, 48).offset(-FIL, mf.JoinType.Round, 2.0, 48), R)
    boss = prism_xz(sec_z, y_bot - FIL - 1.0, Y_TOP_OUT) ^ box(x0, 200, 0, 300, 0, z_end + FIL)
    wall_y = rrect(X_IN, X_WALL_OUT, 100.0, Y_TOP_OUT)
    blk_y = rrect(x0, x_out, y_bot, Y_TOP_OUT)
    sec_y = round_convex((blk_y + wall_y).offset(FIL, mf.JoinType.Round, 2.0, 48).offset(-FIL, mf.JoinType.Round, 2.0, 48), RB)
    boss = boss ^ prism_xy(sec_y, -5, 45)
    case = case + boss
    # fill the little void between the sleeve's rounded top-right corner and the boss (flush with the top wall)
    #    (filled against the sleeve's real outline, taken from a clean section at z=3)
    orig = load(os.path.join(HERE, "gopro_protection_case.stl"))
    cavity = cavity_prism()
    for z0, z1 in ((0.0, zlo), (zhi, z_end)):
        fill = box(154.5, x0 + 0.3, 145.0, Y_TOP_OUT, z0, z1) - cavity
        case = case + fill

    # 3. carve the pocket (open at the top and toward the camera) and keep the floor outside the
    #    wall plane so it never reaches into the button window
    case = case - box(154.05, x_pocket, y_stop, 175, zlo, zhi)
    case = case - box(X_IN - 1.0, X_WALL_OUT + 0.15, y_bot - 0.5, y_stop, 7.0, 20.0)   # window z 7..20: keep it clear of the boss
    return case

def main():
    case = build()
    out = to_trimesh(case); out.export(os.path.join(HERE, "gopro_patch_case.stl"))
    print("case watertight:", out.is_watertight, " volume", round(out.volume), " extents", np.round(out.extents, 1))

    prof = mount_profile()
    mount = extrude_mount(prof)
    cam = camera_corner_solid(prof)
    v = lambda m: round(m.volume(), 3)
    print("mount volume", v(mount), "(STL says 4879 with the cable window filled)")
    print("mount and case (0 = fits)            :", v(mount ^ case))
    sweep = mf.Manifold.batch_boolean([mount.translate([0, d, 0]) for d in np.linspace(0, 45, 91)], mf.OpType.Add)
    print("slide-in path from 45 mm above and case:", v(sweep ^ case), "(0 = free)")
    print("camera corner and mount               :", v(cam ^ mount), "(0 = just touching)")
    print("camera corner and case                :", v(cam ^ case))
    b = mount.bounding_box()
    print("mount in case coords: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (b[0], b[3], b[1], b[4], b[2], b[5]))

if __name__ == "__main__":
    main()
