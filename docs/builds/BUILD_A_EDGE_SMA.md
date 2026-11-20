# Build A: edge-launch SMA

Status: **built once** (first prototype: bare FR4 board, edge-launch SMA soldered to the patch, cling wrap against the housing) and bucket-tested with the camera in its housing; 2.4 GHz passed through filtered tap water at 5 cm depth. Superseded by [Build B](BUILD_B_DIRECT_SOLDER.md): the board did not lie flat on the camera's curves, and the SMA-to-SMA cable needed for this build was not available. Photos: report Figs 6 and 7 (`report/`).

## Parts
- FR4 board 21 x 26 mm, 1.6 mm, copper ground on one side, cut from an area with no holes and no milled channels (check with a multimeter that the copper is one connected piece).
- Copper tape (conductive adhesive) for the patch and short.
- Edge-launch SMA connector, plus an SMA cable.
- Cling film for the 1 mm gap to the housing.

## Patch and short
Same as the main design (see `stencil/patch_stencil_v2.pdf`, print at 100%):
1. Wrap one uncut piece of copper tape around the board's rear edge, onto both faces. The wrap is the short and must be continuous over the full 20 mm of the patch.
2. On the signal side, trim to a 15 x 20 mm patch (short edge on the board edge) plus a 3 mm feed strip, centred 4 mm from the short edge, running to the board's top edge.
3. Leave at least 1 to 2 mm clear between the strip and any grounded tape. Check with a multimeter: patch to ground about 0 ohm, feed strip to ground open.
4. Trim the front edge from 15 mm toward 14 mm in 0.25 to 0.5 mm steps.

## Connector
1. Clamp the SMA on the top edge of the board with its centre pin on the end of the feed strip.
2. Solder the centre pin to the strip and the bottom ground legs to the copper underside.
3. Re-check strip to ground (open) and patch to ground (short) before connecting a cable.

## Open points
- The connector adds height and mass on the housing side: check it clears the housing and the button frame.
- Sealing the connector against water has not been worked out.
