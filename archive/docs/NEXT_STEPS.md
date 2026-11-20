# Next steps

> **Update 2026-11-20:** the first pool test worked once the waterproof housing was taken off (no connection with it on). The housing is not needed underwater, so the housing-related decisions below (button, ribs, frame, 5 mm stand-off) are now mostly moot. Current open items: record link numbers (depth, RSSI or bitrate, cable), a range test, optionally simulate the bare camera and compare, check the tape seal after dives, the write-up. See [SESSION_2026-11-20.md](SESSION_2026-11-20.md). The older plan below is kept for the record.

Plan for the next session. **No solver run starts until the user says go.**

## 1. What the user is bringing

Detailed measurements and considerations on the camera, the housing and the FR4 sheet, to rethink where the patch goes. Use the sheet in section 4 below so nothing is missed.

## 2. Decisions to make first (before any new simulation)

1. **Where does the board sit on the housing's right side?** Given the button, the ribs and the raised frame, is there a flat area that overlaps the plate (7.3 to 20.3 mm below the camera top, depth unknown)? The simulation says coupling is not very sensitive to gap (0.6 dB per mm), so a slightly raised or tilted board may be acceptable, but water ingress is not.
2. **How to deal with the button using cling wrap only.** Options: place the board to clear it; build up a pad from folded wrap; let the board rest on the button.
3. **The FR4 sheet.** Map holes and milled channels; choose a board outline that avoids them if possible; decide on sealing (solder only seals plated holes and copper pads).
4. **Copper tape vs aluminium foil** for the patch, and how to make the wrap-around short and the feed line.
5. **What is above the surface** (cable length, antenna or router) and what cable is available for the SMA.

## 3. Plan once measurements are in

1. Update `docs/CONSTRAINTS_AND_CONSIDERATIONS.md` and the model parameters (housing wall, gap, ribs or frame, button, latch; plate depth if known).
2. Extend `build_model.py` only for what matters: for example a raised frame and button block, a tilt or a gap that varies across the board, or a ground with a slot; keep the switches backward compatible (campaign 1 must still reproduce).
3. Re-plan the campaign (`openems/refine2.py` has 12 cases as a starting point). Always: run one case first and read its log, check convergence, then batch. Mind the time: about 3 minutes per case; there is no solver budget left from the original brief, so agree one.
4. Fix the weaknesses noted in the session log: raise the step cap for cases that stop at -32 to -38 dB, and check one case with a finer mesh.
5. Produce the final deliverables (see section 5).

## 4. Measurement sheet (fill in; photos with a ruler or a card for scale help)

**Camera**

| Item | Value |
|---|---|
| Outer W x H x D (mm), measured | |
| Wall thickness of the right side (inner to outer) | |
| Lens position (centre from top edge, from right edge) | |

**Housing (right side, measured from the housing's outer edges)**

| Item | Value |
|---|---|
| Distance from the housing top outer edge to the camera top (top wall plus gap) | |
| Right side: housing wall thickness and gap to the camera body | |
| Button centre: distance behind the housing front edge, below the housing top edge | |
| Button: clear shell width x height, black cap width x height, protrusion | |
| Raised frame around the button: width, height above the side surface | |
| Ribs: positions, heights | |
| Largest flat (or flattest) area on the right side: outline and flatness | |
| Latch: position, whether it is flush with the right side, thickness | |
| Anything else on the right side (panels, seams, steps) with position and height | |
| Distance from the housing's bottom and front edges to the useful flat area | |

**Antenna**

| Item | Value |
|---|---|
| Depth position of the plate (distance from the front or rear of the camera), from the SAR report's other views or the FCC photos | |
| Which end of the plate has the feed contact | |

**FR4 sheet**

| Item | Value |
|---|---|
| Sheet size (mm) and thickness | |
| Photo of the copper side: where the milled channels run, widths | |
| Hole map: positions and sizes of every milled and through-hole drill hole; which have plated barrels or copper pads | |
| Continuity: is the copper area you want to use one connected piece? (multimeter) | |
| Largest hole-free, channel-free area (mm) | |
| Edge quality and what you will cut with | |

**Other**

| Item | Value |
|---|---|
| SMA connector model (edge-mount): board thickness it fits, leg arrangement | |
| Cable and what is above the surface | |
| Copper tape: width, conductive adhesive or not | |
| Aluminium foil thickness | |
| How you plan to seal the perimeter | |

## 5. Outline of the final detailed report

1. Purpose, the question the report answers, and a one-page summary: recommended placement, patch dimensions, build steps, expected relative performance, main risks.
2. The camera: geometry, antenna (FCC and SAR evidence), uncertainty.
3. The housing: geometry measured, the button, ribs and frame, latch; the coupling gap that results.
4. The materials and parts: FR4 sheet (condition, holes, channels, continuity), copper tape, aluminium foil, solder, SMA, cling wrap, straps.
5. Physical constraints: no drilling, cutting only, edge SMA, cling wrap only, salvaged board. For each: consequence for the design and the chosen workaround.
6. Simulation method: model, materials, ports, mesh, convergence, validation; what is and is not modelled.
7. Results: placement, patch length and feed, sensitivities (water film, gap, offsets, tilt), with plots and tables; each with a confidence note.
8. Placement recommendation: stencil dimensions, position on the housing with measurements, trim procedure.
9. Build instructions: cutting, short, feed, SMA, sealing, mounting, testing.
10. Verification plan: bench checks (continuity, S11 with a NanoVNA if available) and the pool RSSI comparison, with expected outcomes.
11. Risks and open items, ranked by their effect in dB.
12. Appendix: full results tables, file list, how to rerun everything.

## 6. Housekeeping done at the end of session 1

- `README.md`, this folder (`docs/`), `requirements.txt` and `openems/summarise_results.py` added.
- Old dashboard stopped; restart with the settings in the openEMS brief ("Update 2").
- Memory file updated with the state and the user's constraints.
