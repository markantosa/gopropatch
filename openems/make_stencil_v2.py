"""Stencil v2: buildable design (edge-launch SMA, no drilling, wrap-around short, short edge flush with the board edge).
Reads the best case from results_plate.csv (run refine2.py first); without it, prints PRELIMINARY default values."""
import os, csv, textwrap
os.environ.setdefault("RESULTS_CSV", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "results_case2.csv"))
import config
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

# ---- design values ----
W, FEED, BOARD_U, T = 20.0, 4.0, 21.0, 1.6
BOT, TOP = 1.0, 5.0                                   # board margin below / above the patch (as simulated)
BOARD_V = W + BOT + TOP                               # 26 mm
L, DX, DY, prelim, best_s21, src = 13.0, 0.0, -2.0, True, None, "defaults (not simulated yet)"
if os.path.exists(config.RESULTS_CSV):
    rows = [r for r in csv.DictReader(open(config.RESULTS_CSV)) if r["case"].startswith("c2_") and r["case"].endswith("_zm17") and float(r["gap"]) == 1.0 and float(r["t_water"]) < 0.1]
    if rows:
        b = max(rows, key=lambda r: float(r["S21_dB"]))
        L, DX, DY, FEED = float(b["L"]), float(b["dx"]), float(b["dy"]), float(b["feed_x"])
        best_s21, prelim, src = float(b["S21_dB"]), False, b["case"]
L_CUT = L + 1.0                                     # cut 1 mm long, trim down to L
TAB = T + 5.0                                       # foil tab that wraps the board edge onto the copper underside


def page():
    fig = plt.figure(figsize=(8.27, 11.69)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 210); ax.set_ylim(0, 297); ax.axis("off"); return fig, ax
def line(ax, x0, y0, x1, y1, **k): ax.plot([x0, x1], [y0, y1], **k)
def text(ax, x, y, s, **k): ax.text(x, y, s, **k)
def para(ax, x, y, s, width=120, size=7.4, gap=1.4, step=4.3):
    for ln in textwrap.wrap(s, width): text(ax, x, y, ln, fontsize=size, va="top"); y -= step
    return y - gap


def draw(ax, bx, by, s, detail):
    """board lower-left at (bx,by); u runs right (rear -> lens), v runs up (camera top). Short edge = board left edge."""
    ax.add_patch(Rectangle((bx, by), BOARD_U * s, BOARD_V * s, fill=False, ls="--", lw=0.8, ec="#555"))
    py = by + BOT * s
    ax.add_patch(Rectangle((bx - TAB * s, py), TAB * s, W * s, fill=False, ls=":", lw=0.8, ec="#06c"))       # wrap-around tab
    ax.add_patch(Rectangle((bx, py), L_CUT * s, W * s, fill=False, lw=1.5, ec="k"))                          # cut outline
    for Lm, t in ((L + 0.5, False), (L, True), (L - 0.5, False)):
        line(ax, bx + Lm * s, py, bx + Lm * s, py + W * s, color="#c00" if t else "#777", lw=1.0 if t else 0.7, ls="-" if t else ":")
    line(ax, bx, py, bx, py + W * s, color="k", lw=3)                                                          # short edge = board edge
    lx = bx + FEED * s                                                                                         # feed line (3 mm wide) to the board top edge
    ax.add_patch(Rectangle((lx - 1.5 * s, py + W * s), 3 * s, TOP * s, fill=False, lw=1.3, ec="#c00"))
    if not detail: return
    for Lm, lab, dy in ((L + 0.5, "%.1f" % (L + 0.5), 9), (L, "%.1f TARGET" % L, 4.5), (L - 0.5, "%.1f stop" % (L - 0.5), 0)):
        line(ax, bx + Lm * s, py + W * s, bx + Lm * s, py + W * s + 1.5 + dy, color="#999", lw=0.5, ls=":")
        text(ax, bx + Lm * s, py + W * s + 2 + dy, lab, fontsize=7, ha="center", color="#c00" if Lm == L else "#555")
    text(ax, bx - TAB * s / 2, py + W * s / 2, "WRAP-AROUND TAB\n(fold over the board edge\nonto the copper underside)", ha="center", va="center", fontsize=6.8, color="#06c")
    text(ax, bx + 2, py + W * s / 2, "SHORT edge = board edge\n(heavy line)", ha="left", va="center", fontsize=7.5)
    text(ax, lx - 2 * s, by + BOARD_V * s + 3, "FEED LINE 3 mm wide, from the board's top edge to the patch\n(edge-launch SMA centre pin sits on its end)", fontsize=7, color="#c00", va="bottom")
    text(ax, bx + L_CUT * s / 2, py + W * s / 2 - 14, "CUT OUTLINE %.1f x 20 mm\n(cut long, trim to red line)" % L_CUT, ha="center", fontsize=8)
    ax.annotate("", xy=(bx + BOARD_U * s + 25, by + BOARD_V * s / 2), xytext=(bx + BOARD_U * s + 8, by + BOARD_V * s / 2), arrowprops=dict(arrowstyle="->", lw=1.2))
    text(ax, bx + BOARD_U * s + 26, by + BOARD_V * s / 2, "LENS end", va="center", fontsize=8, weight="bold")
    ax.annotate("", xy=(bx + BOARD_U * s + 16, by + BOARD_V * s - 12), xytext=(bx + BOARD_U * s + 16, by + BOARD_V * s - 36), arrowprops=dict(arrowstyle="->", lw=1.2))
    text(ax, bx + BOARD_U * s + 16, by + BOARD_V * s - 10, "CAMERA TOP", ha="center", fontsize=8, weight="bold")


os.makedirs(config.STENCIL, exist_ok=True)
out = os.path.join(config.STENCIL, "patch_stencil_v2.pdf"); pdf = PdfPages(out)

# ================= PAGE 1 =================
fig, ax = page()
text(ax, 105, 288, "GoPro coupler stencil v2: edge-SMA, no drilling", ha="center", fontsize=14, weight="bold")
if prelim: text(ax, 105, 283, "PRELIMINARY: dimensions are defaults, not yet from the new simulation campaign", ha="center", fontsize=8.5, color="#b00", weight="bold")
text(ax, 105, 278, "PRINT AT 100% (ACTUAL SIZE), NOT 'FIT TO PAGE'. Check that the bar measures exactly 50.0 mm.", ha="center", fontsize=8.5, color="#b00")
line(ax, 20, 270, 70, 270, color="k", lw=1.2)
for x in range(20, 71, 10):
    e = x in (20, 70); line(ax, x, 268.5 if e else 269.2, x, 271.5 if e else 270.8, color="k", lw=1.0 if e else 0.6)
text(ax, 45, 272.5, "50 mm", ha="center", fontsize=8)
text(ax, 105, 262, "ACTUAL SIZE STENCIL", ha="center", fontsize=8, weight="bold")
draw(ax, 95, 224, 1.0, False)
text(ax, 128, 238, "View: the foil face (the face that touches\nthe housing), camera right side. Short edge on\nthe LEFT, lens end to the RIGHT, camera top UP.", fontsize=7, va="center")
text(ax, 105, 213, "ENLARGED 4x DETAIL (not to scale: for reading the marks only)", ha="center", fontsize=8, weight="bold")
draw(ax, 48, 78, 4.0, True)
notes = [
    "LAYERS (outside in): housing -> spacer -> FOIL / COPPER-TAPE patch (this stencil) -> FR4 -> COPPER ground facing the water. Board: %.0f x %.0f mm, no holes." % (BOARD_U, BOARD_V),
    "0. Choose the board outline on an area of the FR4 sheet with NO holes and NO milled channels, and check with a multimeter that the copper there is one connected piece (bare holes let water into the gap; solder only seals holes that have copper around them).",
    "1. Put the board's short edge on a clean straight edge. If you cannot cut the FR4, use any board and put the short edge exactly on one of its edges.",
    "2. Short: lay the foil with its tab hanging past that edge, fold it over the 1.6 mm edge and press it onto the copper underside with conductive tape (full 20 mm width).",
    "3. Feed: foil / copper-tape line 3 mm wide from the patch to the board's top edge. Clamp the edge-launch SMA on the top edge, centre pin on the line end; solder the bottom ground legs to the copper.",
    "4. Trim the front (lens side) edge in 0.25-0.5 mm steps from %.1f mm toward the red %.1f mm line, checking after each cut. Never trim the short edge." % (L_CUT, L),
    "5. Prefer copper tape with conductive adhesive over aluminium foil: solder sticks to it and it avoids aluminium-copper corrosion in pool water.",
]
y = 70
for n in notes: y = para(ax, 15, y, n, width=135, size=7.0, gap=1.2, step=4.0)
pdf.savefig(fig); plt.close(fig)

# ================= PAGE 2: placement =================
fig, ax = page()
text(ax, 105, 285, "Where the board goes on the housing (right side)", ha="center", fontsize=14, weight="bold")
text(ax, 105, 278, "Drawn 1:1. Camera right side, lens end at the LEFT, camera top UP. Distances from the housing's front and top edges.", ha="center", fontsize=7)
ox = 25
px_ = lambda d: ox + d                              # distance behind the housing front edge
py_ = lambda d: 265 - d                             # distance below the housing top edge
ax.add_patch(Rectangle((ox, 265 - 70), 90, 70, fill=False, lw=1.0, ec="#369"))
u0, v0 = -17.0 + DX, -12.0 + DY                     # patch centre in camera coordinates (z behind lens end is negative)
us = u0 - L / 2
bf = lambda z: 2.5 - z                              # z (camera coords) -> distance behind housing front
bt = lambda y: 5.15 - y                              # y (camera coords) -> distance below housing top
ax.add_patch(Rectangle((px_(bf(us + BOARD_U)), py_(bt(v0 - W / 2 - BOT))), BOARD_U, BOARD_V, fill=False, ls="--", lw=0.9, ec="#555"))
ax.add_patch(Rectangle((px_(bf(us + L)), py_(bt(v0 - W / 2))), L, W, fill=False, lw=1.4, ec="#c60"))
line(ax, px_(bf(us)), py_(bt(v0 + W / 2)), px_(bf(us)), py_(bt(v0 - W / 2)), color="k", lw=3)
ax.add_patch(Rectangle((px_(bf(-17 + 6)), py_(bt(-20.0))), 12, 12.7, fill=False, ls=":", lw=1.0, ec="#c00"))      # antenna plate, depth position ASSUMED
ax.add_patch(Rectangle((px_(20.9 - 7.5), py_(35.35 + 7)), 15, 14, fill=False, lw=1.0, ec="#080"))                  # button (photo estimate)
lx = px_(bf(us + BOARD_U)) + 38
for i, (t, c) in enumerate((("FR4 board %.0f x %.0f mm (dashed)" % (BOARD_U, BOARD_V), "#555"), ("foil patch %.1f x 20 mm (orange)" % L, "#c60"),
                            ("short edge = heavy black line (rear side)", "k"), ("antenna plate 12 x 12.7 mm (red dotted):\nheight from the SAR report, DEPTH POSITION ASSUMED", "#c00"),
                            ("side button (green), photo estimate +-3 mm,\nprotrudes 3-4 mm", "#080"))):
    text(ax, lx, py_(2 + 8 * i), t, fontsize=6.8, color=c, va="top")
ax.annotate("", xy=(ox, 265 - 76), xytext=(ox + 10, 265 - 76), arrowprops=dict(arrowstyle="->", lw=1)); text(ax, ox - 1, 265 - 76, "LENS", ha="right", va="center", fontsize=8, weight="bold")
y = 172
for s_ in ("Board edges: %.1f to %.1f mm behind the housing front edge, and %.1f to %.1f mm below the housing top edge. Short edge at %.1f mm behind the front edge; patch centre %.1f mm behind the front and %.1f mm below the top." % (
        bf(us + BOARD_U), bf(us), bt(v0 + W / 2 + TOP), bt(v0 - W / 2 - BOT), bf(us), bf(u0), bt(v0)),
        "Feed line and SMA are on the TOP edge of the board, so the coax runs up the housing side toward the surface."):
    y = para(ax, 15, y, s_, width=122, size=7.6)
text(ax, 15, y - 3, "THE BUTTON, THE SEAL AND THE DEPTH POSITION", fontsize=9, weight="bold", va="top"); y -= 11
for s_ in ("The button frame protrudes 3.5 mm and its top edge is 23.2 mm below the camera top. The board's lower edge is 0.2 mm above that edge (patch lower edge 1.2 mm above it), so the board stays clear of the frame. Keep it that way: if the board has to overlap the frame, the gap grows to 3.5-4 mm and costs about 4 dB (simulated: gap 1 mm -13.8 dB, 4 mm -17.7 dB).",
            "Seal the board against the housing with cling wrap and keep the gap dry: a 0.5 mm water film costs 8.8 dB and 2 mm costs 25.7 dB (simulated). The sealing method is still an OPEN question (docs/CONSTRAINTS_AND_CONSIDERATIONS.md).",
            "The antenna plate's depth (front to back) is not known: the SAR drawing is a back view. The simulation says the patch should sit about 4 mm toward the lens from the plate's centre, and the depth tolerance is about 3 mm for 1 to 2 dB; the height is tighter (about 1 to 2 mm). Since the depth is unknown, slide the board a few mm toward the lens or rear and compare signal strength BEFORE trimming the length."):
    y = para(ax, 15, y, s_, width=122, size=7.6)
if best_s21 is not None: y = para(ax, 15, y, "Best simulated case: %s, S21 = %.1f dB (relative value only)." % (src, best_s21), width=122, size=7.6)
pdf.savefig(fig); plt.close(fig); pdf.close(); print("wrote", out, "(PRELIMINARY)" if prelim else "")
