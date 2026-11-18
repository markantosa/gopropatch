"""Priority-ordered sweeps with a wall-clock budget. Resumes from results.csv (finished cases are skipped).
usage: python sweep.py [--used-min N]   (N = solver minutes already spent, e.g. on validation and failed runs)"""
import config, run_case, csv, sys, time, json, os

BUDGET_S = 120 * 60
used0 = 0.0
if "--used-min" in sys.argv: used0 = float(sys.argv[sys.argv.index("--used-min") + 1]) * 60
t_start = time.time()
skipped = []

def rows():
    if not os.path.exists(config.RESULTS_CSV): return []
    with open(config.RESULTS_CSV) as f: return list(csv.DictReader(f))

def mean_rt():
    r = [float(x["runtime_s"]) for x in rows()]; return sum(r) / len(r) if r else 180.0

def elapsed(): return used0 + time.time() - t_start

def go(p, tag=""):
    name = config.case_name(p) + tag
    if elapsed() + 1.15 * mean_rt() > BUDGET_S:
        skipped.append(name); print("SKIP (budget):", name); return
    run_case.run(p, tag)

def s21(**kw):
    p = dict(config.NOM); p.update(kw); name = config.case_name(p)
    for r in rows():
        if r["case"] == name: return float(r["S21_dB"])
    return -999.0

def best(vals, key):
    return max(vals, key=lambda v: s21(**{**base, key: v}))

base = dict(config.NOM)
for loc in (1, 2): go({**base, "loc": loc})                     # 1 mount location
base["loc"] = best((1, 2), "loc") if all(s21(**{**base, "loc": l}) > -999 for l in (1, 2)) else 1
for L in (13, 14, 15, 16, 17): go({**base, "L": float(L)})     # 2 patch length at best spot
Ls = [float(L) for L in (13, 14, 15, 16, 17) if s21(**{**base, "L": float(L)}) > -999]
if Ls: base["L"] = best(Ls, "L")
for fx in (2, 4, 6, 8): go({**base, "feed_x": float(fx)})      # 3 feed position
fxs = [float(v) for v in (2, 4, 6, 8) if s21(**{**base, "feed_x": float(v)}) > -999]
if fxs: base["feed_x"] = best(fxs, "feed_x")
for tw in (0.01, 0.5, 2.0): go({**base, "t_water": tw})        # 4 water film
for g in (0.5, 1.5, 3.0): go({**base, "gap": g})               # 5 gap
for k, v in (("dx", 5.0), ("dx", -5.0), ("dy", 5.0), ("dy", -5.0)): go({**base, k: v})   # 6 position offset
for gi in (0.5, 2.0): go({**base, "gap_in": gi})               # 7 inner air gap
go({**base, "water_pad": 20.0}, "_pad20")                       # water padding check (15 vs 20 mm)

json.dump(dict(best=base, skipped=skipped, elapsed_min=round(elapsed() / 60, 1)), open(os.path.join(config.DATA, "sweep_summary.json"), "w"), indent=1)
print("DONE best:", base, "skipped:", skipped, "elapsed_min:", round(elapsed() / 60, 1))
