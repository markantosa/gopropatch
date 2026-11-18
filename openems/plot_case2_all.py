"""All campaign-2 results (results_case2.csv): S21 at 2.437 GHz vs each swept parameter. PNG 300 dpi -> plots/case2_all.png"""
import os, re, csv
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "data", "results_case2.csv")))]
def F(r, k): return float(r[k])
def sel(**kw):
    out = []
    for r in rows:
        n = r["case"]
        if n.endswith("_remesh_control") or n.endswith("_pad20"): continue
        if all(abs(F(r, k) - v) < 1e-9 for k, v in kw.items() if k != "hw") and (("hw" in kw) == ("_hw" in n)): out.append(r)
    return out
base = dict(L=14.0, feed_x=4.0, gap=1.0, t_water=0.01, dx=4.0, dy=0.0)
fig, ax = plt.subplots(2, 3, figsize=(15, 8.4)); ax = ax.ravel()
def line(a, key, title, xl, fixed, extra=None):
    rr = [r for r in sel(**{k: v for k, v in fixed.items() if k != key}) if r["case"].endswith("_zm17")]
    pts = sorted((F(r, key), F(r, "S21_dB")) for r in rr); a.plot(*zip(*pts), "o-"); a.set_title(title, fontsize=10); a.set_xlabel(xl); a.set_ylabel("S21 (dB)"); a.grid(True, alpha=0.4)
line(ax[0], "L", "Patch length (dx +4, feed 4, gap 1)", "L (mm)", {**base})
line(ax[1], "feed_x", "Feed position from the short (L 14)", "feed_x (mm)", {**base})
line(ax[2], "gap", "Cling-film gap (L 14)", "gap (mm)", {**base})
line(ax[3], "t_water", "Water film in the gap: the seal (L 14)", "water film (mm)", {**base})
# wall split
hw = [(2.5, -13.83)] + [(float(re.search(r"_hw([\dp]+)", r["case"]).group(1).replace("p", ".")), F(r, "S21_dB")) for r in rows if "_hw" in r["case"]]
hw.sort(); ax[4].plot(*zip(*hw), "o-"); ax[4].set_title("Clear wall thickness (total 5.15 mm side)", fontsize=10); ax[4].set_xlabel("clear wall (mm); the rest is air"); ax[4].set_ylabel("S21 (dB)"); ax[4].grid(True, alpha=0.4)
# alignment (from stage A/B at L = 13)
b13 = dict(base, L=13.0, dx=0.0)
dxp = sorted((F(r, "dx"), F(r, "S21_dB")) for r in sel(**{k: v for k, v in b13.items() if k != "dx"}) if r["case"].endswith("_zm17"))
ax[5].plot(*zip(*dxp), "o-", label="dx (L 13): + toward the lens")
dyp = sorted((F(r, "dy"), F(r, "S21_dB")) for r in sel(**{k: v for k, v in b13.items() if k != "dy"}) if r["case"].endswith("_zm17"))
ax[5].plot(*zip(*dyp), "s--", label="dy (L 13): + up"); ax[5].legend(fontsize=8); ax[5].set_title("Patch position relative to the plate", fontsize=10); ax[5].set_xlabel("shift (mm)"); ax[5].set_ylabel("S21 (dB)"); ax[5].grid(True, alpha=0.4)
fig.suptitle("Campaign 2: measured housing, plate antenna at z = -17 mm (depth unknown), edge-fed patch; S21 at 2.437 GHz", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.96)); out = os.path.join(ROOT, "plots", "case2_all.png"); fig.savefig(out, dpi=300); print("wrote", out)
