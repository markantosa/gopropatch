"""1:1 printable stencil (A4, print at 100% / actual size) for the foil patch, plus placement and accuracy notes."""
import config, os, csv, textwrap
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle

# ---- design (from the simulation) ----
W, L_SIM, L_CUT, FEED = 20.0, 13.0, 14.0, 4.0     # cut long (14 mm), trim down to the 13 mm target
BOARD = 30.0
SHORT_OFF = 8.5                                     # board edge to short edge, as simulated
rows = {r["case"]: r for r in csv.DictReader(open(config.RESULTS_CSV))}
G4 = "loc1_L13_fx4_g4_gi1_w0p01_dx0_dym5"
gap4 = float(rows[G4]["S21_dB"]) if G4 in rows else None


def page():
    fig = plt.figure(figsize=(8.27, 11.69)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 210); ax.set_ylim(0, 297); ax.axis("off"); return fig, ax


def line(ax, x0, y0, x1, y1, **k): ax.plot([x0, x1], [y0, y1], **k)
def text(ax, x, y, s, **k): ax.text(x, y, s, **k)


def para(ax, x, y, s, width=120, size=7.6, gap=1.6, step=4.5):
    """wrapped paragraph; returns the next free y"""
    for ln in textwrap.wrap(s, width): text(ax, x, y, ln, fontsize=size, va="top"); y -= step
    return y - gap


os.makedirs(config.REPORT, exist_ok=True)
pdf = PdfPages(os.path.join(config.REPORT, "patch_stencil.pdf"))


# ================= PAGE 1: 1:1 stencil + enlarged detail =================
def draw(ax, bx, by, s, detail):
    """board lower-left at (bx, by) in page mm; s = scale (1 = true size); detail adds labels"""
    ax.add_patch(Rectangle((bx, by), BOARD * s, BOARD * s, fill=False, ls="--", lw=0.8, ec="#555"))
    px = bx + SHORT_OFF * s; py = by + (BOARD - W) / 2 * s
    ax.add_patch(Rectangle((px, py), L_CUT * s, W * s, fill=False, lw=1.5, ec="k"))
    for L in (13.5, 13.0, 12.5):
        t = L == 13.0
        line(ax, px + L * s, py, px + L * s, py + W * s, color="#c00" if t else "#777", lw=1.0 if t else 0.7, ls="-" if t else ":")
    line(ax, px, py, px, py + W * s, color="k", lw=3)
    for i in range(-3, 4):
        ax.add_patch(Circle((px + 0.8 * s, py + W * s / 2 + 3 * i * s), 0.5 * s, fill=False, lw=0.6, ec="#06c"))
    fx, fy = px + FEED * s, py + W * s / 2
    ax.add_patch(Circle((fx, fy), 0.65 * s, fill=False, lw=0.9, ec="#c00"))
    line(ax, fx - 2.5 * s, fy, fx + 2.5 * s, fy, color="#c00", lw=0.6)
    line(ax, fx, fy - 2.5 * s, fx, fy + 2.5 * s, color="#c00", lw=0.6)
    if not detail: return
    for L, lab, dy in ((13.5, "13.5", 9), (13.0, "13.0 TARGET", 4.5), (12.5, "12.5 stop", 0)):
        line(ax, px + L * s, py + W * s, px + L * s, py + W * s + 1.5 + dy, color="#c00" if L == 13.0 else "#999", lw=0.5, ls=":")
        text(ax, px + L * s, py + W * s + 2 + dy, lab, fontsize=7, ha="center", color="#c00" if L == 13.0 else "#555")
    text(ax, px - 3, py + W * s / 2, "SHORT edge (heavy line)\nbridge to copper ground", ha="right", va="center", fontsize=8)
    text(ax, px, py - 3, "blue circles: 7 x drill 1 mm, 3 mm pitch,\n0.8 mm in from the short edge", fontsize=7, color="#06c", ha="left", va="top")
    text(ax, px, py - 13, "red cross: FEED hole, drill 1.3 mm (coax pin),\n4 mm from the short edge, centred across the 20 mm", fontsize=7, color="#c00", ha="left", va="top")
    text(ax, px + L_CUT * s / 2, py + W * s / 2 + 16, "CUT OUTLINE\n14 x 20 mm", ha="center", fontsize=8)
    ax.annotate("", xy=(bx + BOARD * s + 25, by + BOARD * s / 2), xytext=(bx + BOARD * s + 8, by + BOARD * s / 2), arrowprops=dict(arrowstyle="->", lw=1.2))
    text(ax, bx + BOARD * s + 26, by + BOARD * s / 2, "LENS end", va="center", fontsize=8, weight="bold")
    ax.annotate("", xy=(bx + BOARD * s + 16, by + BOARD * s - 12), xytext=(bx + BOARD * s + 16, by + BOARD * s - 36), arrowprops=dict(arrowstyle="->", lw=1.2))
    text(ax, bx + BOARD * s + 16, by + BOARD * s - 10, "CAMERA TOP", ha="center", fontsize=8, weight="bold")


fig, ax = page()
text(ax, 105, 288, "GoPro coupler: aluminium-foil patch stencil", ha="center", fontsize=14, weight="bold")
text(ax, 105, 281, "PRINT AT 100% (ACTUAL SIZE), NOT 'FIT TO PAGE'. Check that the bar measures exactly 50.0 mm.", ha="center", fontsize=8.5, color="#b00")
line(ax, 20, 270, 70, 270, color="k", lw=1.2)
for x in range(20, 71, 10):
    e = x in (20, 70); line(ax, x, 268.5 if e else 269.2, x, 271.5 if e else 270.8, color="k", lw=1.0 if e else 0.6)
text(ax, 45, 272.5, "50 mm", ha="center", fontsize=8)
text(ax, 105, 262, "ACTUAL SIZE STENCIL", ha="center", fontsize=8, weight="bold")
draw(ax, 90, 222, 1.0, False)
text(ax, 128, 237, "View: the foil face (the face that\ntouches the housing), camera right side.\nShort edge on the LEFT, lens end to the\nRIGHT, camera top UP.", fontsize=7, va="center")
text(ax, 105, 211, "ENLARGED 4x DETAIL (not to scale: for reading the marks only)", ha="center", fontsize=8, weight="bold")
draw(ax, 38, 70, 4.0, True)
notes = [
    "LAYERS (outside in): housing -> spacer / cling film -> ALUMINIUM FOIL patch (this stencil) -> FR4 -> COPPER ground facing the water.",
    "1. Cut the foil to the 14 x 20 mm outline and stick it on the FR4 with thin tape or adhesive.",
    "2. Short: join the foil to the copper ground along the whole 20 mm short edge: 1 mm holes at the blue marks, tinned wire or rivets soldered to the copper, "
    "then conductive tape from the wire ends over the foil edge. (The simulation has a continuous short, with 8.5 mm of board beyond it.)",
    "3. Feed: coax centre pin through the red hole to the foil (conductive tape or conductive epoxy; solder will not stick to aluminium); shield soldered to the copper.",
    "4. Trim the front (lens side) edge in 0.25-0.5 mm steps from 14.0 mm toward the red 13.0 line, checking after each cut. Never trim the short edge.",
    "5. Keep water out of the gap: a 0.5 mm water film costs 7 dB and 2 mm costs 17.5 dB in the simulation. Page 2: position and the side button.",
]
y = 62
for n in notes: y = para(ax, 15, y, n, width=135, size=7.0, gap=1.2, step=4.0)
pdf.savefig(fig); plt.close(fig)

# ================= PAGE 2: placement on the housing + button =================
fig, ax = page()
text(ax, 105, 285, "Where the board goes on the housing (right side)", ha="center", fontsize=14, weight="bold")
text(ax, 105, 278, "Drawn 1:1. View: camera right side, lens end at the LEFT, top of the camera UP. Distances from the housing's outer edges.", ha="center", fontsize=7.5)
ox = 25
px_ = lambda d_rear: ox + d_rear                    # page x for a distance behind the housing front edge
py_ = lambda d_down: 265 - d_down                   # page y for a distance below the housing top edge
ax.add_patch(Rectangle((ox, 265 - 70), 90, 70, fill=False, lw=1.0, ec="#369"))
text(ax, ox + 1, 267, "housing side face (top edge above, lens end at left; only part shown)", fontsize=6.5, color="#369")
b0, b1 = 5.5, 35.5                                  # board edges from the housing front / top
ax.add_patch(Rectangle((px_(b0), py_(b1)), 30, 30, fill=False, ls="--", lw=0.9, ec="#555"))
ps = b0 + 30 - SHORT_OFF                            # short edge (toward the rear when seen from outside)
ax.add_patch(Rectangle((px_(ps - L_SIM), py_(b1 - 5)), L_SIM, W, fill=False, lw=1.4, ec="#c60"))
line(ax, px_(ps), py_(b1 - 5), px_(ps), py_(b1 - 5 - W), color="k", lw=3)
bcx, bcy = 18.0, 27.5                               # button centre: behind the housing front, below the housing top (photo estimate +-3 mm)
ax.add_patch(Rectangle((px_(bcx - 8), py_(bcy + 7)), 16, 14, fill=False, lw=1.0, ec="#080"))
ax.add_patch(Rectangle((px_(bcx - 5.75), py_(bcy + 4.75)), 11.5, 9.5, fc="#222", ec="#222", alpha=0.7))
lx = px_(b0 + 30) + 22
text(ax, lx, py_(b0 + 2), "FR4 board 30 x 30 mm (dashed)", fontsize=7, color="#555")
text(ax, lx, py_(b0 + 8), "foil patch 13 x 20 mm (orange)", fontsize=7, color="#c60")
text(ax, lx, py_(b0 + 14), "short = heavy black line, rear side", fontsize=7)
text(ax, lx, py_(b0 + 20), "side button (green), photo estimate +-3 mm:\nshell ~16 x 14 mm, protrudes 3-4 mm", fontsize=7, color="#080", va="top")
ax.annotate("", xy=(ox, py_(0) - 6), xytext=(ox + 10, py_(0) - 6), arrowprops=dict(arrowstyle="->", lw=1))
text(ax, ox - 1, py_(0) - 6, "LENS", ha="right", va="center", fontsize=8, weight="bold")
y = 175
for s_ in ("Board edges: 5.5 mm and 35.5 mm behind the housing front edge, and 5.5 mm and 35.5 mm below the housing top edge (patch centre 20.5 / 20.5 mm).",
           "The latch block on the top rear is flush with this side, so the board may overlap its lower edge slightly."):
    y = para(ax, 15, y, s_, width=120, size=7.6)

g4 = ("  Extra check at 4 mm gap: %.1f dB." % gap4) if gap4 is not None else "  (The 4 mm check was not available when this was printed.)"
text(ax, 15, 145, "THE BUTTON PROBLEM", fontsize=9, weight="bold", va="top"); y = 138
for s_ in ("The button sits under the lower half of the patch. Moving the patch clear costs about 3 dB, and a hole in the board would cut into the patch.",
            "Recommended: do not avoid it. Lift the whole board on a firm 3.5-4 mm spacer (closed-cell foam or silicone pad, not cling film alone) so it clears the button "
            "and sits flat. In the simulation the gap costs about 0.6 dB per mm (0.5 mm: -16.4 dB, 1.5 mm: -17.1, 3 mm: -18.4)." + g4,
            "Seal the whole perimeter of the spacer against the housing: with a thick gap, water ingress is the main risk (7 dB at 0.5 mm of water).",
            "The housing side also has ribs and a raised frame, so the real gap will vary between about 1 and 4 mm. Press the board down evenly with the straps."):
    y = para(ax, 15, y, s_, width=120, size=7.6)
pdf.savefig(fig); plt.close(fig)

# ================= PAGE 3: accuracy =================
fig, ax = page()
text(ax, 105, 285, "How far to trust the simulation", ha="center", fontsize=14, weight="bold")
sec = [
    ("Trust the ranking, not the dB value.",
     "The absolute S21 (about -16 dB at best) is not a prediction. The camera is a simplified model: a PEC block for the electronics, an ASSUMED 22 mm monopole antenna in the top-right "
     "corner (the FCC internal photos could not be opened, so type and position are unconfirmed), constant-permittivity water, and PEC for the foil and copper. Use differences between cases only."),
    ("Large effects are robust; small ones are not.",
     "Robust: the side face beats the front face by 12.7 dB; a water film in the gap costs 7 dB at 0.5 mm and 17.5 dB at 2 mm; the length peak is sharp. "
     "Within about 1 dB (treat as noise): feed position 4-6 mm, gap 0.5-1.5 mm, inner air gap 1-2 mm. Of 24 cases, 5 stopped at the 15,000-step cap with 32-38 dB of energy decay "
     "(target 40 dB), so differences under about 1 dB are not reliable."),
    ("Patch length: cut long, trim short.",
     "Simulated S21 vs length: 11 mm -27.7, 12 mm -22.8, 13 mm -16.7, 14 mm -18.5, 15 mm -23.3 dB (best about 13.3 mm by parabola). It falls about 6 dB per mm on the short side but only about 2 dB on the long side. "
     "In the air validation the model patch resonated 4.5% low (2.33 vs 2.44 GHz), and FR4 permittivity varies by several percent, which moves the resonance by a few tenths of a mm of length. "
     "So cut at 14 mm and trim toward 13 mm while watching signal strength; foil cannot be added back."),
    ("Placement tolerance.",
     "Moving 5 mm along the length: 0.5 dB worse toward the lens, 3.8 dB worse toward the rear. 5 mm up: 2.8 dB worse; 5 mm down: 0.6 dB better (flat down to 8-10 mm). Aim within about 2-3 mm. "
     "This depends on the assumed antenna position, so confirm it first."),
    ("Not modelled.",
     "The side button, ribs and raised frame; the spacer; the coax and its connector; foil wrinkles and adhesive; the top face; S22 (the patch input match, only S21 and the camera-port S11 were simulated); "
     "a real pool with moving water and a hand holding the camera. The mesh was checked only for water padding (15 vs 20 mm: 0.03 dB), not for cell size."),
    ("Check it in the pool.",
     "Compare RSSI at the router before and after each trim step, with the board strapped on and the seal done. If the real peak is not near 13-14 mm, the antenna location assumption is the first suspect; "
     "move the patch toward where the signal is strongest. A NanoVNA S11 of the patch on the housing, in water, shows the resonance dip directly."),
]
y = 270
for h, b in sec:
    text(ax, 15, y, h, fontsize=9.5, weight="bold", va="top"); y -= 6
    y = para(ax, 15, y, b, width=120, size=7.8, gap=4.5, step=4.6)
pdf.savefig(fig); plt.close(fig); pdf.close(); print("wrote", os.path.join(config.REPORT, "patch_stencil.pdf"))
