"""Windows Wi-Fi helpers: join the camera's network and read link statistics.

* Joining uses a temporary WLAN profile and `netsh` (connection mode "manual", so Windows never
  auto-joins the camera network later and never steals the laptop from its normal Wi-Fi).
* RSSI in dBm comes from the native WLAN API (wlanapi.dll, opcode wlan_intf_opcode_rssi); `netsh wlan show
  interfaces` supplies SSID, band, channel and link speed, and a signal-% fallback (dBm = % / 2 - 100).
"""
from __future__ import annotations

import ctypes
import os
import re
import socket
import subprocess
import tempfile
import time
import uuid
from ctypes import wintypes
from dataclasses import dataclass
from typing import Optional
from xml.sax.saxutils import escape

_NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW


def _run(args: list[str], timeout: float = 15.0) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=_NO_WINDOW, errors="replace")


@dataclass
class LinkInfo:
    ssid: str = ""
    rssi_dbm: Optional[int] = None
    signal_pct: Optional[int] = None
    rx_mbps: Optional[float] = None
    tx_mbps: Optional[float] = None
    channel: Optional[int] = None
    band: str = ""
    local_ip: str = ""
    connected: bool = False

    def describe(self) -> str:
        parts = []
        if self.rssi_dbm is not None:
            parts.append(f"{self.rssi_dbm} dBm")
        elif self.signal_pct is not None:
            parts.append(f"{self.signal_pct}%")
        if self.rx_mbps is not None:
            parts.append(f"{self.rx_mbps:g} Mbps")
        if self.band:
            parts.append(self.band)
        return "  ".join(parts) if parts else "no Wi-Fi link"


# ---------------------------------------------------------------------------------------------
# netsh parsing (kept free of side effects so it can be unit tested)
# ---------------------------------------------------------------------------------------------
def parse_netsh_interfaces(text: str) -> list[dict[str, str]]:
    """Split `netsh wlan show interfaces` into one dict per interface (English labels)."""
    blocks: list[dict[str, str]] = []
    cur: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s{2,}([^:]+?)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).strip(), m.group(2).strip()
        if key == "Name" and cur:
            blocks.append(cur)
            cur = {}
        # first occurrence wins ("SSID" and "BSSID" are different keys, so no clash)
        cur.setdefault(key, val)
    if cur:
        blocks.append(cur)
    return blocks


def band_from_channel(ch: Optional[int]) -> str:
    if ch is None:
        return ""
    return "2.4 GHz" if 1 <= ch <= 14 else "5 GHz" if 32 <= ch <= 177 else "6 GHz"


def signal_pct_to_dbm(pct: int) -> int:
    """Windows' own conversion: quality 0..100 maps linearly to -100..-50 dBm."""
    return int(round(pct / 2 - 100))


def _num(s: str) -> Optional[float]:
    m = re.search(r"-?\d+(?:\.\d+)?", s or "")
    return float(m.group()) if m else None


def link_from_netsh(text: str, iface: Optional[str] = None) -> LinkInfo:
    for b in parse_netsh_interfaces(text):
        if iface and b.get("Name") != iface:
            continue
        if b.get("State", "").lower() != "connected":
            continue
        ch = _num(b.get("Channel", ""))
        pct = _num(b.get("Signal", ""))
        return LinkInfo(
            ssid=b.get("SSID", ""),
            signal_pct=int(pct) if pct is not None else None,
            rssi_dbm=signal_pct_to_dbm(int(pct)) if pct is not None else None,
            rx_mbps=_num(b.get("Receive rate (Mbps)", "")),
            tx_mbps=_num(b.get("Transmit rate (Mbps)", "")),
            channel=int(ch) if ch is not None else None,
            band=band_from_channel(int(ch)) if ch is not None else "",
            connected=True,
        )
    return LinkInfo()


# ---------------------------------------------------------------------------------------------
# Native RSSI through the WLAN API
# ---------------------------------------------------------------------------------------------
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]


class _WLAN_INTERFACE_INFO(ctypes.Structure):
    _fields_ = [("InterfaceGuid", _GUID), ("strInterfaceDescription", ctypes.c_wchar * 256), ("isState", wintypes.DWORD)]


class _WLAN_INTERFACE_INFO_LIST(ctypes.Structure):
    _fields_ = [("dwNumberOfItems", wintypes.DWORD), ("dwIndex", wintypes.DWORD), ("InterfaceInfo", _WLAN_INTERFACE_INFO * 1)]


_WLAN_INTF_OPCODE_RSSI = 0x10000102


def native_rssi_dbm() -> Optional[int]:
    """RSSI (dBm) of the first connected WLAN interface, or None if unavailable."""
    try:
        wlan = ctypes.WinDLL("wlanapi.dll")
    except OSError:
        return None
    handle = wintypes.HANDLE()
    negotiated = wintypes.DWORD()
    if wlan.WlanOpenHandle(2, None, ctypes.byref(negotiated), ctypes.byref(handle)) != 0:
        return None
    result: Optional[int] = None
    ifaces = ctypes.c_void_p()
    try:
        if wlan.WlanEnumInterfaces(handle, None, ctypes.byref(ifaces)) != 0 or not ifaces.value:
            return None
        lst = ctypes.cast(ifaces, ctypes.POINTER(_WLAN_INTERFACE_INFO_LIST)).contents
        base = ctypes.addressof(lst.InterfaceInfo)
        for i in range(lst.dwNumberOfItems):
            info = _WLAN_INTERFACE_INFO.from_address(base + i * ctypes.sizeof(_WLAN_INTERFACE_INFO))
            size = wintypes.DWORD()
            data = ctypes.c_void_p()
            rc = wlan.WlanQueryInterface(handle, ctypes.byref(info.InterfaceGuid), _WLAN_INTF_OPCODE_RSSI, None,
                                         ctypes.byref(size), ctypes.byref(data), None)
            if rc == 0 and data.value and size.value >= 4:
                result = ctypes.c_long.from_address(data.value).value
                wlan.WlanFreeMemory(data)
                break
            if data.value:
                wlan.WlanFreeMemory(data)
    finally:
        if ifaces.value:
            wlan.WlanFreeMemory(ifaces)
        wlan.WlanCloseHandle(handle, None)
    return result


def link_info(iface: Optional[str] = None) -> LinkInfo:
    """Current Wi-Fi link: netsh for SSID/band/speed, the native API for a real dBm value."""
    try:
        info = link_from_netsh(_run(["netsh", "wlan", "show", "interfaces"]).stdout, iface)
    except Exception:
        info = LinkInfo()
    if info.connected:
        dbm = native_rssi_dbm()
        if dbm is not None and -120 <= dbm <= 0:
            info.rssi_dbm = dbm
    return info


class IcmpPinger:
    """Round-trip time to a host in milliseconds, with sub-ms resolution, via IcmpSendEcho (no subprocess)."""

    def __init__(self, host: str) -> None:
        self._ok = False
        try:
            self._ip = int.from_bytes(socket.inet_aton(host), "little")
            self._dll = ctypes.WinDLL("iphlpapi.dll")
            self._dll.IcmpCreateFile.restype = ctypes.c_void_p
            self._dll.IcmpSendEcho.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_char_p, wintypes.WORD, ctypes.c_void_p,
                                               ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD]
            self._dll.IcmpCloseHandle.argtypes = [ctypes.c_void_p]
            self._h = self._dll.IcmpCreateFile()
            self._ok = bool(self._h) and self._h != ctypes.c_void_p(-1).value
        except (OSError, AttributeError):
            self._ok = False
        self._buf = ctypes.create_string_buffer(256)

    def ping_ms(self, timeout_ms: int = 400) -> Optional[float]:
        """RTT in ms, or None if there was no reply (lost, or the host ignores ping)."""
        if not self._ok:
            return None
        t0 = time.perf_counter()
        n = self._dll.IcmpSendEcho(self._h, self._ip, b"gopro-link-probe", 16, None, self._buf, len(self._buf), timeout_ms)
        dt = (time.perf_counter() - t0) * 1000.0
        return dt if n > 0 else None

    def close(self) -> None:
        if self._ok:
            self._dll.IcmpCloseHandle(self._h)
            self._ok = False


# ---------------------------------------------------------------------------------------------
# Joining the camera network
# ---------------------------------------------------------------------------------------------
def profile_xml(ssid: str, password: str) -> str:
    s, p = escape(ssid), escape(password)
    return f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
  <name>{s}</name>
  <SSIDConfig><SSID><name>{s}</name></SSID></SSIDConfig>
  <connectionType>ESS</connectionType>
  <connectionMode>manual</connectionMode>
  <MSM><security>
    <authEncryption><authentication>WPA2PSK</authentication><encryption>AES</encryption><useOneX>false</useOneX></authEncryption>
    <sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{p}</keyMaterial></sharedKey>
  </security></MSM>
</WLANProfile>
"""


def wifi_interface_name() -> Optional[str]:
    blocks = parse_netsh_interfaces(_run(["netsh", "wlan", "show", "interfaces"]).stdout)
    return blocks[0].get("Name") if blocks else None


def add_profile(ssid: str, password: str, iface: Optional[str] = None) -> None:
    """Install the WLAN profile for the camera. The XML holds the password, so it is deleted at once."""
    path = os.path.join(tempfile.gettempdir(), f"gp_{uuid.uuid4().hex}.xml")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(profile_xml(ssid, password))
        args = ["netsh", "wlan", "add", "profile", f"filename={path}", "user=current"]
        if iface:
            args.append(f"interface={iface}")
        r = _run(args)
        if r.returncode != 0:
            raise OSError(f"netsh add profile failed: {(r.stdout + r.stderr).strip()}")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def connect(ssid: str, iface: Optional[str] = None) -> None:
    args = ["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"]
    if iface:
        args.append(f"interface={iface}")
    r = _run(args)
    if r.returncode != 0 or "success" not in r.stdout.lower() and "completed" not in r.stdout.lower():
        raise OSError(f"netsh connect failed: {(r.stdout + r.stderr).strip()}")


def current_ssid() -> str:
    return link_from_netsh(_run(["netsh", "wlan", "show", "interfaces"]).stdout).ssid


def local_ip_towards(host: str) -> str:
    """The local address Windows would use to reach `host` (the camera). No packet is sent."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((host, 9))
        return s.getsockname()[0]
    except OSError:
        return ""
    finally:
        s.close()
