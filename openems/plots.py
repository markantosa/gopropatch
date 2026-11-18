"""S21 vs frequency for the best cases, and S21 at 2.437 GHz vs each swept parameter. PNG, 300 dpi."""
import config, os, json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

df = pd.read_csv(config.RESULTS_CSV)
os.makedirs(config.PLOTS, exist_ok=True)
base = json.load(open(os.path.join(config.DATA, "sweep_summary.json")))["best"] if os.path.exists(os.path.join(config.DATA, "sweep_summary.json")) else dict(config.NOM)
UNITS = dict(loc="mount location (1=side, 2=front)", L="patch length L (mm)", feed_x="feed position from short (mm)",
             t_water="water film thickness (mm)", gap="gap patch-housing (mm)", dx="offset dx along length (mm)",
             dy="offset dy along width (mm)", gap_in="inner air gap (mm)")
close = lambda a, b: abs(float(a) - float(b)) < 1e-9
def sub(vary):
    """rows where every parameter except `vary` (a tuple) equals the best/base value"""
    m = np.ones(len(df), bool)
    for k in ("loc", "L", "feed_x", "gap", "gap_in", "t_water", "dx", "dy"):
        if k not in vary: m &= np.isclose(df[k].astype(float), float(base[k]))
    return df[m].sort_values(vary[0])
for key in ("loc", "L", "feed_x", "t_water", "gap", "gap_in"):
    s = sub((key,))
    if len(s) < 2: continue
    plt.figure(figsize=(5, 3.5)); plt.plot(s[key], s["S21_dB"], "o-"); plt.grid(True)
    plt.xlabel(UNITS[key]); plt.ylabel("S21 at 2.437 GHz (dB)"); plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS, "S21_vs_%s.png" % key), dpi=300); plt.close()
for key in ("dx", "dy"):
    s = df[(np.isclose(df[("dy" if key == "dx" else "dx")].astype(float), 0)) & np.isclose(df["L"].astype(float), float(base["L"])) & np.isclose(df["feed_x"].astype(float), float(base["feed_x"])) & np.isclose(df["gap"].astype(float), float(base["gap"])) & np.isclose(df["gap_in"].astype(float), float(base["gap_in"])) & np.isclose(df["t_water"].astype(float), float(base["t_water"])) & (df["loc"] == int(base["loc"]))].sort_values(key)
    if len(s) < 2: continue
    plt.figure(figsize=(5, 3.5)); plt.plot(s[key], s["S21_dB"], "o-"); plt.grid(True)
    plt.xlabel(UNITS[key]); plt.ylabel("S21 at 2.437 GHz (dB)"); plt.tight_layout()
    plt.savefig(os.path.join(config.PLOTS, "S21_vs_%s.png" % key), dpi=300); plt.close()

# S21 vs frequency: top 3 cases by S21
plt.figure(figsize=(6, 3.8))
for _, r in df.sort_values("S21_dB", ascending=False).head(3).iterrows():
    fn = os.path.join(config.TOUCH, r["case"] + ".s2p")
    if not os.path.exists(fn): continue
    d = np.loadtxt(fn, comments=("!", "#")); f = d[:, 0]; s21 = d[:, 3] + 1j * d[:, 4]
    plt.plot(f, 20 * np.log10(abs(s21)), label=r["case"])
plt.axvline(2.437, color="gray", ls=":"); plt.grid(True); plt.legend(fontsize=6)
plt.xlabel("Frequency (GHz)"); plt.ylabel("S21 (dB)"); plt.tight_layout()
plt.savefig(os.path.join(config.PLOTS, "S21_vs_frequency_best.png"), dpi=300); plt.close()
print("plots written to", config.PLOTS)
