"""Extra cases around the best design, budget-guarded. Run after sweep.py. usage: python refine.py --used-min 93.3"""
import config, run_case, sys, time
used0 = float(sys.argv[sys.argv.index("--used-min") + 1]) * 60; t0 = time.time(); BUDGET = 120 * 60 - 60
base = dict(config.NOM, L=13.0)
for kw in ({"L": 12.0}, {"L": 11.0}, {"dy": -8.0}, {"dy": -10.0}):
    if used0 + time.time() - t0 + 220 > BUDGET: print("SKIP (budget):", kw); continue
    run_case.run({**base, **kw})
print("DONE refine elapsed_min:", round((used0 + time.time() - t0) / 60, 1))
