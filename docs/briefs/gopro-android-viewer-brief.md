# Brief: Android app for live GoPro HERO13 preview over 2.4 GHz Wi-Fi

## 1. Background

We're using a GoPro HERO13 Black with a custom-designed 2.4 GHz antenna (already simulated and fabricated). We need a live video preview from the camera on an Android phone at the site.

The official GoPro Quik app only shows the live preview when the camera's Wi-Fi is on 5 GHz. Our antenna is built for 2.4 GHz, so we can't use Quik. The camera itself streams fine on 2.4 GHz; the limit is in the Quik app. We need our own app that talks to the camera directly using GoPro's public **Open GoPro** API.

A working proof of concept exists as a Python script (`gopro_live.py`). It starts the camera's preview over HTTP, receives the UDP video, and displays it. The Android app should do the same job natively, with no laptop.

## 2. Goal

A sideloadable Android APK that:

1. Connects to the GoPro's own Wi-Fi access point (2.4 GHz).
2. Starts the camera's live preview stream.
3. Shows it full screen with low delay (target under 1 second).
4. Keeps it running unattended for hours, recovering automatically from drops.

### Out of scope for v1

- Restreaming to the internet (YouTube, RTMP, a website). Possible later; see section 11.
- Camera control beyond starting and stopping the preview (no changing modes, no recording control).
- iOS.
- Play Store publishing. The APK is sideloaded.

## 3. How the camera stream works

All of this is in the Open GoPro documentation: https://gopro.github.io/OpenGoPro/ (see the HTTP spec and the "Preview Stream" section). **Check the endpoints against the current spec and on real hardware before building on them.**

- When a phone joins the camera's Wi-Fi access point, the camera is at **`10.5.5.9`**, and its HTTP API is on **port `8080`**.
- Plain **HTTP GET** requests control the camera. No authentication is needed on the camera's own access point.
- Starting the preview makes the camera push video to **the IP address that sent the request**, as **UDP** packets on **port `8554`** by default.
- The video is an **MPEG-TS stream containing H.264**, at preview resolution (roughly 480p–720p, not full 5.3K).

### Endpoints we need

| Purpose | Request | Notes |
|---|---|---|
| Start preview | `GET http://10.5.5.9:8080/gopro/camera/stream/start` | Optional `?port=NNNN` to change the UDP port. Returns 200 on success. |
| Stop preview | `GET http://10.5.5.9:8080/gopro/camera/stream/stop` | Call before every start to clear a stale session. |
| Keep alive | `GET http://10.5.5.9:8080/gopro/camera/keep_alive` | Send every ~3 s or the camera may go idle. |
| Camera state | `GET http://10.5.5.9:8080/gopro/camera/state` | JSON. Useful as a "is the camera there?" health check. |

### Quick manual test (do this on day 1)

1. Phone joins the GoPro's Wi-Fi.
2. In Chrome on the phone, open `http://10.5.5.9:8080/gopro/camera/stream/start`.
3. In VLC for Android: Open Network Stream → `udp://@:8554`.

If video appears, the radio link and camera are fine, and anything that breaks later is in the app.

## 4. Key technical risks (read before starting)

### 4.1 Android routes traffic away from the GoPro Wi-Fi

The GoPro's network has no internet. Android detects this and may send traffic over mobile data instead, so requests to `10.5.5.9` fail or the UDP video never arrives. **This is the most likely cause of "it connects but nothing works."**

Required fix:

- Use `ConnectivityManager` to find the `Network` whose transport is `TRANSPORT_WIFI`.
- Call `connectivityManager.bindProcessToNetwork(wifiNetwork)` so all sockets in the app (HTTP and the UDP receive socket) use the GoPro Wi-Fi.
- Re-bind whenever the Wi-Fi network changes (register a `NetworkCallback`).
- Show a clear on-screen error if the phone isn't on a Wi-Fi network that reaches `10.5.5.9`.

### 4.2 Cleartext HTTP is blocked by default

Android 9+ blocks plain `http://` unless allowed. Add a network security config that permits cleartext traffic to `10.5.5.9` only (or set `usesCleartextTraffic="true"` if simpler for an internal app).

### 4.3 Wi-Fi power saving causes stutter

Hold a `WifiManager.WifiLock` in `WIFI_MODE_FULL_LOW_LATENCY` (API 29+; fall back to `WIFI_MODE_FULL_HIGH_PERF`) while streaming. Keep the screen on (`FLAG_KEEP_SCREEN_ON`).

### 4.4 The player must accept a raw UDP live stream with low buffering

There are two options. Spike both on day 1 and pick whichever is smoother with lower delay:

- **Option A: Media3 ExoPlayer (preferred if it works).** Use `ProgressiveMediaSource` with a `UdpDataSource` and a TS extractor, URI `udp://0.0.0.0:8554`. Use a custom `DefaultLoadControl` with small buffers (for example min 500 ms, max 1000 ms, start playback at 250 ms) to keep delay low. Watch for the stream starting mid-GOP; the player must recover on the next keyframe.
- **Option B: libVLC for Android** (`org.videolan.android:libvlc-all`). Play `udp://@:8554` with `:network-caching=300` (tune between 150 and 500). VLC tends to be more forgiving of packet loss and odd timestamps. It's LGPL, which is fine for an internal app with dynamic linking.

### 4.5 Heat and battery

Streaming for long periods warms the HERO13 and drains its battery. For long sessions, power the camera over USB-C (GoPro's magnetic door and power cable kit). Set the camera's auto power-off to Never.

## 5. Functional requirements

### 5.1 Connection

- **v1:** the user joins the GoPro's Wi-Fi manually in Android settings. The SSID and password are on the camera under Preferences → Connections → Camera Info. The app detects whether it can reach the camera.
- **v1 settings:** camera IP (default `10.5.5.9`), HTTP port (default `8080`), and UDP port (default `8554`), all editable.
- **Nice to have (v2):** join the camera's Wi-Fi from inside the app with `WifiNetworkSpecifier` (API 29+), and turn the camera's access point on over Bluetooth LE using Open GoPro BLE commands.

### 5.2 Stream lifecycle

The app has six states:

- **Idle:** no stream running.
- **Checking network:** confirming the phone is on Wi-Fi and the process is bound to it.
- **Waiting for camera:** polling `/gopro/camera/state`.
- **Starting stream:** sending stop, waiting 500 ms, then sending start.
- **Live:** video is playing.
- **Recovering:** the stream dropped and the app is restarting it.

On launch (or when the user taps Connect):

1. Bind to Wi-Fi, poll the camera, then send stop and start.
2. Start the player.
3. Run a keep-alive loop: `GET /keep_alive` every 3 s, in a coroutine tied to the stream's lifecycle.

Watchdog, for when video stops:

- If no new frames arrive for 5 s, or the player errors: stop the player, send stop and start to the camera, and re-prepare the player.
- Back off between attempts (2 s, 4 s, 8 s, capped at 10 s) and retry forever.
- If the Wi-Fi network is lost, go to "Checking network" and resume automatically when it returns.

On exit or when backgrounded: stop the player, send `/stream/stop`, release the Wi-Fi lock, and unbind the network.

### 5.3 User interface

- A single landscape, full-screen video view in immersive mode, with letterboxing preserved and no stretching.
- A small status overlay that can auto-hide, containing:
  - the connection state in plain language ("Not on GoPro Wi-Fi", "Camera not responding", "Starting video", "Live", "Reconnecting");
  - **Wi-Fi signal strength (RSSI in dBm) and link speed**, from `WifiManager`/`WifiInfo`, updated every second. This is important for validating our custom antenna;
  - frames per second and dropped-frame count (ExoPlayer `AnalyticsListener`, or libVLC stats).
- Buttons:
  - **Reconnect:** forces a stop/start cycle.
  - **Snapshot:** saves the current frame as a JPEG to Pictures/GoProViewer (via `PixelCopy` or `TextureView.getBitmap()`).
  - **Settings:** IP, ports, latency buffer, and whether to show stats.
- Error messages say what's wrong and what to do, for example: "Phone isn't on the GoPro's Wi-Fi. Open Wi-Fi settings and join GP…". Include a button that opens Wi-Fi settings.

### 5.4 Logging

- Keep an in-app log of timestamped events: state changes, HTTP results, reconnects, RSSI samples.
- Add an "Export log" action that shares it as a .txt file. We'll use it during antenna and range testing.

## 6. Non-functional requirements

| Item | Target |
|---|---|
| Glass-to-glass delay | Under 1 s on 2.4 GHz at short range; report the actual figure measured. |
| Recovery | Video returns within 10 s after a Wi-Fi drop or camera power cycle, with no taps. |
| Stability | Runs 2 hours unattended with no crash or memory growth. |
| Devices | Android 10+ (minSdk 29 recommended; 26 acceptable if it costs nothing). Test on at least two phones. |
| Install | Signed release APK, sideloadable. |

## 7. Suggested tech stack and structure

- Kotlin, coroutines, Jetpack Compose (or Views if that's faster for you).
- OkHttp for HTTP, with the process bound to the Wi-Fi network as in 4.1.
- Media3 ExoPlayer, or libVLC, per 4.4.
- Single activity.

Suggested classes:

- `NetworkBinder`: finds and binds the Wi-Fi network, watches for changes, exposes a `StateFlow` of connectivity.
- `GoProClient`: `start()`, `stop()`, `keepAlive()`, `state()`, all suspend functions with 3 s timeouts.
- `StreamController`: owns the state machine, keep-alive loop and watchdog; exposes `StateFlow<StreamState>`.
- `PlayerHolder`: wraps ExoPlayer or libVLC behind one small interface, so the player can be swapped without touching the rest.
- `LinkStats`: RSSI, link speed, fps and dropped frames.
- `ViewerScreen` and `SettingsScreen`.

Manifest permissions: `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, `CHANGE_WIFI_STATE`, `WAKE_LOCK`, plus the network security config from 4.2.

## 8. Test plan

1. **Bench test** with the camera 1 m away, stock antenna, 2.4 GHz: confirm video, delay and stats.
2. **Custom antenna test** with the same setup: compare RSSI, fps and dropped frames against the stock antenna.
3. **Range test:** walk away in 5 m steps and log RSSI, fps and drops at each step until video fails. Export the log.
4. **Recovery tests:**
   - camera power off and on;
   - phone Wi-Fi toggled off and on;
   - walk out of range and back;
   - app backgrounded and resumed;
   - screen rotation, if not locked.
5. **Soak test:** 2 hours continuous, with the camera on USB power.

## 9. Deliverables

- A source repository (Git) that builds in current Android Studio.
- A signed release APK.
- A README covering install (sideloading), first-time camera setup (2.4 GHz band, auto power-off Never, joining its Wi-Fi), and troubleshooting.
- A short note on which player was chosen (ExoPlayer or libVLC) and why, with measured delay.

## 10. Milestones (rough)

| Day | Outcome |
|---|---|
| 1 | VLC manual test passes. ExoPlayer and libVLC spikes are playing video in a bare app. Player chosen. |
| 2–3 | Network binding, state machine, keep-alive, watchdog, full-screen UI, stats overlay. |
| 4 | Snapshot, settings, logging, README, signed APK. |
| 5 | Field test with the custom antenna and fixes. |

## 11. Open questions for the team

1. Is one phone viewing enough, or do several people need to watch at once? The camera's preview goes to one client at a time.
2. Does the video eventually need to go out to the internet or a website? If so, the phone would have to be on the GoPro's Wi-Fi and mobile data at the same time and restream, which is a separate phase.
3. Do we need to record on the phone, or control recording on the camera?
4. How far apart will the camera and phone be at the site, and are there obstacles? This sets the range test targets.

## 12. Reference

- Open GoPro docs and HTTP spec: https://gopro.github.io/OpenGoPro/
- Open GoPro GitHub, with official Kotlin and Python examples: https://github.com/gopro/OpenGoPro
- Python prototype `gopro_live.py` (attached separately). It shows the exact start, keep-alive and restart logic that works.
