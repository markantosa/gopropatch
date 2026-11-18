"""Plots for campaign 2 stages A and B (results_case2.csv): S21 vs plate depth, vs dx, vs dy. PNG 300 dpi."""
import os, re, csv
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "results_case2.csv"))))
def parse(r):
    m = re.search(r"_dx(m?[\dp]+)_dy(m?[\dp]+)_z(m?[\dp]+)$", r["case"]); f = lambda t: float(t.replace("m", "-").replace("p", "."))
    return f(m.group(1)), f(m.group(2)), f(m.group(3))
D = [(*parse(r), float(r["S21_dB"]), r["case"]) for r in rows if re.search(r"_dx.*_dy.*_z", r["case"]) and r["case"].startswith("c2_L13_fx4_g1_w0p01")]
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
# A: patch fixed at z=-17 -> dx = -17 - zc
A = sorted([(zc, s) for dx, dy, zc, s, c in D if dy == 0 and abs(dx + 17 - (-zc) * 0 - (-17 - zc) - (dx + 17 + zc) + (dx + 17 + zc)) >= 0 and abs(dx - (-17 - zc)) < 1e-9])
ax[0].plot([a[0] for a in A], [a[1] for a in A], "o-"); ax[0].set_xlabel("antenna plate depth centre z (mm); patch fixed at z = -17"); ax[0].set_title("A. Where the plate is (unknown)")
B = sorted([(dx, s) for dx, dy, zc, s, c in D if dy == 0 and zc == -17]); ax[1].plot([b[0] for b in B], [b[1] for b in B], "o-"); ax[1].set_xlabel("patch shift dx (mm), + = toward the lens; plate at z = -17"); ax[1].set_title("B1. Patch along the camera depth")
C = sorted([(dy, s) for dx, dy, zc, s, c in D if dx == 0 and zc == -17]); ax[2].plot([c[0] for c in C], [c[1] for c in C], "o-"); ax[2].set_xlabel("patch shift dy (mm), + = up; default centre 12 mm below the camera top"); ax[2].set_title("B2. Patch height (down is blocked by the button)")
for a in ax: a.set_ylabel("S21 at 2.437 GHz (dB)"); a.grid(True, alpha=0.4)
fig.tight_layout(); out = os.path.join(ROOT, "plots", "case2_AB.png"); fig.savefig(out, dpi=300); print("wrote", out)
