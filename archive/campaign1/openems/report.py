"""Build report/coupler_sim_report.docx from results.csv and plots/. Runs after the sweeps."""
import config, os, json, glob, pandas as pd
from docx import Document
from docx.shared import Inches

df = pd.read_csv(config.RESULTS_CSV)
sm = json.load(open(os.path.join(config.DATA, "sweep_summary.json"))) if os.path.exists(os.path.join(config.DATA, "sweep_summary.json")) else {"best": config.NOM, "skipped": [], "elapsed_min": "n/a"}
best = df.sort_values("S21_dB", ascending=False).iloc[0]
doc = Document(); doc.add_heading("GoPro underwater Wi-Fi patch coupler: simulation report", 0)

doc.add_heading("1. Summary", 1)
doc.add_paragraph("Best case: %s with S21 = %.1f dB at 2.437 GHz (mount location %d, L = %.1f mm, feed_x = %.1f mm). "
                  "Results are relative comparisons from a simplified camera model; absolute S21 will not match the pool." % (best.case, best.S21_dB, best["loc"], best.L, best.feed_x))
t = doc.add_table(rows=1, cols=3); t.style = "Light Grid Accent 1"
for c, h in zip(t.rows[0].cells, ("Sensitivity", "Cases", "S21 range (dB)")): c.text = h
def rng(mask, label):
    s = df[mask]
    if len(s) > 1:
        r = t.add_row().cells; r[0].text = label; r[1].text = str(len(s)); r[2].text = "%.1f to %.1f" % (s.S21_dB.min(), s.S21_dB.max())
import numpy as np
b = sm["best"]; eq = lambda k: np.isclose(df[k].astype(float), float(b[k]))
rng(eq("L") & eq("feed_x") & eq("gap") & eq("gap_in") & eq("dx") & eq("dy") & (df["loc"] == int(b["loc"])), "Water film (t_water)")
rng(eq("L") & eq("feed_x") & eq("t_water") & eq("gap_in") & eq("dx") & eq("dy") & (df["loc"] == int(b["loc"])), "Gap patch to housing")
rng(eq("L") & eq("feed_x") & eq("t_water") & eq("gap") & eq("gap_in") & (df["loc"] == int(b["loc"])) & (df.dx.abs() > 0) | (eq("L") & eq("feed_x") & eq("t_water") & eq("gap") & eq("gap_in") & (df["loc"] == int(b["loc"])) & (df.dy.abs() > 0)), "Placement offset (dx, dy)")

doc.add_heading("2. Setup", 1)
doc.add_paragraph("Solver: openEMS v0.37.0 (FDTD, time domain), Python 3.13. Units mm. Band 2.3-2.6 GHz, result at 2.437 GHz. PML boundaries with pool water as background (15 mm padding plus PML). "
                  "Model cropped to the top-right 30 x 30 mm corner over the full 34 mm camera depth. Housing: polycarbonate, 2.5 mm wall, 1 mm inner air gap, 10 mm latch on top rear. "
                  "Camera shell 2 mm polycarbonate with a PEC internals block; internal antenna is an assumed 22 mm monopole strip with a 50 ohm lumped port. "
                  "Patch stack: cling film, foil patch on 1.6 mm FR4, 30 x 30 mm ground facing water, shorted along one edge; metals modelled as PEC. "
                  "Materials: water er 78 with sigma from tan d 0.13 (constant, not Debye), FR4 4.3/0.02, polycarbonate 2.9/0.01, polyethylene 2.3/0.001.")
if os.path.exists(os.path.join(config.PLOTS, "model_sections.png")): doc.add_picture(os.path.join(config.PLOTS, "model_sections.png"), width=Inches(6.4))
doc.add_paragraph("Mesh cells per run: %d to %d. Total solver time: %s min." % (df.mesh_cells.min(), df.mesh_cells.max(), sm["elapsed_min"]))

doc.add_heading("3. Validation", 1)
doc.add_paragraph("Patch alone in air (L = 15, W = 20): S11 minimum -12.1 dB at 2.328 GHz, about 4.5% below the 2.44 GHz target, so materials and port setup are plausible (L of about 14.3 mm would centre it in air).")
if os.path.exists(os.path.join(config.PLOTS, "validate_patch_air.png")): doc.add_picture(os.path.join(config.PLOTS, "validate_patch_air.png"), width=Inches(4.5))
pad = df[df.case.str.endswith("_pad20")]
if len(pad):
    ref = df[df.case == pad.case.iloc[0].replace("_pad20", "")]
    if len(ref): doc.add_paragraph("Water padding check: 15 mm gives %.1f dB, 20 mm gives %.1f dB (difference %.2f dB; target below 0.5 dB)." % (ref.S21_dB.iloc[0], pad.S21_dB.iloc[0], abs(ref.S21_dB.iloc[0] - pad.S21_dB.iloc[0])))

doc.add_heading("4. Results", 1)
for key, title in (("loc", "Mount location"), ("L", "Patch length"), ("feed_x", "Feed position"), ("t_water", "Water film"), ("gap", "Gap"), ("dx", "Position offset dx"), ("dy", "Position offset dy"), ("gap_in", "Inner air gap")):
    fn = os.path.join(config.PLOTS, "S21_vs_%s.png" % key)
    doc.add_heading(title, 2)
    if os.path.exists(fn): doc.add_picture(fn, width=Inches(4.2))
    doc.add_paragraph("Finding: (fill in from the plot: see appendix table.)")
fn = os.path.join(config.PLOTS, "S21_vs_frequency_best.png")
if os.path.exists(fn): doc.add_heading("S21 vs frequency, best cases", 2); doc.add_picture(fn, width=Inches(5))

doc.add_heading("5. Limitations", 1)
for s in ("Camera is simplified: the internal antenna position and type are assumed (confirm from FCC ID photos).",
          "Water is modelled with constant permittivity and conductivity, not a Debye model.",
          "Metals are PEC; S22 not simulated (only port 1 excited).",
          "Model cropped to the top-right corner; housing side/front wall thickness and inner air gap are assumptions.",
          "Cases skipped for time: %s." % (", ".join(sm["skipped"]) or "none")): doc.add_paragraph(s, style="List Bullet")

doc.add_heading("6. Appendix", 1)
cols = ["case", "S21_dB", "S11_dB", "mesh_cells", "runtime_s"]
t = doc.add_table(rows=1, cols=len(cols)); t.style = "Light Grid Accent 1"
for c, h in zip(t.rows[0].cells, cols): c.text = h
for _, r in df.iterrows():
    cells = t.add_row().cells
    for c, k in zip(cells, cols): c.text = str(r[k])
doc.add_paragraph("Touchstone files: " + ", ".join(os.path.basename(f) for f in sorted(glob.glob(os.path.join(config.TOUCH, "*.s2p")))))
os.makedirs(config.REPORT, exist_ok=True)
out = os.path.join(config.REPORT, "coupler_sim_report.docx"); doc.save(out); print("wrote", out)
