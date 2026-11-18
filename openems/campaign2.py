"""Campaign 2: measured-housing model (case v2). Staged and adaptive; resumable (finished cases are skipped); wall-clock cap.
Results: results_case2.csv.   usage: python campaign2.py [--max-min 120] [--dry]
Stage A: plate depth scan with the patch fixed at z = -17 (where must the plate be?)      5 cases
Stage B: patch alignment to the plate (dx, dy); dy < 0 is blocked by the button frame      7 cases
Stage C: patch length L at the best alignment                                              5 cases
Stage D: feed position                                                                     3 cases
Stage E: cling-film gap, and water film (the seal)                                         6 cases
Stage F: wall / air-gap split of the 5.15 mm (clear wall 1.5 and 3.5 mm)                   2 cases
Stage G: water padding check (20 mm vs 15 mm)                                              1 case"""
import os, sys, time
os.environ.setdefault("RESULTS_CSV", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "results_case2.csv"))
os.environ.setdefault("NRTS", "25000")
import csv, json, config, run_case, build_case_v2 as bc

MAX = (float(sys.argv[sys.argv.index("--max-min") + 1]) if "--max-min" in sys.argv else 120) * 60
DRY = "--dry" in sys.argv
STAGES = sys.argv[sys.argv.index("--stages") + 1].upper() if "--stages" in sys.argv else "ABCDEFG"   # e.g. --stages AB
t0 = time.time(); skipped = []; times = []
base = dict(config.NOM, case=2.0, L=13.0, feed_x=4.0, gap=1.0, t_water=0.01, dx=0.0, dy=0.0, plate_zc=-17.0)

def rows():
    return list(csv.DictReader(open(config.RESULTS_CSV))) if os.path.exists(config.RESULTS_CSV) else []

def s21(p):
    n = bc.case_name(p)
    for r in rows():
        if r["case"] == n: return float(r["S21_dB"])
    return None

def go(p, tag=""):
    avg = sum(times) / len(times) if times else 240
    if time.time() - t0 + 1.15 * avg > MAX: skipped.append(bc.case_name(p)); print("SKIP (budget):", bc.case_name(p)); return
    if DRY: print("would run", bc.case_name(p)); return
    t1 = time.time(); r = run_case.run(p, tag)
    if r is not None: times.append(time.time() - t1)

def best(cands, key, default):
    sc = [(s21({**base, key: v}), v) for v in cands]; sc = [x for x in sc if x[0] is not None]
    return max(sc)[1] if sc else default

for zc in (-11.0, -14.0, -17.0, -20.0, -23.0): go({**base, "plate_zc": zc, "dx": -17.0 - zc})            # A: patch fixed at z = -17
dxs = (-6.0, -3.0, 0.0, 3.0, 6.0); dys = (0.0, 2.0, 4.0, 6.0)
for dx in dxs: go({**base, "dx": dx})                                                                    # B
for dy in dys[1:]: go({**base, "dy": dy})
DXCAP = float(sys.argv[sys.argv.index("--dx-cap") + 1]) if "--dx-cap" in sys.argv else 4.0   # a 21 mm board shifted more than ~+4 mm toward the lens runs into the bezel overhang
base["dx"] = min(best(dxs, "dx", 0.0), DXCAP); base["dy"] = best(dys, "dy", 0.0)
if set(STAGES) <= set("AB"):
    json.dump(dict(best=base, skipped=skipped, elapsed_min=round((time.time() - t0) / 60, 1), stages=STAGES), open(os.path.join(config.DATA, "campaign2_summary_%s.json" % STAGES), "w"), indent=1)
    print("DONE campaign 2 stages", STAGES, "best:", base, "skipped:", skipped, "elapsed_min:", round((time.time() - t0) / 60, 1)); sys.exit(0)
Ls = (12.0, 12.5, 13.0, 13.5, 14.0, 15.0)
for L in Ls: go({**base, "L": L})                                                                        # C
base["L"] = best(Ls, "L", 13.0)
fxs = (3.0, 4.0, 5.0, 6.0)
for fx in fxs: go({**base, "feed_x": fx})                                                                # D
base["feed_x"] = best(fxs, "feed_x", 4.0)
for g in (0.5, 2.0, 3.0, 4.0): go({**base, "gap": g})                                                    # E
for tw in (0.5, 2.0): go({**base, "t_water": tw})
for hw in (1.5, 3.5): go({**base, "hw": hw})                                                             # F
go({**base, "water_pad": 20.0}, "_pad20")                                                                 # G
json.dump(dict(best=base, skipped=skipped, elapsed_min=round((time.time() - t0) / 60, 1)), open(os.path.join(config.DATA, "campaign2_summary.json"), "w"), indent=1)
print("DONE campaign 2. best:", base, "skipped:", skipped, "elapsed_min:", round((time.time() - t0) / 60, 1))
