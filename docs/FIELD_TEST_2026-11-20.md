# Field test: pool, 2026-11-20

First test of the built coupler in water. Result: **with the waterproof housing on there was no connection; with the housing off the coupler gave a working 1.5 m underwater link, streaming live video. Without the coupler, the camera lost the link 1 cm below the surface.**

These are functional results from one session. No S11 measurement, no range sweep and no repeat runs.

## Setup

| Item | Value |
|---|---|
| Camera | GoPro Hero 13 Black, **no housing** (the camera is waterproof by itself) |
| Coupler | [Build B](builds/BUILD_B_DIRECT_SOLDER.md): 14 x 20 mm shorted patch on salvaged FR4, coax soldered directly to the board, 3D-printed holder, putty at the holder and cable exit |
| Waterproofing | Coupler wrapped in **5 layers of PTFE (plumber's) tape**; the whole assembly held on the camera's right wall with **2 layers of duct tape** |
| Cable | **RG316, 2 m**, patch to an SMA board at the surface |
| Surface antenna | External Wi-Fi antenna on the SMA end, **about 30 cm from the laptop** |
| Camera depth | **1.5 m** (pole mount, lens horizontal, coupler on the right wall, the wall with the antenna) |
| Receiver | Windows laptop running the viewer in [tools/windows-viewer/](../tools/windows-viewer/README.md) (BLE wake, Wi-Fi join, preview stream) |

## Results

| Configuration | Result |
|---|---|
| Waterproof housing on, coupler on the housing | No connection |
| **Housing off, coupler on the camera wall, camera at 1.5 m** | **Connected, live preview, 25 to 34 fps once settled** |
| Housing off, no coupler | Signal lost at **1 cm** below the surface |

Link statistics from the viewer log for the working case ([raw log](../data/field_tests/2026-11-20_bare_camera_pool_viewer_log.txt), 60 s):

| Time into log | RSSI | PHY rate (rx) | Frames | Dropped |
|---|---|---|---|---|
| 0 to 40 s | -49 dBm | 19 to 36 Mbps, dips to 2 Mbps | 15 to 32 fps | 5 to 15 per 5 s |
| 40 to 60 s | -49, then -59 dBm | 85, then 143.4 Mbps | 26 to 34 fps | 0 in the last 15 s |

The first 40 s were unstable and the last 20 s were clean. The log does not say why (nothing was changed on purpose), so treat the steady figure with caution: one minute is not a soak test. RSSI is what the laptop sees from the camera's access point through the whole chain (coupler, 2 m RG316, surface antenna), and it was read at the laptop, not at the camera.

Photos: [docs/img/builds/](img/builds/) files `v3_*`. The viewer snapshots (`v3_stream_snapshot_*.png`) are frames received underwater.

## What it means

1. **The coupler works.** Water alone kills the link within 1 cm; with the coupler it holds at 1.5 m.
2. **The housing is not needed.** The Hero 13 is waterproof on its own, and the housing blocked the link. The simulation modelled the coupler on the housing wall, about 5 mm from the antenna; the simulated cost of a gap is about 1.2 dB/mm (roughly 6 dB for the housing). The real loss was larger, and the cause is not established.
3. **The simulation is consistent with this result but not validated by it.** The bare-camera case has not been simulated, and the tape stack (5 PTFE + 2 duct tape layers, thickness not measured) differs from the 1 mm of cling film the model used.
4. **No water ingress was checked** after the dive. The seal (putty, PTFE tape, duct tape) held long enough for one test.

## Not recorded

- Tape thickness between the patch and the camera wall.
- Whether the same link works at greater depth, or with a longer cable or a different surface antenna distance.
- RSSI and throughput with the surface antenna removed (coupler only).
- Repeat runs.

## Suggested next steps

1. Depth and range test: find the depth where the link drops, and with the surface antenna moved away from the laptop.
2. Check the seal and the joint after each dive.
3. Optional: simulate the bare camera and compare the predicted gain with this result.
4. Optional: find the antenna plate's depth position with a hot-spot search now that there is a signal to measure.
