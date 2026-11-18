"""Schematic (not to scale): conventional half-wave patch vs the quarter-wave shorted patch used here, and the built layout."""
import os, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fig, axs = plt.subplots(2, 2, figsize=(13, 8.6))
GND, FR4, PAT = "#8c510a", "#74c476", "#ff7f00"

def side(ax, L, shorted, title, note):
    ax.set_xlim(-6, 40); ax.set_ylim(-9, 14); ax.axis("off"); ax.set_title(title, fontsize=11, weight="bold")
    ax.add_patch(Rectangle((-4, -1.2), L + 8, 1.2, fc=GND, ec="k")); ax.text(L + 4.4, -0.6, "ground\n(copper)", fontsize=8, va="center")
    ax.add_patch(Rectangle((-4, 0), L + 8, 2.2, fc=FR4, ec="k", alpha=0.8)); ax.text(L + 4.4, 1.1, "FR4", fontsize=8, va="center")
    ax.add_patch(Rectangle((0, 2.2), L, 0.5, fc=PAT, ec="k")); ax.text(L / 2, 3.6, "patch (foil)", fontsize=8, ha="center", color=PAT)
    if shorted:
        ax.add_patch(Rectangle((-0.5, 0), 0.8, 2.7, fc="k")); ax.text(-0.8, 5.2, "SHORT\n(metal wall)", fontsize=8, ha="center", weight="bold")
        ax.plot([4, 4], [-1.2, 2.5], color="#c00", lw=2); ax.text(4.5, -2.4, "feed", color="#c00", fontsize=8, ha="center")
    else:
        ax.plot([L * 0.3] * 2, [-1.2, 2.5], color="#c00", lw=2); ax.text(L * 0.3, -2.4, "feed", color="#c00", fontsize=8, ha="center")
    # voltage under the patch (cavity mode)
    x = np.linspace(0, L, 100); v = np.cos(np.pi * x / L) if not shorted else np.sin(np.pi * x / (2 * L))
    ax.plot(x, 8 + 3.2 * v, color="#06c", lw=2); ax.plot([0, L], [8, 8], color="#06c", lw=0.6, ls=":")
    ax.text(L / 2, 12.2, "voltage along the patch", color="#06c", fontsize=8, ha="center")
    for xe in ([0, L] if not shorted else [L]):                                   # fringing E field at the open (radiating) edges
        for s in (-1, 1):
            ax.add_patch(FancyArrowPatch((xe + s * 0.3, 2.5), (xe + s * 3.2, 5.0), connectionstyle="arc3,rad=%.1f" % (-0.35 * s), arrowstyle="->", color="#c00", lw=1.1))
    if shorted: ax.text(0, 7.4, "0", color="#06c", fontsize=8, ha="center"); ax.text(L, 11.6, "max", color="#06c", fontsize=8, ha="center")
    else: ax.text(0, 11.6, "+", color="#06c", fontsize=9, ha="center"); ax.text(L, 4.4, "-", color="#06c", fontsize=9, ha="center"); ax.text(L / 2, 7.2, "0 (null)", color="#06c", fontsize=8, ha="center")
    ax.annotate("", xy=(0, -5.5), xytext=(L, -5.5), arrowprops=dict(arrowstyle="<->")); ax.text(L / 2, -7.2, note, ha="center", fontsize=9)

side(axs[0, 0], 28, False, "A. The patch you know: half-wave, open at both edges", "length about a half wavelength in FR4: about 29 mm at 2.44 GHz")
side(axs[0, 1], 14, True, "B. Our patch: quarter-wave, one edge shorted to ground", "length about a quarter wavelength: 13 to 15 mm")
ax = axs[1, 0]; ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.set_title("C. Why the short is allowed", fontsize=11, weight="bold")
for i, t in enumerate(("In A the voltage is zero at the centre of the patch (a null).",
                       "A metal wall placed where the voltage is already zero does",
                       "not disturb the mode: the field on one side stays the same.",
                       "So cut A at the null, short the cut edge to ground, and keep",
                       "one half: B behaves like half of A. Same resonant frequency",
                       "from a patch about half as long.",
                       "",
                       "Here that is what makes it fit: the flat window on the housing",
                       "is about 18 mm wide, and a 29 mm patch would not fit.")):
    ax.text(0.2, 9.3 - i * 0.95, t, fontsize=9.5)
ax = axs[1, 1]; ax.set_xlim(-12, 30); ax.set_ylim(-4, 36); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("D. The board as built, seen from the foil face (to scale, mm)", fontsize=11, weight="bold")
ax.add_patch(Rectangle((0, 0), 21, 26, fc="#e8f5e9", ec="#555", ls="--")); ax.text(10.5, -1.8, "FR4 board 21 x 26 (copper ground on the back)", ha="center", fontsize=8)
ax.add_patch(Rectangle((0, 1), 14, 20, fc="#ffe0b2", ec=PAT, lw=1.6)); ax.text(7.5, 11, "foil patch\n14 x 20", ha="center", fontsize=8.5)
ax.plot([0, 0], [1, 21], color="k", lw=4); ax.text(-1, 11, "short edge =\nboard edge,\nfoil wraps\nover the edge\nto the copper", ha="right", va="center", fontsize=8)
ax.add_patch(Rectangle((2.5, 21), 3, 5, fc=PAT, ec=PAT)); ax.text(7.5, 24, "3 mm feed line\n(4 mm from short)", fontsize=8, color="#c00")
ax.add_patch(Rectangle((2.7, 26), 2.6, 5, fc="#bbb", ec="k")); ax.text(4, 33, "edge-launch SMA\n(centre pin on the line)", ha="center", fontsize=8)
ax.annotate("", xy=(24, 12), xytext=(17, 12), arrowprops=dict(arrowstyle="->")); ax.text(24.5, 12, "toward\nthe lens", fontsize=8, va="center")
ax.text(15, 2, "open edge: the field is strongest here,\nwhere it couples to the camera antenna", fontsize=8, color="#c00")
fig.suptitle("Conventional patch vs the quarter-wave shorted patch used here (schematic; D is to scale)", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.96)); out = os.path.join(ROOT, "docs", "img", "patch_explainer.png"); fig.savefig(out, dpi=170); print("wrote", out)
