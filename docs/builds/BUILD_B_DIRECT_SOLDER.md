# Build B: direct solder

Status: first sample built and **pool-tested on 2026-11-20**. The coax centre conductor and shield are soldered directly to the board. Connectivity checked OK. Functional result: **no connection with the waterproof housing on; working link and live preview with the housing off** (coupler on the bare camera's wall). No S11 or RSSI measurement yet. Details: [FIELD_TEST_2026-11-20.md](../FIELD_TEST_2026-11-20.md). Photos of the v2 build: see below.

## What was done
1. Patch, short and feed strip made as in [Build A](BUILD_A_EDGE_SMA.md), with the SMA replaced by the coax itself.
2. Coax stripped; the **centre conductor soldered to the end of the feed strip**, the **shield soldered to the ground copper** on the back of the board.

## What went wrong
- The solder blob on the shield joint, once cooled, **tore the back copper slightly** (the FR4 copper is a salvaged milled board with thin, weakened copper). Connectivity still reads OK.

## Lessons / suggestions for the next sample (not yet tested)
- Use less solder and tin the braid first, so the joint is thin and flat rather than a blob.
- Solder the shield to a wider area of copper tape (conductive adhesive) laid over the copper instead of directly to the weakened copper, so a tear does not break the path.
- Add strain relief on the coax a few mm back from the joint, so cable pulls do not load the solder joints.
- Keep the stripped length short: the exposed centre conductor is part of the feed.
- Re-check ground continuity (shield to patch short) and strip to ground (open) after the joint cools and again after handling.

## Waterproofing and mounting used in the pool test
1. Printed holder on the board, putty at the holder and the cable exit.
2. The coupler **wrapped in 5 layers of PTFE (plumber's) tape**.
3. The whole assembly **held on the camera's right wall with 2 layers of duct tape**, camera without its housing.
4. Cable: **RG316, 2 m**, to an SMA board at the surface.

Outcome: the link worked at 1.5 m depth ([field test](../FIELD_TEST_2026-11-20.md)). Water ingress under the tape was not checked; check after each dive.

## Open points
- Waterproofing the joint (it must stay dry; a water film costs 9 to 26 dB in the gap). The PTFE + duct tape seal worked for one test; long-term seal untested.
- Stripped length of the coax at the joint was not recorded (coax is RG316).

## Photos (v2)

The v2 build is this Build B sample, mounted on the housing in a printed holder and sealed with putty. The other end of the cable ends on an SMA board in its own printed case, so it can be connected to a radio or antenna.

![Mounted on the housing](../img/builds/v2_mounted_oblique.jpg)
![Mounted, close-up](../img/builds/v2_mounted_closeup.jpg)
![Mounted, lens side](../img/builds/v2_mounted_lens_side.jpg)
![Fit check along the housing edge](../img/builds/v2_fit_check_edge_view.jpg)
![Whole assembly, SMA end and patch end](../img/builds/v2_full_cable.jpg)
![Patch end, cap off](../img/builds/v2_patch_end_open.jpg)
![Patch end, closed](../img/builds/v2_patch_end_closed.jpg)
![SMA end, open](../img/builds/v2_sma_end_open.jpg)
![SMA end with an external antenna attached](../img/builds/v2_sma_end_with_antenna.jpg)

## Photos (pool test, bare camera)

![Bare camera on the pole](../img/builds/v3_bare_camera_pole_side_view.jpg)
![Front view](../img/builds/v3_bare_camera_front_lens.jpg)
![Coupler close-up](../img/builds/v3_bare_camera_coupler_closeup_a.jpg)
