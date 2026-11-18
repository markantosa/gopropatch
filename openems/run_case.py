"""Run one case: python run_case.py [param=value ...]  -> touchstone/<case>.s2p + row in results.csv"""
import config, build_model, build_case_v2, os, sys, time, csv, shutil, numpy as np

COLS = ["case","loc","L","feed_x","gap","gap_in","t_water","dx","dy","S21_dB","S11_dB","S22_dB","mesh_cells","runtime_s"]

def done_cases():
    if not os.path.exists(config.RESULTS_CSV): return set()
    with open(config.RESULTS_CSV) as f: return {r["case"] for r in csv.DictReader(f)}

def run(p, tag=""):
    c2 = int(p.get("case", 1)) == 2                       # case=2: measured-housing model (build_case_v2)
    name = (build_case_v2.case_name(p) if c2 else config.case_name(p)) + tag
    if name in done_cases(): print("skip (done):", name); return None
    sp = os.path.join(config.SOLVER_TMP, name)
    shutil.rmtree(sp, ignore_errors=True); os.makedirs(sp)
    t0 = time.time()
    fdtd, csx, p1, p2, ncells = (build_case_v2 if c2 else build_model).build(p, sp, nrts=int(os.environ.get("NRTS", 15000)))
    fdtd.Run(sp, cleanup=True)
    f = np.linspace(config.F_BAND[0], config.F_BAND[1], 201)
    p1.CalcPort(sp, f); p2.CalcPort(sp, f)
    a1, b1 = p1.uf_inc, p1.uf_ref; b2 = p2.uf_ref          # port 1 excited; port 2 passive
    s11 = b1 / a1; s21 = b2 / a1
    # S22 from a second run is skipped (symmetry not assumed): approximate via port-2 reflection ratio is unavailable,
    # so S22 is left NaN unless excite=2 is run; patch S11 sanity is covered by validate_patch_air.py.
    i = int(np.argmin(abs(f - config.F0)))
    dB = lambda z: 20*np.log10(max(abs(z), 1e-12))
    rt = time.time() - t0
    if max(abs(s11[i]), abs(s21[i])) > 1.05:      # passive structure: |S| > 1 means the run blew up
        print("REJECTED: non-physical |S|>1 (unstable run)", abs(s11[i]), abs(s21[i])); return None
    row = dict(case=name, loc=int(p["loc"]), L=p["L"], feed_x=p["feed_x"], gap=p["gap"], gap_in=p["gap_in"], t_water=p["t_water"],
               dx=p["dx"], dy=p["dy"], S21_dB=round(dB(s21[i]),2), S11_dB=round(dB(s11[i]),2), S22_dB="", mesh_cells=ncells, runtime_s=round(rt))
    # touchstone (S11, S21 only; S12/S22 filled by reciprocity / NaN-safe zeros)
    os.makedirs(config.TOUCH, exist_ok=True)
    with open(os.path.join(config.TOUCH, name + ".s2p"), "w") as fh:
        fh.write("! S11, S21 from FDTD (port 1 excited); S12=S21 by reciprocity; S22 not simulated\n# GHz S RI R 50\n")
        for k in range(len(f)):
            fh.write("%.6f %.6e %.6e %.6e %.6e %.6e %.6e 0 0\n" % (f[k]/1e9, s11[k].real, s11[k].imag, s21[k].real, s21[k].imag, s21[k].real, s21[k].imag))
    new = not os.path.exists(config.RESULTS_CSV)
    with open(config.RESULTS_CSV, "a", newline="") as fh:
        w = csv.DictWriter(fh, COLS); 
        if new: w.writeheader()
        w.writerow(row)
    shutil.rmtree(sp, ignore_errors=True)       # drop big field dumps; results are saved
    print("RESULT", row); return row

if __name__ == "__main__":
    p = dict(config.NOM)
    for a in sys.argv[1:]:
        if "=" in a: k, v = a.split("="); p[k] = float(v)
    run(p)
