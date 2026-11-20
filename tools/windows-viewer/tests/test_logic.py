import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gopro_viewer import ble, wifi_win
from gopro_viewer.controller import backoff_s
from gopro_viewer.settings import Settings

NETSH = """
There is 1 interface on the system:

    Name                   : Wi-Fi
    Description            : MediaTek Wi-Fi 6 MT7921 Wireless LAN Card
    GUID                   : 11111111-2222-3333-4444-555555555555
    Physical address       : aa:bb:cc:dd:ee:ff
    State                  : connected
    SSID                   : GP12345678
    BSSID                  : 11:22:33:44:55:66
    Network type           : Infrastructure
    Radio type             : 802.11n
    Authentication         : WPA2-Personal
    Cipher                 : CCMP
    Connection mode        : Profile
    Channel                : 6
    Receive rate (Mbps)    : 72.2
    Transmit rate (Mbps)   : 65
    Signal                 : 84%
    Profile                : GP12345678
"""


def test_response_head_general():
    # length 3, command 0x17, status 0
    assert ble.parse_response_head(bytes([0x03, 0x17, 0x00, 0x00, 0x00])) == (0x17, 0)


def test_response_head_continuation_and_short():
    assert ble.parse_response_head(bytes([0x80, 0x01])) is None
    assert ble.parse_response_head(b"") is None
    assert ble.parse_response_head(bytes([0x03, 0x17])) is None


def test_response_head_extended():
    assert ble.parse_response_head(bytes([0x20, 0x10, 0x3C, 0x00])) == (0x3C, 0)  # 13-bit length header (2 bytes)


def test_clean_string():
    assert ble.clean_string(b"GP12345678\x00\x00") == "GP12345678"
    assert ble.clean_string("pässword!\x01".encode()) == "pssword!"


def test_backoff():
    assert [backoff_s(i) for i in range(6)] == [2, 4, 8, 10, 10, 10]


def test_netsh_parse():
    li = wifi_win.link_from_netsh(NETSH)
    assert li.connected and li.ssid == "GP12345678"
    assert li.channel == 6 and li.band == "2.4 GHz"
    assert li.rx_mbps == 72.2 and li.tx_mbps == 65
    assert li.signal_pct == 84 and li.rssi_dbm == -58


def test_netsh_disconnected():
    assert not wifi_win.link_from_netsh(NETSH.replace("connected", "disconnected")).connected


def test_band():
    assert wifi_win.band_from_channel(1) == "2.4 GHz"
    assert wifi_win.band_from_channel(36) == "5 GHz"
    assert wifi_win.band_from_channel(None) == ""


def test_profile_xml_is_valid_and_escaped():
    x = wifi_win.profile_xml("GP<1>&", 'pa"ss&word')
    root = ET.fromstring(x)  # raises if malformed
    ns = {"w": "http://www.microsoft.com/networking/WLAN/profile/v1"}
    assert root.find("w:name", ns).text == "GP<1>&"
    assert root.find(".//w:keyMaterial", ns).text == 'pa"ss&word'
    assert root.find("w:connectionMode", ns).text == "manual"


def test_settings_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    s = Settings(ssid="GPX", udp_port=9000)
    s.save()
    t = Settings.load()
    assert (t.ssid, t.udp_port, t.camera_ip) == ("GPX", 9000, "10.5.5.9")
    (tmp_path / "GoProViewer" / "settings.json").write_text('{"unknown": 1, "ssid": "A"}')
    assert Settings.load().ssid == "A"

