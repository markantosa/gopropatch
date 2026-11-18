# Underwater Wi-Fi patch coupler for a GoPro Hero 13 Black

An openEMS simulation study and build design for getting Wi-Fi out of a camera that sits 1 m underwater in a pool.

Water absorbs about 2 to 3 dB per centimetre at 2.4 GHz, so the camera's own antenna cannot reach the surface. The idea: press a small **shorted quarter-wave patch** onto the camera's protective housing, directly over the camera's internal Wi-Fi antenna, and carry the signal up a coax cable. The coupling happens in the near field, across a few millimetres of plastic and cling film.

![Near field of the recommended design, dry gap versus a 0.5 mm water film](docs/img/near_field_dry_vs_wet.png)

*|E| at 2.437 GHz (dB below the dry-case maximum). Top: dry gap, S21 = -14.0 dB. Bottom: a 0.5 mm water film in the gap, S21 = -22.5 dB. All values in this repo are **relative** (trends and ratios), not absolute link budgets.*

## Result

| Item | Recommended value |
|---|---|
| Coupler | Shorted quarter-wave patch, 14 x 20 mm foil (cut 15 mm, trim to 14), on 1.6 mm FR4, copper ground facing the water; board 21 x 26 mm; no drilling |
| Feed | 4 mm from the short edge, 3 mm foil line to the board's top edge, edge-launch SMA |
| Position | Right wall of the housing (the wall with the button). Patch centre about 4 mm toward the lens from the antenna plate's centre, as low as the button frame allows |
| Interface | About 1 mm of cling film. **Keep the gap dry** |
| Simulated coupling | S21 = -13.8 dB (relative) |

What the 31-case campaign found:

| Variable | Effect on S21 |
|---|---|
| Water film in the gap | 0.5 mm costs **8.8 dB**, 2 mm costs **25.7 dB**. Sealing matters more than any dimension |
| Patch length | Sharp peak at 14.0 to 14.1 mm; about 3 dB lost per mm either way |
| Patch height | Best as low as the button frame allows; about 1 dB per mm beyond +2 mm |
| Patch position along the depth | About 3 mm tolerance for 1 to 2 dB |
| Cling-film gap | About 1.2 dB per mm |
| Feed position (3 to 5 mm) | Within 0.5 dB |
| Wall / air split, water padding | No effect |

![S21 against each parameter](docs/img/results_sweeps.png)

## How it was done

1. **Locate the antenna.** The FCC filing for FCC ID CNF-CPSS1 (SAR report picture 11.1 and the antenna drawing) puts the Wi-Fi antenna on the **right wall**, not the top: a 11.98 x 13.00 x 0.30 mm stamped-metal plate, 2.1 mm from the right edge, 7.3 mm below the top.
2. **Measure the housing** with a caliper and rulers in photos: 82.1 x 63.5 x 45.3 mm, 5.15 mm per side, a 3 to 4 mm button on the antenna wall.
3. **Model it** in openEMS (FDTD): housing, camera, antenna plate, edge-fed patch board; checked against the photos to about 1 mm.
4. **Check the solver** (energy decay, time-step count, every metal plane on a mesh line); two early invalid runs were caught, fixed and archived.
5. **Run two campaigns** (26 cases on a guessed housing, then 31 on the measured one), plus a field dump for the near-field pictures.
6. **Produce a build stencil** (1:1 printable PDF) with trim marks and the placement on the housing.

![Housing measurements](docs/img/housing_measurements.jpg)

*(a) Model outlines on the side photo. (b) Width 82.1 mm. (c) Height 63.5 mm. (d) Depth ruler, 45.3 mm. (e) Height ruler. The photos are the author's own.*

| Placement on the housing (to scale) | Why a shorted patch |
|---|---|
| ![Placement](docs/img/placement_on_housing.png) | ![Patch explainer](docs/img/patch_explainer.png) |

![Model sections](docs/img/model_case_v2_views.png)

![Printable stencil, pages 1 and 2](docs/img/stencil_pages.png)

*The stencil is `report/patch_stencil_v2.pdf`: print it at 100% and check the 50 mm bar.*

## Repository layout

```
README.md, LICENSE, requirements.txt
data/                   results_case2.csv (campaign 2, 31 rows <- the results that matter), results.csv (campaign 1,
                        guessed housing, superseded), *_summary*.json (best settings from the drivers),
                        invalid/ (invalid runs, kept for the record)
openems/                all code (see below)
touchstone/             one .s2p per case (S11, S21; INVALID_* copies kept)
logs/                   solver logs per run (time-step progress, convergence)
plots/                  sweep plots, model sections, near-field figures
docs/                   session logs, model description, evidence map, results tables, briefs
docs/builds/            the two build variants: edge-launch SMA and direct solder
docs/img/               figures used in this README and the docs
docs/briefs/            the original brief (CST), its openEMS version and the Android viewer brief
gopro case measurements/   the author's original photos
report/                 patch_stencil_v2.pdf (current stencil), report builders, archive/
```

Start with [docs/CASE_MODEL_V2.md](docs/CASE_MODEL_V2.md) (the measured model, with sources and confidence for every parameter) and [docs/SESSION_2026-11-11.md](docs/SESSION_2026-11-11.md) (campaign 2 results, recommended design, mistakes and fixes).

| Doc | Content |
|---|---|
| [docs/CASE_MODEL_V2.md](docs/CASE_MODEL_V2.md) | Orientation, photo calibration, model parameters, antenna space, open items |
| [docs/RESULTS_CASE2.md](docs/RESULTS_CASE2.md) | Table of all campaign 2 cases |
| [docs/SESSION_2026-11-11.md](docs/SESSION_2026-11-11.md) | Measured model, campaign 2 and the recommended design |
| [docs/SESSION_2026-11-10.md](docs/SESSION_2026-11-10.md) | First session: switch to openEMS, campaign 1 |
| [docs/RESULTS_CAMPAIGN1.md](docs/RESULTS_CAMPAIGN1.md) | The 26 campaign 1 cases (superseded) |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Each photo and FCC image: what it shows and what was taken from it |
| [docs/CONSTRAINTS_AND_CONSIDERATIONS.md](docs/CONSTRAINTS_AND_CONSIDERATIONS.md) | Build constraints (no drilling, edge SMA, cling wrap) and their consequences |
| [docs/NEXT_STEPS.md](docs/NEXT_STEPS.md) | What is still open and the measurement sheet |
| [docs/builds/](docs/builds/README.md) | The two builds: A edge-launch SMA, B direct-solder coax (built, first sample) |
| [docs/briefs/](docs/briefs/) | The original brief and the openEMS version |

## Code (`openems/`)

| Script | Purpose |
|---|---|
| `config.py` | Single source of truth: paths, frequency, materials, parameters of the measured housing (`CASE2`) |
| `build_case_v2.py` | **Measured-housing model** (geometry, mesh, ports; stops if a metal plane is off a mesh line) |
| `run_case.py` | Runs one case (`case=2` selects the measured model); writes a `.s2p` and a results row |
| `campaign2.py` | Staged, resumable driver for campaign 2 (`--stages`, `--max-min`) |
| `field_dump.py`, `plot_fields.py` | Run the recommended design with a field dump (dry and water film) and draw the near-field heatmaps |
| `render_case_v2.py` | Model cross-sections and the overlay on the side photo |
| `make_stencil_v2.py` | Writes the stencil PDF from the best case in `data/results_case2.csv` |
| `plot_case2_all.py`, `plot_case2_AB.py`, `summarise_results.py` | Plots and tables from the results |
| `draw_patch_explainer.py` | The patch-shape diagram |
| `dashboard.py` | Live progress page at http://localhost:8765 |
| `build_model.py`, `sweep.py`, `refine*.py`, `report.py`, `make_stencil.py`, `plots.py`, `render_model.py`, `validate_patch_air.py` | Campaign 1 (guessed housing); kept for reproducibility, superseded |

## Running it

Tested on Windows 11 with openEMS 0.37.0 and Python 3.13 (the openEMS wheels only exist for 3.13 and 3.14).

1. Download openEMS v0.37.0 from the [openEMS-Project releases](https://github.com/thliebig/openEMS-Project) and unzip it.
2. Create a Python 3.13 virtual environment, install the openEMS wheels from the unzipped folder (`pip install --no-index --find-links <openEMS>\python openEMS`), then `pip install -r requirements.txt` for the rest.
3. Point the scripts at your install (defaults are `C:\sim\...`):
   ```
   set OPENEMS_HOME=C:\path\to\openEMS      (folder that contains openEMS.exe)
   set SOLVER_TMP=C:\path\to\scratch        (large field dumps go here, outside the repo)
   ```
4. One case, then the campaign:
   ```
   python openems\build_case_v2.py L=14 dx=4        # builds the model, prints the cell count
   python openems\run_case.py case=2 L=14 dx=4      # about 3 minutes
   set RESULTS_CSV=data\results_case2.csv
   python -u openems\campaign2.py --max-min 120     # stages A to G, about 80 minutes, resumable
   ```

## Limitations

- Results are **relative**. The camera's electronics are one block of perfect conductor, and the antenna is a flat plate.
- The antenna plate's **depth** (front to back) is not in any FCC view; the model scans it, and the build needs a physical hot-spot search in the pool.
- Not modelled: interrupted ground and holes in salvaged FR4, a tilted board, ribs on the housing, the cable and the pool.
- **Build B (direct solder) has a first physical sample; nothing has been measured with RF yet.** See [docs/builds/](docs/builds/README.md).

## Conventions

- Never overwrite earlier runs; every case is saved and skipped if already in the results file. Invalid runs are archived under `INVALID` names.
- Check the "Excitation signal length" line in a log and that the energy decays to -40 dB before trusting a result.
- Camera frame: x right as seen from the lens end (the +x face carries the antenna and button), y up with the camera top at 0, z toward the lens with the camera front at 0.

## Third-party material and licence

- Antenna position and size come from the public FCC filing for FCC ID **CNF-CPSS1** (SAR test report and antenna drawing). The filing's images are **not** included in this repository; see `docs/EVIDENCE.md` for what each one showed and fetch them from the FCC database if you want to check.
- **AI assistance:** the simulation scripts, analysis and documentation in this repository were developed with Claude Code (Anthropic's AI coding assistant), working under the author's direction. The measurements, photos, physical builds and design decisions are the author's. Check anything you rely on.
- This is an independent personal project. It is not affiliated with or endorsed by GoPro.
- openEMS is GPL-3.0 and is used here as an external tool.
- **Licence: [CERN-OHL-S-2.0](LICENSE)** (CERN Open Hardware Licence v2, strongly reciprocal), covering the design files, documentation and scripts. Third-party material above keeps its own terms.
- Copyright (c) 2026 Vincent Santosa.
