"""Open GoPro BLE: find the camera, read its Wi-Fi SSID and password, turn its Wi-Fi access point on.

Ported from the Android app (GoProBle.kt). Bytes and UUIDs per the Open GoPro spec and its enable_wifi_ap
tutorial: write 03:17:01:01 to GP-0072; the response arrives on GP-0073 with status byte 0. Poll Get
Hardware Info (0x3C) first, as the spec requires. The BLE link is kept open while streaming because the
camera's access point stays up while the controller is connected.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Callable, Optional

from bleak import BleakClient, BleakScanner

from .log import log

ADVERT_SERVICE = "0000fea6-0000-1000-8000-00805f9b34fb"


def _gp(x: str) -> str:
    return f"b5f9{x}-aa8d-11e3-9046-0002a5d5c51b"


WIFI_SSID = _gp("0002")
WIFI_PASSWORD = _gp("0003")
COMMAND = _gp("0072")
COMMAND_RESPONSE = _gp("0073")

CMD_GET_HARDWARE_INFO = 0x3C
CMD_SET_WIFI_AP = 0x17
ENABLE_WIFI_AP = bytes([0x03, 0x17, 0x01, 0x01])
GET_HARDWARE_INFO = bytes([0x01, 0x3C])


def parse_response_head(packet: bytes) -> Optional[tuple[int, int]]:
    """(command id, status) from the first packet of a response; continuation packets give None."""
    if not packet:
        return None
    h = packet[0]
    if h & 0x80:
        return None
    header_len = {0: 1, 1: 2}.get((h >> 5) & 0x03, 3)
    if len(packet) < header_len + 2:
        return None
    return packet[header_len], packet[header_len + 1]


def clean_string(raw: bytes) -> str:
    """GoPro strings can carry trailing NULs or junk; keep printable ASCII only."""
    return "".join(ch for ch in raw.decode("utf-8", errors="ignore") if 32 <= ord(ch) <= 126).strip()


class NeedsPairingMode(Exception):
    """No camera found, or pairing failed: the camera must be woken / put into pairing mode."""


@dataclass
class BleCreds:
    ssid: str
    password: str
    address: str


class GoProBle:
    def __init__(self) -> None:
        self._client: Optional[BleakClient] = None
        self._notif: "asyncio.Queue[tuple[str, bytes]]" = asyncio.Queue()

    async def close(self) -> None:
        c, self._client = self._client, None
        if c is not None:
            try:
                await c.disconnect()
            except Exception:
                pass

    async def enable_wifi(self, preferred_address: Optional[str] = None, on_status: Callable[[str], None] = lambda s: None) -> BleCreds:
        await self.close()
        last: Optional[Exception] = None
        for attempt in range(2):
            try:
                device = await self._scan(preferred_address)
                return await self._run(device, on_status)
            except NeedsPairingMode:
                await self.close()
                raise
            except Exception as e:  # noqa: BLE001
                log("BLE", f"Attempt {attempt + 1} failed: {e!r}")
                await self.close()
                last = e
                await asyncio.sleep(1.0)
        raise last or OSError("Bluetooth connection failed")

    async def _scan(self, preferred: Optional[str]):
        log("BLE", "Scanning for a GoPro")
        found: dict = {}
        deadline = asyncio.get_event_loop().time() + 20.0
        while asyncio.get_event_loop().time() < deadline:
            res = await BleakScanner.discover(timeout=4.0, return_adv=True, service_uuids=[ADVERT_SERVICE])
            for addr, (dev, adv) in res.items():
                if addr not in found:
                    log("BLE", f"Found {adv.local_name or dev.name or '?'} {addr} rssi {adv.rssi}")
                found[addr] = (dev, adv)
            if found:
                break
        if not found:
            raise NeedsPairingMode(
                "No GoPro found over Bluetooth. Wake the camera, and for a first-time pairing open "
                "Connections > Connect Device > GoPro App."
            )
        if preferred and preferred in found:
            pick = found[preferred][0]
        else:
            pick = max(found.values(), key=lambda t: t[1].rssi)[0]
        log("BLE", f"Using {pick.address}")
        return pick

    def _on_notify(self, char, data: bytearray) -> None:
        self._notif.put_nowait((str(char.uuid).lower(), bytes(data)))

    async def _run(self, device, on_status) -> BleCreds:
        client = BleakClient(device, timeout=15.0)
        self._client = client
        on_status("Connecting Bluetooth")
        await client.connect()
        await client.start_notify(COMMAND_RESPONSE, self._on_notify)

        # Do not re-pair a camera that is already bonded (repeated pairing can make the camera drop its
        # bond): read first, and pair only if the camera refuses the read.
        try:
            ssid = clean_string(bytes(await client.read_gatt_char(WIFI_SSID)))
        except Exception as e:  # noqa: BLE001
            log("BLE", f"Read needs pairing ({e!r}); pairing now")
            await client.pair()
            ssid = clean_string(bytes(await client.read_gatt_char(WIFI_SSID)))
        password = clean_string(bytes(await client.read_gatt_char(WIFI_PASSWORD)))
        if not ssid:
            raise NeedsPairingMode("Camera returned an empty SSID. Put it in pairing mode (Connections > Connect Device > GoPro App) and retry.")
        log("BLE", f"Camera Wi-Fi SSID: {ssid}")

        await self._wait_until_ready(client)
        log("BLE", "Enabling Wi-Fi access point")
        status = await self._command(client, ENABLE_WIFI_AP, CMD_SET_WIFI_AP)
        if status != 0:
            raise OSError(f"Camera refused to enable Wi-Fi (status {status})")
        log("BLE", "Wi-Fi access point enabled")
        return BleCreds(ssid, password, device.address)

    async def _command(self, client: BleakClient, data: bytes, cmd_id: int, timeout: float = 6.0) -> int:
        while not self._notif.empty():  # drop stale responses
            self._notif.get_nowait()
        await client.write_gatt_char(COMMAND, data, response=True)

        async def wait() -> int:
            while True:
                uuid, pkt = await self._notif.get()
                if uuid != COMMAND_RESPONSE:
                    continue
                head = parse_response_head(pkt)
                if head and head[0] == cmd_id:
                    return head[1]

        return await asyncio.wait_for(wait(), timeout)

    async def _wait_until_ready(self, client: BleakClient) -> None:
        for _ in range(10):
            try:
                if await self._command(client, GET_HARDWARE_INFO, CMD_GET_HARDWARE_INFO) == 0:
                    return
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(1.0)
        log("BLE", "Camera did not confirm readiness, continuing anyway")
