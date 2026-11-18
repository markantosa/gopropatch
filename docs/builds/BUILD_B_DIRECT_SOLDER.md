# Build B: direct solder

Status: first sample built. The coax centre conductor and shield are soldered directly to the board. Connectivity checked OK. No RF measurement yet. Photos: to be added in `docs/img/builds/b_*`.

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

## Open points
- Waterproofing the joint (it must stay dry; a water film costs 9 to 26 dB in the gap).
- Which coax and how much stripped length was used: add here.
