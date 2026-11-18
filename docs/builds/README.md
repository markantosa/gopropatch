# Two ways to connect the coax

Both builds use the **same patch, board and placement** (14 x 20 mm patch, 21 x 26 mm FR4 board, 3 mm feed strip 4 mm from the short edge, see the [main README](../../README.md)). Only the way the coax meets the board differs. The simulation models the feed as an ideal 50 ohm port, so it does not distinguish the two.

| | Build A: edge-launch SMA | Build B: direct solder |
|---|---|---|
| Coax to board | SMA edge-launch connector clamped on the board's top edge, cable plugs in | Stripped coax: centre conductor soldered to the feed strip, shield soldered to the ground copper |
| Detachable | Yes | No |
| Extra parts | Edge-launch SMA, SMA cable | Coax only |
| Main risk | Connector bulk and height on the housing side; needs a clean straight edge | Heat damage to the board; a weak joint at the cable; water ingress at the joint |
| Status | Design only, not built | **Built** (first sample); signal and shield soldered, connectivity OK |
| Guide | [BUILD_A_EDGE_SMA.md](BUILD_A_EDGE_SMA.md) | [BUILD_B_DIRECT_SOLDER.md](BUILD_B_DIRECT_SOLDER.md) |

No RF measurements have been taken on either build yet.
