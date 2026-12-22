# Underwater Wi-Fi patch coupler for a GoPro Hero 13 Black

A small shorted patch antenna taped onto a GoPro's side wall, wired to a coax cable, that carries the camera's 2.4 GHz Wi-Fi up to the surface. Without it, the camera's Wi-Fi dies within 1 cm of the water surface.

**Tested result (pool, 2026-11-20):** camera at 1.5 m depth, coupler on the bare camera, 2 m RG316 cable to an external Wi-Fi antenna 30 cm from the laptop: live video preview at 25 to 34 fps, RSSI -49 to -59 dBm. Same camera without the coupler: signal lost at 1 cm depth. With the waterproof housing on: no connection. Full details: [docs/FIELD_TEST_2026-11-20.md](docs/FIELD_TEST_2026-11-20.md).

| Bare camera on a pole, coupler taped to its right wall | Live preview received underwater |
|---|---|
| ![Bare camera](docs/img/builds/v3_bare_camera_pole_side_view.jpg) | ![Stream snapshot](docs/img/builds/v3_stream_snapshot_1.png) |

Status: one working prototype, one test session, functional (pass/fail) results only. No S11, no range sweep, no repeat runs.

## How it works

Water absorbs about 2 to 3 dB per centimetre at 2.4 GHz, so the camera's own antenna cannot reach the surface. The camera's Wi-Fi antenna is a 12 x 13 mm metal plate inside its right wall (FCC ID CNF-CPSS1). A quarter-wave shorted patch pressed against that wall couples to it in the near field and feeds a coax cable. The water never sits between the two antennas, only the camera wall and a few layers of tape.

![Patch explainer](docs/img/patch_explainer.png)

## Build it

You need: FR4 board (21 x 26 mm piece, one copper side, no holes or milled channels), copper tape with conductive adhesive, thin coax (RG316 used), solder, PTFE tape, duct tape, putty. The stencil is [stencil/patch_stencil_v2.pdf](stencil/patch_stencil_v2.pdf): print at 100% and check the 50 mm bar.

| Dimension | Value |
|---|---|
| Patch | 14 x 20 mm copper foil (cut 15 mm long, trim toward 14 in 0.25 to 0.5 mm steps) |
| Short | One piece of copper tape wrapped around the rear board edge, continuous over the full 20 mm width |
| Feed | 3 mm strip, 4 mm from the short edge, to the board's top edge |
| Orientation | Copper ground faces the water, patch on the face toward the camera wall |
| Position | On the camera's right wall (the wall with the antenna), 7.3 to 20.3 mm below the camera top; start about 4 mm toward the lens from the plate centre |

![Full cable: surface SMA end (left), subsea patch end (right)](docs/img/builds/v2_full_cable.jpg)

| Subsea end: patch in a 3D-printed holder | Surface end: SMA board with an external Wi-Fi antenna |
|---|---|
| ![Patch end](docs/img/builds/v2_patch_end_closed.jpg) | ![SMA end with antenna](docs/img/builds/v2_sma_end_with_antenna.jpg) |

Two ways to connect the coax: [Build A](docs/builds/BUILD_A_EDGE_SMA.md) (edge-launch SMA; first prototype, bucket-tested, superseded) and [Build B](docs/builds/BUILD_B_DIRECT_SOLDER.md) (coax soldered directly, **built and tested**, with the lessons learned). Check with a multimeter: patch to ground about 0 ohm, feed to ground open.

Waterproofing used in the test: putty at the cable exit, 5 layers of PTFE tape around the coupler, 2 layers of duct tape holding it on the camera. The camera needs no housing. Keep the gap between patch and camera dry: the simulation says a 0.5 mm water film costs about 9 dB.

To view the stream on a laptop: [tools/windows-viewer/](tools/windows-viewer/README.md) (BLE wake, Wi-Fi join, live preview, flip, record). The Android app has the same functions. Both can start/stop recording on the camera's SD card and keep a copy of the stream; the Record button is new (December 2026) and **not yet tested on the camera**.

## What the simulation says

The study was done in openEMS (FDTD) before building. It modelled the coupler on the camera **inside its housing**, which turned out not to work in practice, so treat absolute numbers as untested. The trends are the useful part. 31 cases on a model of the measured housing:

| Variable | Effect on S21 (relative) |
|---|---|
| Water film in the gap | 0.5 mm costs 8.8 dB, 2 mm costs 25.7 dB. Sealing matters more than any dimension |
| Patch length | Sharp peak at 14.0 to 14.1 mm; about 3 dB lost per mm either way |
| Position along the plate | About 3 mm tolerance for 1 to 2 dB |
| Gap to the camera | About 1.2 dB per mm |
| Feed position (3 to 5 mm) | Within 0.5 dB |

![S21 against each parameter](docs/img/results_sweeps.png)

![Near field, dry versus a 0.5 mm water film](docs/img/near_field_dry_vs_wet.png)

*|E| at 2.437 GHz in dB below the dry maximum. Top: dry gap. Bottom: 0.5 mm water film.*

The model put the patch about 5 mm from the antenna (housing wall plus air gap) and used 1 mm of cling film. The real test had no housing and a different tape stack, and the bare-camera case has not been simulated. How the model was built and checked: [docs/CASE_MODEL_V2.md](docs/CASE_MODEL_V2.md), [docs/SESSION_2026-11-11.md](docs/SESSION_2026-11-11.md), [docs/EVIDENCE.md](docs/EVIDENCE.md).

## Repository layout

```
stencil/          patch_stencil_v2.pdf, the 1:1 printable build stencil
docs/             field test, builds (A and B), simulation model, results table, evidence map, images
openems/          simulation code (see below)
data/             results_case2.csv (31 cases), campaign summaries, field_tests/ (viewer log)
touchstone/       one .s2p per simulated case
logs/             solver logs
plots/            result and model figures
tools/windows-viewer/   live-preview app for the camera (Python, Qt, VLC)
report/           make_report.py builds the Word report from archive/reports/ (output .docx/.pdf not tracked: embeds FCC images)
gopro case measurements/   the author's photos of the housing
archive/          superseded or invalid material, kept for the record (see archive/README.md)
```

| Doc | Content |
|---|---|
| [docs/FIELD_TEST_2026-11-20.md](docs/FIELD_TEST_2026-11-20.md) | The pool test: setup, results, what is not known |
| [docs/builds/](docs/builds/README.md) | Build A and Build B instructions and photos |
| [docs/CASE_MODEL_V2.md](docs/CASE_MODEL_V2.md) | The simulation model, with sources and confidence per parameter |
| [docs/SESSION_2026-11-11.md](docs/SESSION_2026-11-11.md) | Simulation campaign, recommended design, mistakes and fixes |
| [docs/RESULTS_CASE2.md](docs/RESULTS_CASE2.md) | Table of all 31 simulated cases |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Every photo and FCC image: what it shows and what was taken from it |

## Running the simulation

Tested on Windows 11 with openEMS 0.37.0 and Python 3.13 (the openEMS wheels exist only for 3.13 and 3.14).

1. Download openEMS v0.37.0 from the [openEMS-Project releases](https://github.com/thliebig/openEMS-Project) and unzip it.
2. Create a Python 3.13 virtual environment, install the wheels (`pip install --no-index --find-links <openEMS>\python openEMS`), then `pip install -r requirements.txt`.
3. Point the scripts at your install:
   ```
   set OPENEMS_HOME=C:\path\to\openEMS      (folder containing openEMS.exe)
   set SOLVER_TMP=C:\path\to\scratch        (field dumps; keep outside the repo)
   ```
4. One case (about 3 minutes), then the whole campaign (about 80 minutes, resumable):
   ```
   python openems\run_case.py case=2 L=14 dx=4
   python -u openems\campaign2.py --max-min 120
   ```

| Script | Purpose |
|---|---|
| `config.py` | Paths, frequency, materials, measured housing parameters |
| `build_case_v2.py` | The model: geometry, mesh, ports (stops if a metal plane is off a mesh line) |
| `run_case.py` | Runs one case, writes a `.s2p` and a results row |
| `campaign2.py` | Staged, resumable campaign driver |
| `field_dump.py`, `plot_fields.py` | Near-field dump and heatmaps |
| `make_stencil_v2.py` | Writes the stencil PDF from the best case |
| `render_case_v2.py`, `plot_case2_*.py`, `summarise_results.py`, `draw_patch_explainer.py`, `dashboard.py` | Figures, tables, live progress page |

Before trusting any run, check the "Excitation signal length" line in its log and that the energy decays to -40 dB. Two early invalid runs (sliver mesh cells, dropped ground plane) are in `archive/invalid/`.

## Limitations

- One prototype, one session, no repeats. The link statistics come from the viewer's overlay, read at the laptop.
- The simulation is relative (trends, not link budgets): the camera's electronics are one block of perfect conductor, the antenna a flat plate, and its depth inside the camera is not in any public document.
- The bare-camera configuration that works was not simulated, and the tape thickness was not measured.
- Seal durability, joint strain relief and deeper or longer links are untested.
- Not modelled: the salvaged board's holes and interrupted ground, a tilted board, the cable and the pool.

## Third-party material and licence

- Antenna position and size come from the public FCC filing for FCC ID **CNF-CPSS1**. The filing's images are not in this repository; `docs/EVIDENCE.md` says what each showed.
- **AI assistance:** the simulation scripts, analysis and documentation were developed with Claude Code (Anthropic's AI coding assistant) under the author's direction. The measurements, photos, builds, pool test and design decisions are the author's. Check anything you rely on.
- Independent personal project, not affiliated with or endorsed by GoPro. openEMS is GPL-3.0 and is used as an external tool.
- **Licence: [CERN-OHL-S-2.0](LICENSE)** for the design files, documentation and scripts.
- Copyright (c) 2026 Vincent Santosa.
