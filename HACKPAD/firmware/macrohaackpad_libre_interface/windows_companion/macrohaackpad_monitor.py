#!/usr/bin/env python3
"""Macrohaackpad Windows bridge: LibreHardwareMonitor REST -> QMK Raw HID."""
from __future__ import annotations
import argparse, json, time, sys
from pathlib import Path
import requests
import psutil
import hid
from pycaw.pycaw import AudioUtilities

VID, PID, USAGE_PAGE, USAGE_ID = 0xFEED, 0x0001, 0xFF60, 0x0061
PACKET_ID, PROTOCOL_VERSION, UNAVAILABLE = 0xA1, 1, 255
APP_DIR = Path(__file__).resolve().parent
SETTINGS = json.loads((APP_DIR / "settings.json").read_text(encoding="utf-8"))


def walk_sensors(node, hardware_path=""):
    """Yield sensors while retaining their parent hardware names."""
    if isinstance(node, dict):
        node_names = " ".join(
            str(node.get(key, "")).strip()
            for key in ("Name", "Text")
            if node.get(key)
        )

        current_path = " ".join(
            part for part in (hardware_path, node_names) if part
        ).strip()

        if "SensorId" in node and "Type" in node:
            sensor = dict(node)
            sensor["_HardwarePath"] = current_path
            yield sensor

        for child in node.get("Children", []) or []:
            yield from walk_sensors(child, current_path)

def get_sensor_value(sensors, keywords, sensor_type=None, hardware_keywords=None):
    """Find a sensor by label, hardware and type; parse LibreHardwareMonitor values."""
    candidates = []

    for sensor in sensors:
        typ = str(sensor.get("Type", "")).lower()
        if sensor_type and typ != sensor_type.lower():
            continue

        label = " ".join(
            str(sensor.get(k, ""))
            for k in ("Name", "Text", "Identifier", "SensorId", "_HardwarePath")
        ).lower()

        if not any(k.lower() in label for k in keywords):
            continue

        if hardware_keywords and not any(k.lower() in label for k in hardware_keywords):
            continue

        value = sensor.get("Value")

        try:
            if value is not None:
                if isinstance(value, str):
                    value = value.replace(",", ".")
                    value = value.replace("°C", "").replace("%", "").strip()

                candidates.append(float(value))
        except (TypeError, ValueError):
            pass

    return candidates[0] if candidates else None



def clamp_percent(value):
    if value is None: return UNAVAILABLE
    return max(0, min(100, int(round(value))))


def encode_temp(value):
    if value is None: return UNAVAILABLE
    # Firmware stores Celsius as byte value + 40; 255 remains unavailable.
    return max(0, min(254, int(round(value)) + 40))


def read_volume():
    try:
        speakers = AudioUtilities.GetSpeakers()
        volume = speakers.EndpointVolume.GetMasterVolumeLevelScalar()
        return clamp_percent(volume * 100.0)
    except Exception:
        return UNAVAILABLE


class LibreClient:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.session = requests.Session()

    def read(self):
        response = self.session.get(self.url + "/data.json", timeout=1.5)
        response.raise_for_status()
        return list(walk_sensors(response.json()))


def print_sensors(sensors):
    print("LibreHardwareMonitor sensors found:")
    for s in sensors:
        name = s.get("Name") or s.get("Text") or s.get("SensorId")
        print(f"  {str(s.get('Type','?')):14} {str(name):38} {s.get('Value')} {s.get('Identifier','')}")


def find_hid():
    for item in hid.enumerate(VID, PID):
        if item.get("usage_page") == USAGE_PAGE and item.get("usage") == USAGE_ID:
            dev = hid.device()
            dev.open_path(item["path"])
            dev.set_nonblocking(1)
            return dev
    return None


def send_packet(dev, cpu, gpu, ram, volume, cpu_temp, gpu_temp):
    payload = bytearray(32)
    payload[0] = PACKET_ID
    payload[1] = PROTOCOL_VERSION
    payload[2] = clamp_percent(cpu)
    payload[3] = clamp_percent(gpu)
    payload[4] = clamp_percent(ram)
    payload[5] = volume
    payload[6] = encode_temp(cpu_temp)
    payload[7] = encode_temp(gpu_temp)
    # hidapi expects a leading report-ID byte (0) for unnumbered HID reports.
    dev.write(b"\x00" + bytes(payload))


def main():
    parser = argparse.ArgumentParser(description="LibreHardwareMonitor to Macrohaackpad bridge")
    parser.add_argument("--list-sensors", action="store_true", help="print all LHM sensors and exit")
    parser.add_argument("--url", default=SETTINGS.get("libre_url", "http://127.0.0.1:8085"))
    args = parser.parse_args()
    print("Macrohaackpad LibreHardwareMonitor bridge starting")
    print(f"LibreHardwareMonitor endpoint: {args.url}/data.json")
    print(f"Looking for Raw HID VID=0x{VID:04X}, PID=0x{PID:04X}, usage page=0x{USAGE_PAGE:04X}, usage=0x{USAGE_ID:02X}")
    client = LibreClient(args.url)
    device = None
    last_sensor_warning = 0
    interval = max(0.25, float(SETTINGS.get("poll_interval_seconds", 0.5)))
    while True:
        try:
            sensors = client.read()
            if args.list_sensors:
                print_sensors(sensors)
                return 0
            cpu = get_sensor_value(sensors, SETTINGS["cpu_usage_keywords"], "Load")
            gpu = get_sensor_value(sensors, SETTINGS["gpu_usage_keywords"], "Load", SETTINGS.get("gpu_hardware_keywords"))
            ram = get_sensor_value(sensors, SETTINGS["ram_usage_keywords"], "Load")
            cpu_temp = get_sensor_value(sensors, SETTINGS["cpu_temp_keywords"], "Temperature", SETTINGS.get("cpu_hardware_keywords"))
            gpu_temp = get_sensor_value(sensors, SETTINGS["gpu_temp_keywords"], "Temperature", SETTINGS.get("gpu_hardware_keywords"))
            # RAM/CPU load fallback uses Windows counters if LHM labels differ.
            if cpu is None:
                cpu = psutil.cpu_percent(interval=None)
            if ram is None:
                ram = psutil.virtual_memory().percent
            if device is None:
                device = find_hid()
                if device:
                    print("Macropad Raw HID connected.")
                else:
                    print("Macropad not found yet; connect it and flash the matching firmware.")
            if device:
                try:
                    send_packet(device, cpu, gpu, ram, read_volume(), cpu_temp, gpu_temp)
                except OSError as exc:
                    print(f"USB HID write failed: {exc}; reconnecting")
                    try: device.close()
                    except Exception: pass
                    device = None
            if time.time() - last_sensor_warning > 15:
                missing = [name for name, val in (("GPU usage",gpu),("CPU temperature",cpu_temp),("GPU temperature",gpu_temp)) if val is None]
                if missing:
                    print("No matching Libre sensor yet: " + ", ".join(missing) + ". Run --list-sensors and adjust settings.json if needed.")
                last_sensor_warning = time.time()
            time.sleep(interval)
        except requests.RequestException as exc:
            print(f"Cannot read LibreHardwareMonitor: {exc}. Is LHM running with its web server enabled?")
            time.sleep(2)
        except KeyboardInterrupt:
            print("\nStopping monitor...")
            break
        except Exception as exc:
            print(f"Monitor error: {exc}")
            time.sleep(2)
    if device:
        device.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
