"""Near-field heatmaps from field_dump.py: |E| (dB below the dry-case maximum) at 2.437 GHz on three planes, dry vs 0.5 mm water film.
Output: plots/near_field_dry_vs_wet.png, plots/near_field_dry.png.  Usage: python plot_fields.py"""
import os, json, h5py, numpy as np, config
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

FIELDS = os.path.join(os.path.dirname(config.SOLVER_TMP), "fields")
OUTL = dict(foil=("#ff7f00", 1.6, "-"), antenna=("#d62728", 1.8, "-"), ground=("#8c510a", 1.2, "-"), fr4=("#2ca02c", 0.9, "--"), housing=("#444", 0.8, "-"),
            button_frame=("#08306b", 1.0, "-"), cam_shell=("#777", 0.7, ":"), internals=("#000", 0.8, "-"), short=("#e6550d", 1.8, "-"), latch=("#000", 0.6, "-"), bezel=("#000", 0.6, "-"))


def load(tag):
    f = h5py.File(os.path.join(FIELDS, tag, "Efd.h5")); E = f["FieldData/FD/f0"][...]
    ax = [f["Mesh/%s" % c][...] * 1e3 for c in "xyz"]; mag = np.sqrt((np.abs(E) ** 2).sum(axis=0))      # (nx, ny, nz)
    g = json.load(open(os.path.join(FIELDS, tag, "geometry.json"))); s21 = float(open(os.path.join(FIELDS, tag, "s21.txt")).read())
    return mag, ax, g, s21


def centres(a): return np.concatenate([[a[0]], (a[1:] + a[:-1]) / 2, [a[-1]]])
def edges(a): c = centres(a); return c


def draw(ax_, mag, ax, g, plane, val, hlim, vlim, ref, flip_h=False):
    """plane: the fixed axis index (0 x, 1 y, 2 z); the other two are drawn (h = lower index, v = higher)."""
    k = int(np.argmin(abs(ax[plane] - val))); h_i, v_i = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[plane]
    sl = np.take(mag, k, axis=plane)                                       # axes (h_i, v_i)
    dB = 20 * np.log10(np.maximum(sl, 1e-30) / ref)
    X, Y = ax[h_i], ax[v_i]
    m = ax_.pcolormesh(X, Y, np.clip(dB.T if h_i < v_i else dB, -50, 0), cmap="inferno", vmin=-50, vmax=0, shading="nearest", rasterized=True)
    for name, prio, lo, hi in g["geom"]:
        if name not in OUTL or not (lo[plane] - 0.05 <= ax[plane][k] <= hi[plane] + 0.05): continue
        c, lw, ls = OUTL[name]; w, h = hi[h_i] - lo[h_i], hi[v_i] - lo[v_i]
        if w < 0.2 or h < 0.2: ax_.plot([lo[h_i], hi[h_i]], [lo[v_i], hi[v_i]], color=c, lw=lw)
        else: ax_.add_patch(Rectangle((lo[h_i], lo[v_i]), w, h, fill=False, ec=c, lw=lw, ls=ls))
    ax_.set_xlim(*hlim); ax_.set_ylim(*vlim); ax_.set_aspect("equal"); ax_.tick_params(labelsize=6)
    return m, ax[plane][k]


data = {t: load(t) for t in ("dry", "wet")}
ref = np.percentile(data["dry"][0][data["dry"][0] > 0], 99.9)               # common reference: the dry case's 99.9th percentile
P = data["dry"][2]["p"]; K = config.CASE2
yp = -(K["plate"]["y0"] * -1 + K["plate"]["y1"] * -1) / 2 if False else (K["plate"]["y0"] + K["plate"]["y1"]) / 2
zp = P["plate_zc"] + P["dx"]                                              # patch centre depth
xs = K["side_margin"] + 0.5                                               # just outside the housing wall, inside the film
VIEWS = [("A. Top-down section through the plate and patch\n(y = %.1f mm; lens at the top)" % yp, 1, yp, (-12, 24), (-44, 12), "x (mm); the camera wall is at 0", "z (mm)"),
         ("B. Front section through the patch centre\n(z = %.0f mm; seen from the lens end)" % zp, 2, zp, (-12, 24), (-44, 12), "x (mm)", "y (mm); camera top at 0"),
         ("C. Plane just outside the housing wall\n(x = %.1f mm; lens at the left)" % xs, 0, xs, (-44, 12), (-44, 12), "z (mm)", "y (mm)")]


def figure(tags, out, title):
    fig, axs = plt.subplots(len(tags), 3, figsize=(15, 5.0 * len(tags)), squeeze=False, constrained_layout=True)
    for r, t in enumerate(tags):
        mag, ax, g, s21 = data[t]
        for c, (ttl, pl, val, hl, vl, xl, yl) in enumerate(VIEWS):
            a = axs[r][c]; m, used = draw(a, mag, ax, g, pl, val, hl, vl, ref)
            if c == 2: a.invert_xaxis()
            a.set_title(("%s\n" % ("DRY: S21 = %.1f dB" % s21 if t == "dry" else "0.5 mm WATER FILM in the gap: S21 = %.1f dB" % s21)) + ttl if c == 0 else ttl, fontsize=8)
            a.set_xlabel(xl, fontsize=7); a.set_ylabel(yl, fontsize=7)
    cb = fig.colorbar(m, ax=axs, shrink=0.8, pad=0.01); cb.set_label("|E| at 2.437 GHz, dB below the dry-case maximum (relative)", fontsize=8)
    fig.suptitle(title, fontsize=10)
    fig.savefig(out, dpi=170, bbox_inches="tight"); plt.close(fig); print("wrote", out)


os.makedirs(config.PLOTS, exist_ok=True)
sub = "Outlines: orange foil patch, red antenna plate, green dashed FR4, brown ground, black housing, dark blue button frame"
figure(["dry"], os.path.join(config.PLOTS, "near_field_dry.png"), "Near field, dry gap, recommended design.  " + sub)
figure(["dry", "wet"], os.path.join(config.PLOTS, "near_field_dry_vs_wet.png"), "Near field: dry gap (top) and 0.5 mm water film (bottom), same scale.  " + sub)
print("ref |E| (dry 99.9th percentile):", ref, "  S21 dry/wet:", data["dry"][3], data["wet"][3])
