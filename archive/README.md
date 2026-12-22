# Archive

Material kept for the record that the current design does not depend on. Nothing here is needed to build the coupler or rerun the simulation.

| Folder | What it is | Why archived |
|---|---|---|
| `campaign1/` | First simulation campaign (26 cases, assumed 22 mm strip antenna): scripts, results, touchstone files, logs, plots, session log | Based on a guessed antenna and housing; superseded by the measured model. To rerun, copy `openems/` files back next to `config.py` (and restore `build_model` in `run_case.py`) |
| `invalid/` | Two invalid simulation runs (sliver mesh cells, dropped ground plane) | Kept as examples of failure; do not use the numbers |
| `docs/` | `NEXT_STEPS.md`, `CONSTRAINTS_AND_CONSIDERATIONS.md` | Written before the build and for the housing configuration; stale |
| `briefs/` | Original simulation briefs (CST and openEMS versions) and the Android viewer brief | Project history |
| `field_test_originals/` | Original phone photos and viewer snapshots from the 2026-11-20 pool test | Copies with descriptive names are in `docs/img/builds/` |
