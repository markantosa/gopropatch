"""Draw cross-sections of the simulated model straight from build_model's geometry. PNG, 300 dpi, mm."""
import config, build_model, os, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

p = dict(config.NOM, L=13.0, dy=-5.0)
for a in sys.argv[1:]:
    if "=" in a: k, v = a.split("="); p[k] = float(v)
build_model.build(p, os.path.join(config.SOLVER_TMP, "view"))
G = build_model.GEOM; F = config.FIXED
COL = dict(housing="#9ecae1", air_gap_in="#ffffff", cam_shell="#bdbdbd", cam_air="#f7f7f7", internals="#636363", antenna="#d62728",
           cling_film="#ffd92f", fr4="#74c476", foil="#ff7f00", ground="#8c510a", short="#e6550d", water_film="#17becf", port1="#000000", port2="#000000")
LAB = dict(housing="housing (PC)", cam_shell="camera shell", internals="PEC internals", antenna="antenna strip", cling_film="cling film", fr4="FR4",
           foil="foil patch", ground="Cu ground", short="short", water_film="water film", port1="port 1", port2="port 2")

def section(ax, axes, fixed_axis, fixed_val, flip_h=False, title=""):
    """axes=(h,v) indices into xyz; slice at coordinate fixed_axis=fixed_val"""
    h, v = axes; used = set()
    ax.add_patch(Rectangle((-200, -200), 400, 400, color="#dff1f8", zorder=0))
    for name, prio, lo, hi in sorted(G, key=lambda g: g[1]):
        if not (lo[fixed_axis] - 0.25 <= fixed_val <= hi[fixed_axis] + 0.25): continue
        w, ht = hi[h] - lo[h], hi[v] - lo[v]
        if name in ("air_gap_in", "cam_air"): c, z = COL[name], prio
        else: c, z = COL.get(name, "#cccccc"), prio
        if w < 0.2 or ht < 0.2:                       # sheets and ports drawn as bold lines
            ax.plot([lo[h], hi[h]], [lo[v], hi[v]], color=c, lw=2.2 if name != "port1" and name != "port2" else 3, zorder=z + 20)
        else:
            ax.add_patch(Rectangle((lo[h], lo[v]), w, ht, facecolor=c, edgecolor="k", lw=0.3, zorder=z))
        if name in LAB: used.add(name)
    ax.set_aspect("equal"); ax.set_xlim(-40, 20) if not flip_h else None
    ax.set_title(title, fontsize=8)
    return used

fig, axs = plt.subplots(1, 3, figsize=(15, 5.2))
n1 = F["housing_wall"] + p["gap_in"]
vc = F["patch_centre"][1][1] + p["dy"]; uc = F["patch_centre"][1][0] + p["dx"]
u1 = section(axs[0], (0, 2), 1, vc, title="Top-down section through the patch (y = %.0f mm)\nviewed from above; lens at top of page" % vc)
axs[0].set_xlim(-34, 14); axs[0].set_ylim(-42, 8); axs[0].set_xlabel("x (mm), camera right face at 0"); axs[0].set_ylabel("z (mm), lens at 0, rear negative")
XS = -2.5 if p.get("plate") else F["ant_x"]
u2 = section(axs[1], (2, 1), 0, XS, title="Side section through the antenna (x = %.1f mm)\nviewed from the right; lens at left" % F["ant_x"])
axs[1].set_xlim(8, -42); axs[1].set_ylim(-34, 14); axs[1].set_xlabel("z (mm), lens at left"); axs[1].set_ylabel("y (mm), camera top at 0")
u3 = section(axs[2], (2, 1), 0, n1 + p["gap"], title="Foil-patch plane seen from the right side\n(x = %.1f mm); lens at left" % (n1 + p["gap"]))
axs[2].set_xlim(8, -42); axs[2].set_ylim(-34, 14); axs[2].set_xlabel("z (mm), lens at left"); axs[2].set_ylabel("y (mm)")
for a in axs: a.grid(True, lw=0.2)
h = [plt.Rectangle((0, 0), 1, 1, fc=COL[k], ec="k", lw=0.3) for k in LAB]
fig.legend(h, list(LAB.values()), loc="lower center", ncol=7, bbox_to_anchor=(0.5, 0.0), fontsize=8, frameon=False)
fig.suptitle("Simulated model (L = %.0f mm, feed %.0f mm, gap %.1f mm, dy = %.0f mm); background = pool water" % (p["L"], p["feed_x"], p["gap"], p["dy"]), fontsize=10)
fig.tight_layout(rect=(0, 0.1, 1, 0.95)); os.makedirs(config.PLOTS, exist_ok=True)
out = os.path.join(config.PLOTS, "model_sections.png"); fig.savefig(out, dpi=300); print("wrote", out)
