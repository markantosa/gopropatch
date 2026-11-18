# Simulation brief: GoPro underwater Wi-Fi patch coupler

Nov 10, 2026 · @Vincent

## Context and goal

We want to maximise 2.4 GHz power transfer from a GoPro Hero 13 Black's internal Wi-Fi antenna into an external patch coupler, with the camera 1 m underwater in a pool.

The camera livestreams to YouTube over Wi-Fi. Water absorbs roughly 2–3 dB/cm at 2.4 GHz, so nothing reaches the surface through the water. Instead, a patch antenna pressed against the camera picks up the signal by near-field coupling and sends it up a coax to an antenna (or access point) above the surface.

The camera sits inside GoPro's protective housing, whose large latch makes the top about 10 mm thick. The internal antenna is believed to be in the top-right corner (viewed from the lens), so the coupler is a small shorted patch on the housing's upper right side. The camera must not be modified, so the coupler is held on by straps with a cling-film filler layer and a perimeter seal.

## What we need from the sim

The figure of merit is **S21 between the GoPro's internal antenna port and the patch port at 2.437 GHz** (Wi-Fi channel 6, which the router will be locked to). The patch's free-space S11 matters only as a sanity check, since the patch never works in free air.

Questions to answer:

1. Which mounting spot, patch length and feed position give the best S21 with the housing and filler present?
2. How fast does S21 fall as the gap between patch and camera grows?
3. How precisely does the patch need to be positioned over the internal antenna?
4. How much S21 is lost if a thin water film gets into the gap? This tells us how good the seal must be.

Results will be used as relative comparisons, alongside RSSI measured in the pool. Absolute S21 values will not match reality because the camera model is simplified.

## Model geometry

All dimensions should be parameters so the sweeps below can run without rebuilding by hand.

| Part | Model as | Size / notes |
| --- | --- | --- |
| Housing | Polycarbonate shell around the camera | Measure outer size and wall thickness; assume 2.5 mm wall |
| Housing latch | Plastic block on the top rear | About 10 mm from the camera's top surface to the top of the latch; rough shape is enough |
| Air gap inside housing | Air between camera and housing wall | Parameter `gap_in`, assume 1 mm |
| Camera shell | Plastic box, 2 mm wall | 71 × 50 × 34 mm outer |
| Camera internals | PEC block inside the shell | About 65 × 44 × 25 mm, standing in for main board and battery |
| Internal Wi-Fi antenna | Small PIFA or monopole in the top-right corner (viewed from the lens), discrete 50 Ω port | Confirm position and type from the FCC ID internal photos (fccid.io) |
| Gap filler | Cling film (polyethylene) between housing and patch | Thickness `gap`, nominal 1 mm |
| Patch substrate | FR4 board | 1.6 mm thick (confirmed) |
| Ground | Copper on the board's underside, faces the water | 30 × 30 mm |
| Shorted patch | Aluminium foil on the FR4 top, faces the housing, shorted to ground along one 20 mm edge | L = 15 mm, W = 20 mm |
| Feed | Discrete 50 Ω port from ground to patch | `feed_x` from the short, nominal 4 mm, centred across W |
| Mount location | Where the patch sits on the housing | `loc`: upper right side face (default) or top-right of the front face. The top is dropped: at about 10 mm from the camera it is too far for good coupling |
| Water film (sweep only) | Water slab in the gap | Thickness `t_water`, default 0.01 mm (not zero, to avoid a zero-thickness solid) |
| Surroundings | Pool water filling the background | At least 30 mm of water around the housing (15 mm if the mesh limit forces it) |

The full inset-fed patch (29 × 37 mm on a 50 × 57 mm ground) is out of scope: the housing latch blocks the top face. Revisit only if the camera is later used without the housing.

## Materials

Values are assumptions at 2.44 GHz; adjust if better data turns up.

| Material | εr | tanδ / σ | Notes |
| --- | --- | --- | --- |
| Pool water | 78 | tanδ ≈ 0.12–0.15 | Use CST's dispersive (Debye) water from the library if available. Mostly dielectric loss; chlorine adds a little conductivity. |
| FR4 | 4.3 | tanδ ≈ 0.02 | Standard library FR4 is fine |
| Housing (polycarbonate) | 2.9 | tanδ ≈ 0.01 | Clear GoPro protective housing |
| Camera shell (plastic) | 2.9 | tanδ ≈ 0.01 | Polycarbonate-like |
| Air (inside housing) | 1.0 | — | Dry gap between camera and housing |
| Cling film (polyethylene) | 2.3 | tanδ ≈ 0.001 | Gap filler |
| Aluminium foil (patch) | — | σ = 3.5 × 10⁷ S/m | Model as a thin sheet |
| Copper (ground) | — | σ = 5.8 × 10⁷ S/m | Model as a thin sheet |
| Camera internals | — | PEC | Rough stand-in only |

## Ports, solver and mesh

- **Ports:** port 1 is a discrete 50 Ω port on the internal antenna; port 2 is a discrete 50 Ω port between ground and patch at the feed point. The real build uses an edge-launch SMA and a short foil line; a discrete port is close enough for comparisons.
- **Frequency range:** 2.2–2.7 GHz, with a result point at 2.437 GHz.
- **Boundaries:** open (add space), with pool water as the background material. Water absorbs so strongly that about 30 mm of water around the camera is enough.
- **Solver:** frequency domain is preferred, because the water is dispersive and lossy and we only care about a narrow band. Time domain is acceptable if it converges.
- **Mesh:** the wavelength in water is about 14 mm, so aim for cells of about 1 mm or finer in the water and gap. Model foil and copper as thin sheets rather than meshing their thickness.
- **Automation:** see the CST pipeline section below. The Learning Edition's limits shape how this is done.

## Sweeps, in priority order

Hold the other parameters at nominal while sweeping one, unless noted.

| # | Parameter | Default values | Cases | Answers |
| --- | --- | --- | --- | --- |
| 1 | Mount location `loc` | The 2 candidate spots | 2 | Which face couples best to a top-right antenna |
| 2 | Patch length `L` | 13, 14, 15, 16, 17 mm (at the best spot) | 5 | Where S21 peaks at 2.437 GHz. Each run covers the whole band, so interpolate the resonance shift rather than adding steps |
| 3 | Feed position `feed_x` | 2, 4, 6, 8 mm from the short | 4 | Best match into the coax |
| 4 | Water film `t_water` | 0.01, 0.5, 2 mm | 3 | How much a leaky seal costs |
| 5 | Gap `gap` | 0.5, 1.5, 3 mm | 3 | How fast coupling falls with distance |
| 6 | Position offset `dx`, `dy` | ±5 mm, one axis at a time | 4 | How precise placement must be |
| 7 | Inner air gap `gap_in` | 0.5, 2 mm | 2 | How sensitive results are to the unknown housing fit |

Total: 23 cases, plus the validation case and the water-padding check.

The Learning Edition has no optimiser. If time allows, run a finer manual sweep around the best case, varying `L` and feed position to maximise S21 at 2.437 GHz.

### Time budget: 2 hours total

All solver runs, including validation and the padding check, must finish within **2 hours of wall-clock time**. Size the number of cases to fit:

1. Time the validation case and the first full-model case.
2. Cases that fit = (120 min − time already used) ÷ (minutes per full case), minus about 15% margin.
3. Tell the user the estimated case count and the trimmed plan before starting the sweeps.

If fewer than 23 cases fit, cut in this order until it fits:

1. Drop sweep 7 (inner air gap).
2. Sweep 6: `dx` only (2 cases).
3. Sweep 5: 0.5 and 3 mm only.
4. Sweep 4: 0.01 and 1 mm only.
5. Sweep 2: 13, 15, 17 mm only.
6. Sweep 3: 3 and 6 mm only.

The minimum useful set is about 11 cases (sweeps 1–5 at their reduced sizes). If even that doesn't fit, speed up each case before cutting further.

To make each case faster: narrow the band to 2.3–2.6 GHz, cap adaptive mesh passes, keep field monitors off, and coarsen the mesh away from the patch and gap.

If time is left over, refine around the best case: `L` ± 0.5 mm, then `feed_x` ± 1 mm.

`sweep.py` must track elapsed time, run cases in priority order, and not start a case that can't finish before the 2-hour mark. Skipped cases are listed in the report.

## CST pipeline (for Claude Code)

The sim runs on the **CST Studio Suite Learning (Student) Edition**. It limits mesh cells, and historically has blocked built-in scripting, macros and the optimiser. So the first job is to find out which automation route works, and the model must stay small.

### Environment

| Item | Value |
| --- | --- |
| OS | Windows laptop |
| CST version | Fill in (e.g. 2025) |
| Install path | Fill in, e.g. `C:\Program Files (x86)\CST Studio Suite 2025` |
| Python libraries | `<install path>\AMD64\python_cst_libraries` |
| Working folder | `C:\sim\coupler\` with `runs\`, `touchstone\`, `plots\` subfolders |
| Units | mm, GHz |
| Port numbering | Port 1 = internal GoPro antenna, port 2 = patch |

### Step 0: check automation access (do this first, report back before anything else)

1. **External Python:** import `cst.interface`, start a `DesignEnvironment`, create a new microwave project, add one brick through `modeler.add_to_history`, and save.
2. **If refused, try COM:** drive CST from Python via `pywin32`. One Learning Edition user reported that external ActiveX/COM control (from Excel VBA) still works when internal scripting is blocked.
3. **If both fail:** use the semi-manual route below.

### Automated route

Built-in Parameter Sweep and the optimiser may be unavailable, so all looping happens in Python.

1. `build_model.py`: creates the project, units, materials, all parameters, and the geometry. Each part is its own named history entry. Adds ports, open boundaries with water background, and the 2.2–2.7 GHz range. No field monitors, to save memory.
2. `run_case.py`: sets parameters, rebuilds, runs the frequency-domain solver, saves to `runs\<case>.cst`.
3. `extract.py`: reads S-parameters with `cst.results`, writes a Touchstone file, and appends one row to `results.csv`.
4. `sweep.py`: runs the sweep table case by case and skips cases already in `results.csv`, so it can resume after a crash.
5. `plots.py`: S21 vs frequency for the best cases, and S21 at 2.437 GHz vs each swept parameter.

`results.csv` columns: case, loc, L, feed\_x, gap, gap\_in, t\_water, dx, dy, S21\_dB, S11\_dB, S22\_dB (all at 2.437 GHz), mesh\_cells, runtime\_s.

Case names encode parameters, e.g. `loc1_L15p0_fx4_g1p0_gi1p0_w0p01`.

### Staying under the mesh limit

- Find the limit for this version first; the solver refuses to start above it. Log the cell count for every run.
- **Crop the model to the top-right corner:** a block of housing and camera about 40 × 40 × 35 mm around the antenna and patch. Water absorbs so strongly that distant parts of the camera barely matter.
- Reduce water padding to 15 mm if needed, and check once that 15 mm and 20 mm give the same S21 within about 0.5 dB.
- Use thin sheets for all metals, refine the mesh only in the gap and around the patch, and cap adaptive mesh passes.

### Semi-manual route (if no automation works)

1. Claude Code writes a step-by-step build list with every dimension as a named parameter. The user builds the model once in the GUI.
2. The user runs each sweep case (changing parameters by hand or with Parameter Sweep if available) and exports S-parameters as Touchstone files named by the case convention into `touchstone\`.
3. Claude Code does everything else: parsing, `results.csv`, plots, and the recommended design.

### Simulation report (Word)

`report.py` builds `report\coupler_sim_report.docx` with `python-docx`, from `results.csv` and the plots. It runs after the sweeps and does not count toward the 2-hour solver budget.

1. **Summary:** recommended mounting spot, `L` and `feed_x`, expected S21 at 2.437 GHz, and one table of the key sensitivities (water film, gap, placement).
2. **Setup:** CST version, model geometry and cropping, materials, ports, solver and mesh settings, mesh cell counts. Include a model screenshot if the user provides one.
3. **Validation:** patch-in-air resonance vs the expected 2.44 GHz, and the water-padding check.
4. **Results:** one subsection per sweep, each with its plot and a one-sentence finding.
5. **Limitations:** simplified camera model, assumed antenna location, Learning Edition mesh limit, and any cases skipped for time.
6. **Appendix:** the full results table and the list of Touchstone files.

Plots are PNG at 300 dpi with units on the axes; S-parameters are reported in dB to 0.1 dB.

### Rules for Claude Code

- Check method names against the Python documentation in CST's help folder for this version. Don't guess the API.
- Run the validation case (patch alone in air, expect resonance near 2.44 GHz) before building the full model.
- After building the full model, stop and ask the user to check it visually in the GUI before running sweeps.
- Never overwrite or delete previous runs; save after every case.

## Deliverables and validation

Deliverables:

- [ ] Parametric CST model file
- [ ] Touchstone (.s2p) file per run, named by parameter values
- [ ] Plot of S21 vs frequency for the best design, plus S21 at 2.437 GHz vs each swept parameter
- [ ] Recommended `L` and feed position to cut on the real board, plus the best mounting spot
- [ ] Simulation report as a Word document (see the pipeline section)

Validation before the full model:

1. Simulate the patch alone in air and check it resonates near 2.44 GHz (S11 dip). This confirms materials and port setup.
2. If a NanoVNA is available, measure the built patch on the camera and compare its S11 with the sim.

Open questions:

- Exact location and type of the internal antenna (check the FCC ID filing photos).
- Housing wall thickness on the side and front faces.
- Air gap between the camera and the housing walls (measure if possible).
