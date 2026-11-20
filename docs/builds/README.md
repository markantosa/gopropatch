# Two ways to connect the coax

Both builds use the **same patch, board and placement** (14 x 20 mm patch, 21 x 26 mm FR4 board, 3 mm feed strip 4 mm from the short edge, see the [main README](../../README.md)). Only the way the coax meets the board differs. The simulation models the feed as an ideal 50 ohm port, so it does not distinguish the two.

| | Build A: edge-launch SMA | Build B: direct solder |
|---|---|---|
| Coax to board | SMA edge-launch connector clamped on the board's top edge, cable plugs in | Stripped coax: centre conductor soldered to the feed strip, shield soldered to the ground copper |
| Detachable | Yes | No |
| Extra parts | Edge-launch SMA, SMA cable | Coax only |
| Main risk | Connector bulk and height on the housing side; needs a clean straight edge | Heat damage to the board; a weak joint at the cable; water ingress at the joint |
| Status | Built once (bucket-tested, bare board); superseded by Build B | **Built** (first sample); **pool-tested 2026-11-20: works on the bare camera, no connection through the housing** |
| Guide | [BUILD_A_EDGE_SMA.md](BUILD_A_EDGE_SMA.md) | [BUILD_B_DIRECT_SOLDER.md](BUILD_B_DIRECT_SOLDER.md) |

No S11, RSSI or range measurements have been taken on either build yet. Build B has had one functional pool test (see [FIELD_TEST_2026-11-20.md](../FIELD_TEST_2026-11-20.md)): the link worked with the housing off and failed with it on.

## Build B photos (v2)

v2 is Build B ([guide](BUILD_B_DIRECT_SOLDER.md)): a 3D-printed holder carries the patch board on the housing, with one end of the coax on the patch and the other on an SMA board in its own printed case. The photos are in [docs/img/builds/](../img/builds/).

| | |
|---|---|
| ![Mounted on the housing, oblique](../img/builds/v2_mounted_oblique.jpg) | ![Mounted, close-up](../img/builds/v2_mounted_closeup.jpg) |
| Mounted on the housing, cable leaving the holder; grey putty seals the holder to the case and the cable exit | Close-up of the holder and putty |
| ![Mounted, lens side](../img/builds/v2_mounted_lens_side.jpg) | ![Fit check, edge view](../img/builds/v2_fit_check_edge_view.jpg) |
| Same, seen from the lens side | Fit check along the housing edge; the board's copper shows in the holder slot |
| ![Full cable](../img/builds/v2_full_cable.jpg) | ![Patch end, closed](../img/builds/v2_patch_end_closed.jpg) |
| Whole assembly: SMA end (left), patch end (right) | Patch end, closed |
| ![Patch end, open](../img/builds/v2_patch_end_open.jpg) | ![SMA end, open](../img/builds/v2_sma_end_open.jpg) |
| Patch end with the cap off, coax joint visible | SMA end open: SMA edge connector and the coax soldered to its board |
| ![SMA end with antenna](../img/builds/v2_sma_end_with_antenna.jpg) | |
| SMA end with an external Wi-Fi antenna attached | |

## Build B in the pool (v3 photos, 2026-11-20)

Coupler wrapped in PTFE (plumber's) tape, duct-taped onto the **bare** camera's right wall (no housing), cable up to the surface.

| | |
|---|---|
| ![Side view](../img/builds/v3_bare_camera_pole_side_view.jpg) | ![Above the pool](../img/builds/v3_bare_camera_pole_above_pool.jpg) |
| Camera on the pole, coupler taped to its right wall | Same, other side |
| ![Front](../img/builds/v3_bare_camera_front_lens.jpg) | ![Close-up](../img/builds/v3_bare_camera_coupler_closeup_a.jpg) |
| Front view, live image on the camera screen | Holder, putty seal and cable exit under the tape |
| ![Close-up b](../img/builds/v3_bare_camera_coupler_closeup_b.jpg) | ![Snapshot](../img/builds/v3_stream_snapshot_2.png) |
| Close-up from the other angle | Preview frame received by the Windows viewer underwater |
