# Simulation brief (openEMS): GoPro underwater Wi-Fi patch coupler

Updated Nov 10, 2026. This brief supplements `Simulation brief GoPro underwater Wi-Fi patch coupler.md`, which stays the reference for the goal, geometry table, materials, sweep table, time budget and report contents. Only the solver and automation change here. CST has been dropped and its files deleted: only openEMS is used.

## Why openEMS

CST Learning Edition needs the university license server (unreachable off campus) and caps mesh cells. openEMS is an open-source FDTD solver that runs headless from Python with no license and no cell cap (limited only by RAM). It models lossy dielectrics, lumped 50 Ω ports, conducting sheets and PEC, and gives S-parameters directly.

## Environment

| Item | Value |
| --- | --- |
| OS | Windows 11 |
| openEMS | v0.37.0, unpacked at `C:\sim\openEMS\openEMS` |
| Python | 3.13 venv at `C:\sim\venv313` (openEMS wheels exist only for 3.13/3.14; system Python is 3.10) |
| Run scripts with | `C:\sim\venv313\Scripts\python.exe openems\<script>.py` |
| DLL path | `CSXCAD_INSTALL_PATH` is set inside `openems/config.py`; no manual setup |
| Solver scratch | `C:\sim\openems_runs\` (field dumps stay out of the project) |
| Units | mm in the model, Hz in the solver |
| Ports | Port 1 = internal GoPro antenna, port 2 = patch feed |

## Repository layout

See `README.md` (layout, scripts, setup) and `docs/` (session notes, constraints, next steps, results table). This brief is kept as the technical reference for the openEMS pipeline.

## Differences from the original (CST) plan

- **Solver:** time domain (FDTD). The brief allows this if it converges. End criterion -40 dB, with a timestep cap.
- **Water:** constant εr = 78 with conductivity set from tanδ = 0.13 at 2.437 GHz (no Debye model). Fine for a 2.3-2.6 GHz band and relative comparisons.
- **Thin metals:** foil and copper are conducting sheets (`AddConductingSheet`) with the brief's conductivities.
- **Mesh limit:** none, but runtime scales with cell count. The model is still cropped to the top-right corner (40 × 40 × 34 mm) to keep runs short.
- **Boundaries:** PML with the water background; 15 mm padding is the default and the padding check compares 15 vs 20 mm (within 0.5 dB).
- **Ports:** lumped ports (`AddLumpedPort`), S21 = port-2 wave out / port-1 wave in via `CalcPort`.
- **Output:** Touchstone `.s2p` written with `scikit-rf`, one per run, named by the case convention.

## Pipeline (all in `openems/`)

1. `config.py`: parameters, materials, case naming. Single source of truth.
2. `validate_patch_air.py`: patch alone in air, S11 dip check. **Done.**
3. `build_model.py`: full cropped model from the parameters.
4. `run_case.py`: run one case, save a `.s2p`, append a row to `results.csv`.
5. `sweep.py`: priority-ordered sweeps, resumes from `results.csv`, enforces the 2-hour budget and never starts a case that cannot finish. Skipped cases go in the report.
6. `plots.py`, `report.py`: as in the original brief.

`results.csv` columns are unchanged: case, loc, L, feed_x, gap, gap_in, t_water, dx, dy, S21_dB, S11_dB, S22_dB (at 2.437 GHz), mesh_cells, runtime_s.

## Interpretation of offsets

`dx` and `dy` shift the patch along its in-plane length (u) and width (v) axes on whichever face is chosen, because the global x axis is the face normal on the side face.

## Status

| Step | State |
| --- | --- |
| openEMS + Python 3.13 installed | Done |
| Validation, patch in air | Done: resonance 2.328 GHz, S11 -12.1 dB, 2m42s, 153k cells. About 4.5% below 2.44 GHz; L ≈ 14.3 mm would centre it in air |
| Full model | Next. Stop for the user's visual check in AppCSXCAD before sweeps (per the original rules) |
| Timing and trimmed case count | After the first full case |
| Sweeps, plots, report | Pending |

## Open assumptions (unchanged)

Internal antenna position and type (placeholder: 22 mm monopole strip in the top-right corner, to be confirmed from FCC ID photos), housing wall thickness on the side and front faces, and the inner air gap.

## Update 2: plate antenna and buildable geometry (prepared, NOT yet run)

New information since the first campaign (26 cases, all in `results.csv`):

- **Antenna (FCC ID CNF-CPSS1):** a stamped sheet-metal plate, about 12 x 13 mm, 0.3 mm thick, flat against the camera's right wall. The SAR report's back-view diagram puts it 2.1 mm in from the right edge, 7.3 mm below the top and 30.8 mm above the bottom, so it spans about 7.3 to 20.3 mm below the top. Its depth (front-to-back) position is NOT given and is scanned in the simulation. The first campaign used an assumed 22 mm strip under the top face, so its placement results (dx, dy) are superseded.
- **Right-side button** about 24-25 mm below the camera top, protruding 3-4 mm: use a 3.5-4 mm spacer under the board (4 mm gap measured at -2.2 dB vs 1 mm in the first campaign).
- **Build constraints:** edge-mount SMA only, and the FR4 may not be drilled. So: edge-fed patch (3 mm line from the board's top edge), short made by wrapping the foil around the board edge (short edge flush with the board edge, board 22 x 30 mm so it stays within the housing front), no holes.

### Model switches (`openems/build_model.py`, defaults keep the old behaviour)
`plate=1` plate antenna at `plate_zc` (centre depth, default -17); `build=1` buildable geometry; `board_u` board length along the lens axis (default 22).

### Campaign (`openems/refine2.py`, 12 cases, results in `results_plate.csv`)
Baseline `dy=-2` (patch centred on the plate height): 1) plate with the old drilled geometry, 2) buildable, 3-5) L = 12.5, 13.5, 14, 6-7) dx = +5, -5, 8-9) dy = -7, +3, 10) gap 4 mm, 11-12) plate depth -11 and -23 mm. All 12 build; 380k-440k cells, expected about 3 min each, about 36-40 min total. Built-in time cap: `--max-min 45` (default).

### How to run
```
C:\sim\venv313\Scripts\python.exe -u openems\refine2.py --max-min 45 > logs\refine2.log
set DASH_LOG=logs\refine2.log & set DASH_TOTAL=12 & set DASH_USED_MIN=0 & set DASH_BUDGET_MIN=45 & set RESULTS_CSV=results_plate.csv
C:\sim\venv313\Scripts\python.exe openems\dashboard.py      (then open http://localhost:8765)
C:\sim\venv313\Scripts\python.exe openems\make_stencil_v2.py      (after the run: writes report\patch_stencil_v2.pdf from the best case)
```
`report\patch_stencil_v2.pdf` already exists as a PRELIMINARY layout (default values) and is overwritten after the run.

### Status
Nothing from this campaign has been run. The user asked to hold the runs until they say go.
