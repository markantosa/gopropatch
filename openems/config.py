"""Shared parameters for the GoPro patch-coupler sim (units: mm, Hz).
Values come from archive/briefs/Simulation brief GoPro underwater Wi-Fi patch coupler.md.
Paths: set OPENEMS_HOME (openEMS install folder, contains openEMS.exe and the DLLs) and SOLVER_TMP (scratch folder for big field dumps) to match your machine."""
import os, sys
os.environ.setdefault("CSXCAD_INSTALL_PATH", os.environ.get("OPENEMS_HOME", r"C:\sim\openEMS\openEMS"))
if os.path.isdir(os.environ["CSXCAD_INSTALL_PATH"]):
    os.add_dll_directory(os.environ["CSXCAD_INSTALL_PATH"])
    os.environ["PATH"] = os.environ["CSXCAD_INSTALL_PATH"] + os.pathsep + os.environ["PATH"]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS, TOUCH, PLOTS, STENCIL = (os.path.join(ROOT, d) for d in ("runs", "touchstone", "plots", "stencil"))
DATA = os.path.join(ROOT, "data")
RESULTS_CSV = os.environ.get("RESULTS_CSV", os.path.join(DATA, "results_case2.csv"))
SOLVER_TMP = os.environ.get("SOLVER_TMP", r"C:\sim\openems_runs")      # big FDTD field dumps stay outside the project

F0 = 2.437e9
F_BAND = (2.3e9, 2.6e9)                  # narrowed from 2.2-2.7 for speed (brief allows)
PORT_R = 50.0

# nominal parameters (all sweepable)
NOM = dict(loc=1, L=15.0, W=20.0, feed_x=4.0, gap=1.0, gap_in=1.0, t_water=0.01,
           dx=0.0, dy=0.0, water_pad=15.0,
           plate=0.0, plate_zc=-17.0, build=0.0)   # plate=1: 12x13 mm sheet-metal antenna on the right wall; build=1: edge-fed, short flush with board edge
FIXED = dict(
    gnd=30.0, fr4_t=1.6, housing_wall=2.5, shell_wall=2.0, latch_h=10.0,
    cam=(71.0, 50.0, 34.0), internals=(65.0, 44.0, 25.0),
    crop=30.0,                            # model only a 30 x 30 x full-depth corner (brief says ~40; trimmed for cell count)
    ant_x=-8.0, ant_len=22.0, ant_w=2.0,  # ASSUMED monopole; confirm from FCC ID photos
    patch_centre={1: (-17.0, -12.0), 2: (-10.0, -10.0)},  # (u, v) on the face: loc1 u=z,v=y; loc2 u=x,v=y
)

# materials: (epsilon_r, conductivity S/m) at 2.437 GHz; kappa = 2*pi*f*eps0*epsr*tand
import numpy as np
EPS0 = 8.854187817e-12
def kappa(er, tand, f=F0): return 2*np.pi*f*EPS0*er*tand
MAT = dict(
    water=(78.0, kappa(78.0, 0.13)),      # constant-eps stand-in for Debye water
    fr4=(4.3, kappa(4.3, 0.02)),
    pc=(2.9, kappa(2.9, 0.01)),           # housing + camera shell
    air=(1.0, 0.0),
    film=(2.3, kappa(2.3, 0.001)),        # cling film (polyethylene)
)
SIGMA_AL, SIGMA_CU = 3.5e7, 5.8e7

def case_name(p):
    f = lambda v: ("%g" % v).replace(".", "p").replace("-", "m")
    n = "loc%d_L%s_fx%s_g%s_gi%s_w%s" % (p["loc"], f(p["L"]), f(p["feed_x"]), f(p["gap"]), f(p["gap_in"]), f(p["t_water"]))
    if p["dx"] or p["dy"]: n += "_dx%s_dy%s" % (f(p["dx"]), f(p["dy"]))
    if p.get("plate"): n += "_pl1z%s" % f(p["plate_zc"])
    if p.get("build"): n += "_bd1"
    return n

# ---------------------------------------------------------------------------------------------
# CASE v2: housing and camera as MEASURED from the photos in "gopro case measurements/" (session 2).
# Camera frame (mm): x right as seen from the LENS end (+x face = antenna and button side),
# y up with the camera TOP face at y = 0 (negative = down toward the mount), z toward the lens with the camera front face at z = 0.
# Each value: see docs/CASE_MODEL_V2.md for source and uncertainty (photo values are about +-1 mm).
# ---------------------------------------------------------------------------------------------
CASE2 = dict(
    cam=(71.8, 50.8, 33.6),            # W x H x D (spec sheet)
    shell_wall=1.6,                    # camera plastic shell (assumed)
    side_margin=5.15,                  # camera outer wall to housing outer face on the +x side = (82.1 - 71.8) / 2 (caliper)
    housing_wall=2.5,                  # clear polycarbonate wall (assumed; the rest of side_margin is air gap)
    crop_x=28.0, crop_y=42.0,          # model only a corner: x in [-28, ...], y in [-42, ...], full depth
    hz_rear=-39.3, hz_front=2.5,       # housing outer rear / clear front plane (photo 4: 45.3 mm rear to bezel front)
    cav_rear=-34.6, cav_front=1.0,     # air cavity around the camera
    latch=dict(y1=7.2, z0=-39.3, z1=-6.9),            # black latch over the top rear (photo 3: ~7.2 mm above the camera top, 32 mm long)
    bezel=dict(z0=2.5, z1=5.9, y0=-42.4, y1=1.5, x_over=3.0),   # black lens-bezel frame in front (overhang uncertain)
    button=dict(zc=-18.4, yc=-30.2, w=15.0, h=14.0, prot=3.5, cap_w=10.5, cap_h=8.0),   # clear frame, protrudes 3-4 mm (user)
    pec_block=dict(x=-5.0, ytop=-5.0, z0=-29.5, z1=-4.5),        # stand-in for board + battery (assumption)
    plate=dict(x=-2.1, y0=-20.0, y1=-7.3, dz=12.0, feed_y=-19.0),  # FCC drawing 11.98 x 13.00 mm; SAR report: 2.1 mm in, 7.3 mm below top
    patch_v0=-12.0,                    # default patch centre height (clears the button frame top at y = -23.2)
    board_u=21.0, board_top_margin=5.0, board_bot_margin=1.0,
)
