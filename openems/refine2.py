"""Rerun campaign with the plate antenna (FCC drawing + SAR report) and the buildable edge-fed geometry.
Results go to results_plate.csv. usage: python refine2.py [--max-min 45]"""
import os, sys, time
os.environ.setdefault("RESULTS_CSV", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "results_plate.csv"))
import config, run_case
MAX = (float(sys.argv[sys.argv.index("--max-min") + 1]) if "--max-min" in sys.argv else 45) * 60
t0 = time.time(); times = []
base = dict(config.NOM, L=13.0, dy=-2.0, plate=1.0, build=1.0)
cases = [dict(build=0.0), {}, {"L": 12.5}, {"L": 13.5}, {"L": 14.0}, {"dx": 5.0}, {"dx": -5.0}, {"dy": -7.0}, {"dy": 3.0},
         {"gap": 4.0}, {"plate_zc": -11.0}, {"plate_zc": -23.0}]
for kw in cases:
    avg = sum(times) / len(times) if times else 240
    if time.time() - t0 + 1.15 * avg > MAX: print("SKIP (budget):", kw); continue
    t1 = time.time(); run_case.run({**base, **kw}); times.append(time.time() - t1)
print("DONE campaign elapsed_min:", round((time.time() - t0) / 60, 1))
