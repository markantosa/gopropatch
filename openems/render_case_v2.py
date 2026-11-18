"""Pictures of the measured-case model (case v2): cross-sections, the antenna space and patch window, and an overlay on the user's side photo.
Outputs (plots/): case_v2_views.png, case_v2_photo_overlay.png.  Usage: python render_case_v2.py [k=v ...]"""
import config, build_case_v2 as bc, os, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw

p = dict(bc.DEFAULTS)
for a in sys.argv[1:]:
    if "=" in a: k, v = a.split("="); p[k] = float(v)
bc.build(p, os.path.join(config.SOLVER_TMP, "view_c2")); G = bc.GEOM; K = config.CASE2
A = K["plate"]; zc = p["plate_zc"]; sm = K["side_margin"]; Bu = K["button"]
COL = dict(housing="#9ecae1", latch="#4a4a4a", bezel="#2b2b2b", button_frame="#6baed6", air_gap_in="#ffffff", cam_shell="#bdbdbd", cam_air="#f7f7f7",
           internals="#636363", antenna="#d62728", cling_film="#ffd92f", fr4="#74c476", foil="#ff7f00", ground="#8c510a", short="#e6550d", water_film="#17becf", port1="#000", port2="#000")
LAB = dict(housing="housing (clear PC)", latch="latch (black)", bezel="lens bezel", button_frame="button frame", cam_shell="camera shell", internals="PEC internals",
           antenna="antenna plate", cling_film="cling film", fr4="FR4", foil="foil patch / feed line", ground="Cu ground", short="short", port1="port 1 (camera antenna)", port2="port 2 (SMA end)")


def section(ax, h, v, fixed_axis, val, title, xlim, ylim, flip=False):
    ax.add_patch(Rectangle((-200, -200), 400, 400, color="#dff1f8", zorder=0))
    for name, prio, lo, hi in sorted(G, key=lambda g: g[1]):
        if not (lo[fixed_axis] - 0.25 <= val <= hi[fixed_axis] + 0.25): continue
        w, ht = hi[h] - lo[h], hi[v] - lo[v]; c = COL.get(name, "#ccc")
        if w < 0.2 or ht < 0.2: ax.plot([lo[h], hi[h]], [lo[v], hi[v]], color=c, lw=2.4 if not name.startswith("port") else 3.2, zorder=prio + 20)
        else: ax.add_patch(Rectangle((lo[h], lo[v]), w, ht, fc=c, ec="k", lw=0.3, zorder=prio))
    ax.set_aspect("equal"); ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_title(title, fontsize=8); ax.grid(True, lw=0.2)


# ---- patch geometry helpers (same as the builder) ----
u0 = zc + p["dx"]; v0 = K["patch_v0"] + p["dy"]; us = u0 - p["L"] / 2
ub0, ub1 = us, us + K["board_u"]; vb0 = v0 - p["W"] / 2 - K["board_bot_margin"]; vb1 = v0 + p["W"] / 2 + K["board_top_margin"]
zlo, zhi = -23.5 - 6, -10.5 + 6                                  # possible plate z range (PEC block limits the plate centre to -23.5 .. -10.5)

fig, axs = plt.subplots(1, 3, figsize=(16, 6.2))
# A: the +x face seen from outside (lens at left, camera top up)
ax = axs[0]; ax.add_patch(Rectangle((-200, -200), 400, 400, color="#dff1f8", zorder=0))
ax.add_patch(Rectangle((K["hz_rear"], -K["crop_y"] - K["housing_wall"]), K["hz_front"] - K["hz_rear"], sm + K["crop_y"] + K["housing_wall"], fc=COL["housing"], ec="k", lw=0.6, label="housing face"))
L_ = K["latch"]; ax.add_patch(Rectangle((L_["z0"], sm), L_["z1"] - L_["z0"], L_["y1"] - sm, fc=COL["latch"], ec="k", lw=0.5))
B = K["bezel"]; ax.add_patch(Rectangle((B["z0"], B["y0"]), B["z1"] - B["z0"], B["y1"] - B["y0"], fc=COL["bezel"], ec="k", lw=0.5))
ax.add_patch(Rectangle((Bu["zc"] - Bu["w"] / 2, Bu["yc"] - Bu["h"] / 2), Bu["w"], Bu["h"], fc="#6baed6", ec="#08306b", lw=1.0)); ax.add_patch(Rectangle((Bu["zc"] - Bu["cap_w"] / 2, Bu["yc"] - Bu["cap_h"] / 2), Bu["cap_w"], Bu["cap_h"], fc="#222", ec="k"))
ax.add_patch(Rectangle((zlo, A["y0"]), zhi - zlo, A["y1"] - A["y0"], fc="#d62728", alpha=0.15, ec="none", label="possible plate band (depth unknown)"))
ax.add_patch(Rectangle((zc - A["dz"] / 2, A["y0"]), A["dz"], A["y1"] - A["y0"], fill=False, ec="#d62728", lw=1.6, ls="--", label="antenna plate (zc=%.0f, behind the wall)" % zc))
ax.add_patch(Rectangle((-26, -23.2), 18, 5.15 + 23.2, fill=False, ec="#2ca02c", lw=1.4, ls=":", label="free flat window for the board"))
ax.add_patch(Rectangle((ub0, vb0), ub1 - ub0, vb1 - vb0, fill=False, ec="#555", lw=1.0, ls="-.", label="FR4 board"))
ax.add_patch(Rectangle((us, v0 - p["W"] / 2), p["L"], p["W"], fill=False, ec="#ff7f00", lw=1.6, label="foil patch"))
ax.set_xlim(8, -44); ax.set_ylim(-45, 12); ax.set_aspect("equal"); ax.grid(True, lw=0.2)
ax.set_title("A. The +x face seen from outside\n(lens at left, camera top up; y = 0 is the camera top, z = 0 the camera front)", fontsize=8)
ax.set_xlabel("z (mm)"); ax.set_ylabel("y (mm)"); ax.legend(fontsize=6, loc="lower left", framealpha=0.9)
section(axs[1], 0, 2, 1, (A["y0"] + A["y1"]) / 2, "B. Top-down section through the antenna plate (y = %.1f mm)\nlens at the top of the page" % ((A["y0"] + A["y1"]) / 2), (-12, 14), (-42, 8))
axs[1].set_xlabel("x (mm), camera right wall at 0"); axs[1].set_ylabel("z (mm)")
section(axs[2], 0, 1, 2, zc, "C. Front section through the plate depth (z = %.0f mm)\nviewed from the lens end" % zc, (-12, 14), (-45, 12)); axs[2].set_xlabel("x (mm)"); axs[2].set_ylabel("y (mm)")
hnd = [plt.Rectangle((0, 0), 1, 1, fc=COL[k], ec="k", lw=0.3) for k in LAB]
fig.legend(hnd, list(LAB.values()), loc="lower center", ncol=7, fontsize=7, frameon=False)
fig.suptitle("Case v2 model (measured housing): L = %.1f mm, feed %.1f mm, cling film %.1f mm; plate depth zc = %.0f mm (unknown, scan it); water outside" % (p["L"], p["feed_x"], p["gap"], zc), fontsize=9)
fig.tight_layout(rect=(0, 0.07, 1, 0.94)); os.makedirs(config.PLOTS, exist_ok=True)
out1 = os.path.join(config.PLOTS, "case_v2_views.png"); fig.savefig(out1, dpi=220); plt.close(fig); print("wrote", out1)

# ---- overlay on the user's side photo (photo 3, camera upside down; rotate 180 so the camera top is up and the lens is at the left) ----
photo = os.path.join(config.ROOT, "gopro case measurements", "6314385898845443056.jpg")
if os.path.exists(photo):
    im = Image.open(photo).convert("RGB").rotate(180); d = ImageDraw.Draw(im, "RGBA"); S = 9.1
    X = lambda z: 960 - (740 + (z - 5.9) * S)        # un-rotated: x_px = 740 + (z - 5.9) S ; then rotate 180
    Y = lambda y: 1280 - (935 + y * S)
    def rect(z0, y0, z1, y1, col, w=2, fill=None):
        d.rectangle([min(X(z0), X(z1)), min(Y(y0), Y(y1)), max(X(z0), X(z1)), max(Y(y0), Y(y1))], outline=col, width=w, fill=fill)
    rect(K["hz_rear"], -56.3, K["hz_front"], 7.2, (255, 255, 0, 255), 2)                                   # housing outline (63.5 mm tall)
    rect(-33.6, -50.8, 0, 0, (0, 255, 255, 255), 2)                                                         # camera body
    rect(Bu["zc"] - Bu["w"] / 2, Bu["yc"] - Bu["h"] / 2, Bu["zc"] + Bu["w"] / 2, Bu["yc"] + Bu["h"] / 2, (0, 255, 0, 255), 2)   # button frame
    rect(zlo, A["y0"], zhi, A["y1"], (255, 0, 0, 255), 1, (255, 0, 0, 50))                                  # possible plate band
    rect(zc - A["dz"] / 2, A["y0"], zc + A["dz"] / 2, A["y1"], (255, 0, 0, 255), 3)                         # plate at zc
    rect(-26, -23.2, -8, 5.15, (80, 255, 80, 255), 2)                                                       # free window
    rect(ub0, vb0, ub1, vb1, (255, 255, 255, 255), 2)                                                      # board
    rect(us, v0 - p["W"] / 2, us + p["L"], v0 + p["W"] / 2, (255, 128, 0, 255), 3)                         # patch
    d.text((10, 10), "Yellow: housing 63.5 x 45.3 mm (caliper + ruler)   Cyan: camera 50.8 x 33.6   Green: button frame   Light green: free window", fill=(0, 0, 0, 255))
    d.text((10, 26), "Red: antenna plate (SAR height; depth band shaded)   White: FR4 board   Orange: foil patch   Lens at left, camera top up", fill=(0, 0, 0, 255))
    out2 = os.path.join(config.PLOTS, "case_v2_photo_overlay.png"); im.save(out2); print("wrote", out2)
