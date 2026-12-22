# GoPro Viewer for Windows

Live preview from a GoPro HERO13 Black over its **2.4 GHz** Wi-Fi, for testing the patch coupler in this repo. It is a Windows port of the Android app: it wakes the camera's Wi-Fi over Bluetooth LE, joins it, starts the preview and keeps it alive, and shows the video with Wi-Fi signal stats. Share its window in a video call (Share > Window).

> **Status: tested with a real HERO13 Black** (BLE wake, Wi-Fi join, live preview, including through the underwater coupler in a pool). **Not yet tested on the camera: the Record button (v0.2.0).** The PC-side copy was checked against a local test stream; the camera's shutter command and the preview staying up while the camera records are unverified. The logic is also covered by unit tests and a fake-camera test (`tests/`). If the camera has been idle for a while, the first connection is stuttery and unstable for about 1.5 minutes; it settles on its own, or press Reconnect.

## What you need
- Windows 10/11, **64-bit VLC** installed (https://www.videolan.org), Bluetooth LE, a 2.4 GHz-capable Wi-Fi adapter.
- **A second connection for internet (video calls).** While the PC is on the camera's Wi-Fi, that Wi-Fi has no internet, so a video call needs another route: Ethernet (USB-Ethernet dongle if the PC has no port), phone USB tethering, or a second USB Wi-Fi adapter. One Wi-Fi radio cannot be on two networks.
- If a VPN client is installed, check that it does not capture traffic for `10.5.5.9` (the camera).

## Run it
Either use the built `GoProViewer.exe` (from the repo's GitHub Releases, or build it yourself), or from source:
```
cd tools\windows-viewer
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
```
Build the exe: `powershell -ExecutionPolicy Bypass -File build_exe.ps1` (add `-BundleVlc` to embed VLC; the exe is then about 150 MB larger). Run the tests: `.venv\Scripts\python -m pytest tests` (`pip install -r requirements-dev.txt` first).

## First run
1. Wake the camera. For a first pairing open **Connections > Connect Device > GoPro App** on it.
2. Press **Connect**. The app finds the camera over Bluetooth (Windows may ask to pair), reads the camera's Wi-Fi name and password, turns its access point on, joins it with a temporary Wi-Fi profile (never auto-joined, so your normal Wi-Fi stays the default) and starts the stream.
3. **Allow the firewall prompt** (UDP, including on public networks). Without it no video arrives and the app reports "No video for 20 s".
4. Later runs reuse the saved name and password. If you prefer to join the camera's Wi-Fi yourself, tick **I join the camera's Wi-Fi myself** in Settings.

## Buttons
| Button | What it does |
|---|---|
| Connect / Disconnect | Starts or stops the whole sequence |
| Reconnect | Full stop and start |
| Snapshot | Saves the current frame (as flipped on screen) to `Pictures\GoProViewer` |
| **Record (R)** | Starts or stops recording, see below. Enabled once the picture is live |
| Flip horizontal / Flip vertical | Mirror or turn the picture upside down. View only: the stream is not changed. Remembered between runs |
| Clean view (F) | Hides buttons and stats, for sharing the window |
| Settings, Export log, Signal plot | As named. **M** puts a mark in the log and plot |

## Recording
One press of **Record** (or **R**) does two things:
1. **Camera SD card:** sends the Open GoPro shutter command (`/gopro/camera/shutter/start`), so the camera records full-quality video to its own card. This is the recording to rely on.
2. **PC copy:** saves the incoming preview stream, unchanged, to `%USERPROFILE%\Videos\GoProViewer\rec_YYYYMMDD_HHMMSS.ts`. It is preview quality, and it has gaps wherever the Wi-Fi link dropped. If the viewer reconnects while recording, a new file `..._part2.ts` starts. The `.ts` plays in VLC; to get an MP4 without re-encoding: `ffmpeg -i rec_X.ts -c copy rec_X.mp4`.

The footer shows `REC mm:ss  PC file on  camera SD on` in red. The camera part is read back from the camera's own status every 10 s, so if the camera did not really start (for example it is not in a video mode, or the card is full) it shows **camera SD OFF** with a reason instead of pretending.
- Starting or stopping the PC copy restarts playback, so expect a 1 to 2 s glitch in the picture each time.
- The camera keeps recording to its card if the link drops. When you press Disconnect or close the app while it is recording, the app asks whether to stop the camera as well.
- Not verified on the real camera: that the HERO13 keeps the preview stream running while it records.

## Sharing the window
- **Share the window:** in your video-call app choose Share > Window > GoPro Viewer. Press **F** (Clean view) first to hide the buttons and stats so only the video is shared. **F11** is full screen, **Esc** leaves either.
- **OBS (optional):** the stream is `udp://@:8554` (port in Settings). OBS Media Source can read it directly and expose it through OBS Virtual Camera.
- Video-call software adds roughly 1 to 3 s of delay on top of the viewer's own.

## Stats
Wi-Fi signal in dBm (native Windows WLAN API), link speed, band, frames per second and dropped frames, also written to the log every 5 s. Use these to compare antennas, for example the stock antenna against the patch coupler.

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| "No GoPro found over Bluetooth" | Camera asleep, or not in pairing mode for the first connection |
| "Could not join ..." | The camera's Wi-Fi was not on yet; press Reconnect. Check the 2.4 GHz band is selected on the camera |
| "Camera not responding" | PC is not on the camera's Wi-Fi, or a VPN captures 10.5.5.9 |
| "No video for 20 s" | Windows firewall blocked UDP, or another app is using port 8554 |
| Window shows nothing but status is Live | Try a higher network buffer (Settings) |

## Layout
`gopro_viewer/` holds `ble.py` (Open GoPro BLE), `camera.py` (HTTP), `wifi_win.py` (join and link stats), `controller.py` (state machine, keep-alive, watchdog), `player.py` (libVLC, including the PC-side recording), `app.py` (Qt window, flip and Record buttons). The camera protocol comes from the Open GoPro spec, via the Android app's verified byte sequences.

The Wi-Fi password is stored in plain text in `%APPDATA%\GoProViewer\settings.json`. Licence and AI credit: see the repo's main README.
