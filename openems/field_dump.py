"""Run the recommended design with a frequency-domain E-field dump at 2.437 GHz (for near-field heatmaps).
Two cases: dry (t_water 0.01 = no film) and a 0.5 mm water film in the gap.  Does NOT write results_case2.csv.
Output: C:/sim/openems_runs/fields/<name>/  (HDF5 dump + geometry.json + s21.txt).  Usage: python -u field_dump.py [dry|wet ...]"""
import config, build_case_v2 as bc, os, sys, json, time, shutil, numpy as np

OUT = os.path.join(os.path.dirname(config.SOLVER_TMP), "fields")
CASES = {"dry": dict(t_water=0.01), "wet": dict(t_water=0.5)}


def run(tag):
    p = dict(bc.DEFAULTS); p.update(L=14.0, dx=4.0); p.update(CASES[tag])
    sp = os.path.join(OUT, tag); shutil.rmtree(sp, ignore_errors=True); os.makedirs(sp)
    t0 = time.time()
    fdtd, csx, p1, p2, n = bc.build(p, sp, nrts=25000)
    mesh = csx.GetGrid()
    lo = [mesh.GetLine(i, 0) for i in range(3)]; hi = [mesh.GetLine(i, mesh.GetQtyLines(i) - 1) for i in range(3)]
    d = csx.AddDump("Efd", dump_type=10, dump_mode=2, file_type=1, frequency=[config.F0])        # E-field, frequency domain, hdf5
    d.AddBox(lo, hi)
    json.dump(dict(case=bc.case_name(p), p=p, geom=[(a, b, list(c), list(e)) for a, b, c, e in bc.GEOM], domain=[lo, hi]), open(os.path.join(sp, "geometry.json"), "w"))
    print("cells", n, "domain", lo, hi, flush=True)
    fdtd.Run(sp, cleanup=True)
    f = np.linspace(config.F_BAND[0], config.F_BAND[1], 201); p1.CalcPort(sp, f); p2.CalcPort(sp, f)
    i = int(np.argmin(abs(f - config.F0))); s21 = 20 * np.log10(abs(p2.uf_ref[i] / p1.uf_inc[i]))
    open(os.path.join(sp, "s21.txt"), "w").write("%.2f\n" % s21)
    print("RESULT", tag, "S21 = %.2f dB" % s21, "time %d s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    for t in (sys.argv[1:] or ["dry", "wet"]): run(t)
