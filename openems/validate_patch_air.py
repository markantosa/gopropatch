"""Validation: shorted patch alone in air; expect S11 dip near 2.44 GHz."""
import config, os, sys, numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

p = dict(config.NOM); F = config.FIXED
for a in sys.argv[1:]:
    k, v = a.split("="); p[k] = float(v)
L, W, fx, G, T = p["L"], p["W"], p["feed_x"], F["gnd"], F["fr4_t"]
path = os.path.join(config.SOLVER_TMP, "validate_air"); os.makedirs(path, exist_ok=True)

fdtd = openEMS(NrTS=60000, EndCriteria=1e-4)
fdtd.SetGaussExcite(config.F0, 0.35e9)
fdtd.SetBoundaryCond(["PML_8"]*6)
csx = ContinuousStructure(); fdtd.SetCSX(csx)
mesh = csx.GetGrid(); mesh.SetDeltaUnit(1e-3)
res = 2.0
pad = 30
mesh.AddLine("x", [-G/2-pad, G/2+pad]); mesh.AddLine("y", [-G/2-pad, G/2+pad]); mesh.AddLine("z", [-pad, T+pad])

fr4 = csx.AddMaterial("fr4", epsilon=config.MAT["fr4"][0], kappa=config.MAT["fr4"][1])
fr4.AddBox([-G/2, -G/2, 0], [G/2, G/2, T], priority=1)
gnd = csx.AddConductingSheet("gnd", conductivity=config.SIGMA_CU, thickness=35e-3)
gnd.AddBox([-G/2, -G/2, 0], [G/2, G/2, 0], priority=10)
xs = -L/2                                  # short edge
patch = csx.AddConductingSheet("patch", conductivity=config.SIGMA_AL, thickness=50e-3)
patch.AddBox([xs, -W/2, T], [xs+L, W/2, T], priority=10)
short = csx.AddConductingSheet("short", conductivity=config.SIGMA_AL, thickness=50e-3)
short.AddBox([xs, -W/2, 0], [xs, W/2, T], priority=10)
fdtd.AddEdges2Grid(dirs="xy", properties=[gnd, patch, short], metal_edge_res=res/3)
mesh.AddLine("z", np.linspace(0, T, 4))
port = fdtd.AddLumpedPort(1, config.PORT_R, [xs+fx, 0, 0], [xs+fx, 0, T], "z", 1.0, priority=5, edges2grid="xy")
mesh.SmoothMeshLines("all", res, 1.4)

fdtd.Run(path, cleanup=True)
f = np.linspace(2.0e9, 3.0e9, 401)
port.CalcPort(path, f)
s11 = 20*np.log10(np.abs(port.uf_ref/port.uf_inc))
fr = f[np.argmin(s11)]
print("RESULT resonance %.3f GHz, S11min %.1f dB (target ~2.44 GHz)" % (fr/1e9, s11.min()))
plt.plot(f/1e9, s11); plt.xlabel("Frequency (GHz)"); plt.ylabel("S11 (dB)"); plt.grid()
plt.savefig(os.path.join(config.PLOTS, "validate_patch_air.png"), dpi=300)
