# Constraints and considerations

> **Update 2026-11-20:** with the waterproof housing on, the first pool test gave **no connection**; with the housing off (coupler on the camera's own wall, PTFE tape + duct tape for sealing) it **works**. The Hero 13 is waterproof by itself, so sections 2 (housing geometry: button, frame, ribs, latch) and the housing-based gap figures describe a configuration that is no longer used underwater. Sections 1, 3 (trends), 4 and 5 still apply; the real gap is now tape, not 5 mm of housing. See [SESSION_2026-11-20.md](SESSION_2026-11-20.md).

Everything known so far that affects the design, grouped by topic. Each item says where it comes from (**user**, **FCC/SAR**, **simulation**, or **reasoning** = the assistant's engineering judgement, not measured or simulated) and whether it is **open**. The user is preparing detailed measurements; update this file when they arrive.

## 1. The camera and its antenna

| Fact | Source | Notes |
|---|---|---|
| Camera outer size about 71.8 x 50.8 x 33.6 mm (W x H x D) | user | Model uses 71 x 50 x 34 |
| FCC ID **CNF-CPSS1**, filing model "CPSS1", camera with Bluetooth and Wi-Fi | FCC | HERO13 link comes from a third-party teardown; confirm against the label |
| Antenna is a stamped sheet-metal plate, **11.98 x 13.00 mm**, 0.30 mm sheet, 0.13 mm adhesive, 1.2 mm heat-stake hole, contact area 3.0 x 2.7 mm hatched in the drawing | FCC drawing | Notched outline; modelled as a plain 12 x 13 mm plate |
| Plate lies in the **right wall plane**, **2.1 mm** in from the right outer edge | SAR report picture 11.1 (back view) | Back view shows it edge-on |
| Distances: 7.3 mm to the top end, 30.8 mm to the bottom end, 68.3 mm to the left side | SAR report | 50.8 - 7.3 - 30.8 = 12.7 mm, matching the 13 mm plate height |
| So the plate spans about **7.3 to 20.3 mm below the camera top** (centre about 13.8 mm) | derived | |
| **Depth (front to back) position unknown** | open | Back view cannot show it. The photo suggests the contact end sits on the main board and the plate rises 12 mm from it. Ask for the SAR report's other views, or scan it in the simulation (campaign 2 does -11, -17, -23 mm), or find it by signal strength in the pool |
| The FCC exhibits could not be fetched by the assistant (403) | tooling | The user opened them in a browser and supplied the images |

## 2. The housing (case) geometry

| Fact | Source | Notes |
|---|---|---|
| Housing outer size with case about 113 x 86 x 57 mm | user | Includes mounting fingers, thumbscrew, latch, lens dome; not just wall thickness |
| **Measured in session 2** (photos with caliper and ruler, see `CASE_MODEL_V2.md`): housing **82.1 x 63.5 x 45.3 mm**; sides **5.15 mm** each (wall plus air gap), 5.5 mm below the camera, black latch **about 7.2 mm** above the camera top (the earlier "10 mm" was not reproduced) | user photos | Wall and air-gap split unknown |
| Latch on the top rear, flush with the right side in the model | assumption | Photo: black latch at the top, not clearly flush; **open** |
| **Button on the antenna wall (+x face)**: clear frame about **15 x 14 mm**, black cap about 10.5 x 8 mm, protruding 3 to 4 mm; centre about **18.4 mm behind the camera front and 30.2 mm below the camera top** (photos). The user's "25 mm from the top" is to the frame's top edge from the clear case's top (about 30 mm from the latch end): **confirmed, consistent** (`CASE_MODEL_V2.md` section 6) | user photos and confirmation | +-2 mm |
| The antenna wall has a raised clear frame around the button; between the rear gasket band (z about -32 to -27) and the shoulder near the bezel (z about -7), above the button frame, there is a smooth window about 18 mm wide and 28 mm tall, which is where the board goes. Ribs seen in the photos are mostly camera features seen through the clear case (not verified by touch) | user photos | Needs a hand check |
| Housing is clear polycarbonate (model eps_r 2.9, tan d 0.01) | brief | Assumption |

## 3. The coupler and what the simulation says about it

| Finding | Source | Reliability |
|---|---|---|
| Side face couples 12.7 dB better than the front face | simulation | Robust |
| Water in the gap: **7 dB at 0.5 mm, 17.5 dB at 2 mm** | simulation | Robust; the dominant risk |
| Patch length: sharp peak at 13 mm (fit 13.3); about -6 dB per mm shorter, -2 dB per mm longer | simulation | Shape robust; exact value depends on the real board (FR4 spread, antenna) |
| Gap, patch to housing: about 0.6 dB per mm (0.5 to 4 mm) | simulation | Weak effect |
| Placement tolerance about 2 to 3 mm | simulation | **Not valid**: depended on the assumed strip antenna; redo with the plate |
| Feed position 4 to 6 mm equivalent | simulation | Within noise |
| Quarter-wave **shorted patch** (full-width short, a PIFA limiting case); L about 13 mm on 1.6 mm FR4 | design | Not a half-wave patch |

## 4. Build constraints (user)

1. **Only an edge-mount SMA connector.** No other connector or pigtail mentioned. **Open:** what cable runs up to the surface, and what is at the top (antenna or access point)?
2. **No drilling.** Only cutting. Consequences (reasoning): the feed must be an edge-launched line, the short must wrap around a board edge, and the short edge has to sit on a board edge (so the simulated 8.5 mm of board beyond the short does not exist).
3. **Cling wrap is the only coupler or spacer** between the patch board and the housing. Consequences (reasoning): cling wrap is about 10 to 15 micrometres per layer, so a 1 mm gap is roughly 70 to 100 layers; it is soft and wrinkles, and air between layers is fine electrically (the gap effect is weak) but wrinkles and edges are paths for water. The earlier advice "use a firm foam or silicone spacer for the 3.5 to 4 mm button" **conflicts with this constraint**. **Open:** how to deal with the protruding button using cling wrap only (options: put the board where it clears the button, fold the wrap into a pad, or accept a tilted board resting on the button).
4. **Perimeter seal not defined.** **Open.** The simulation shows even 0.5 mm of water costs 7 dB, so this matters more than any dimension.
5. **Materials at hand:** copper tape, aluminium foil, solder, straps.

## 5. The FR4 sheet (new, needs a decision)

The sheet is from a **failed milled single-layer PCB**: copper on one side, with milled isolation channels, **milled holes and some through-hole drill holes**. The plan was to cover the holes with solder.

| Consideration | Why it matters | Source |
|---|---|---|
| **The copper side may not be one continuous ground plane.** Milling isolation leaves islands and traces separated by channels (typically a few tenths of a mm wide) | The model has a solid 30 x 30 (now 22 x 30) copper ground. Islands that are not connected to the main ground do not act as ground. Test continuity with a multimeter across the intended area, and bridge channels with copper tape or solder | reasoning |
| **Bare holes connect the water side to the housing side** | Water can enter the gap through any hole that is not sealed, and 0.5 mm of water costs 7 dB. This is potentially worse than any geometry choice | reasoning plus simulation |
| **Solder only wets copper.** It will fill or cap a plated hole or a copper pad, but not a bare or milled hole in bare FR4 | The solder plan will seal only holes that have copper around them. Check each hole | reasoning (rethink this decision) |
| **Cutting-only option**: choose the board outline so it avoids every hole and every damaged area | Fits the "cutting only" constraint and removes the sealing problem for those holes | reasoning |
| If a hole must be inside the board: seal it from both sides with copper tape or kapton plus sealant, not just solder | Adhesive tape is not a reliable seal in water by itself | reasoning |
| Which side faces what: **copper faces the water** (ground), **bare FR4 faces the housing** with the foil patch on it | Matches the simulation layer order | simulation |
| FR4 thickness 1.6 mm (confirmed in the brief), permittivity 4.3 assumed | Real permittivity varies several percent: moves resonance by a few tenths of a mm of length | reasoning |
| Cutting FR4 leaves a rough edge and glass-fibre dust | The short edge must be clean and straight for the wrap-around tab; wear a mask; clean the edge | reasoning |
| Edge-mount SMA is made for a specific board thickness (usually 1.6 mm) | Check the connector's slot against the sheet, and check where the centre pin sits relative to the top surface | reasoning, open |

## 6. Copper tape and aluminium foil

| Consideration | Source |
|---|---|
| Aluminium foil cannot be soldered; copper tape can (with care). The centre pin of the SMA needs a soldered or clamped contact to the feed line | reasoning |
| Aluminium against copper in chlorinated pool water forms a galvanic couple; copper tape for the patch and wrap avoids it | reasoning |
| The simulation models foil and copper as PEC (skin depth about 2 micrometres, loss negligible). Adhesive layers and creases are not modelled | simulation |
| Wrap-around short needs full 20 mm contact between the tab and the copper underside; conductive adhesive tape preferred | reasoning |

## 7. Differences between the simulation and what will be built

| Simulated (campaign 1) | To be built |
|---|---|
| Discrete 50 ohm port at the feed point, 4 mm from the short, through the board | Edge-launch SMA on a 3 mm foil line, no through-board pin |
| Short in the board plane with 8.5 mm of board past it | Short edge flush with the board edge; foil wrapped around it |
| Solid 30 x 30 mm ground | A salvaged, possibly interrupted, cut-out copper area |
| Clean cling film, 0.5 to 4 mm, uniform | Many layers of wrap, irregular on a ribbed, stepped surface with a button |
| Strip antenna under the top face | Plate on the right wall, 7.3 to 20.3 mm below the top, unknown depth |

Campaign 2 covers the antenna, the short and the feed. It does **not** cover the interrupted ground, holes, the ribs and button, or a tilted board.

## 8. Not yet considered or not simulated

The top face (dropped by the brief); the coax and connector itself; hand and body effects; pool conditions (chlorine, temperature, bubbles); camera movement; the 5 GHz band (not relevant: router locked to channel 6); mechanical retention with straps under water; time to trim in the pool.
