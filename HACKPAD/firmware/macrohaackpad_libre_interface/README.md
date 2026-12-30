# Macrohaackpad + LibreHardwareMonitor

This package adds a Windows telemetry bridge while retaining the OLED test firmware's exact SSD1306/I2C setup and the exact 512-byte test bitmap as a one-time boot splash.

## What it displays

- Page 1: CPU usage and CPU temperature
- Page 2: GPU usage and GPU temperature
- Page 3: RAM usage and Windows master volume
- Volume changes temporarily show a large numeric percentage.
- Four buttons type A/B/C/D. Encoder press sends MUTE. Encoder CCW sends volume up; CW sends volume down.

## Important architecture

LibreHardwareMonitor's local HTTP JSON endpoint (`http://127.0.0.1:8085/data.json`) is used. This avoids HWiNFO shared-memory parsing. LibreHardwareMonitor must be running, and its web server must be enabled in its UI (Options / Remote Web Server; menu wording may vary by version). Keep it bound to localhost; this app only needs local access.

The OLED splash bitmap is copied byte-for-byte from the clean OLED test project. It is drawn once at startup for 1.8 seconds. Then the display is cleared once and the text UI is drawn by fixed rows. It does not repeatedly clear the panel. This preserves the tested I2C/SSD1306 configuration, but cannot guarantee noise-free operation on every physical display; the test firmware remains the known-good rollback.

## 1. Back up the known-good firmware

Copy `C:\Users\bartv\qmk_firmware\keyboards\macrohaackpad` somewhere safe before replacing it.

## 2. Install QMK files

Copy the `qmk_firmware/keyboards/macrohaackpad` folder from this package into `C:\Users\bartv\qmk_firmware\keyboards\`, replacing the old `macrohaackpad` folder only after making the backup.

In QMK MSYS:

```bash
cd ~/qmk_firmware
qmk compile -kb macrohaackpad -km default
```

Do not flash if compilation fails. The package source has not been compiled against your local QMK checkout.

After a successful build, enter BOOTSEL (hold BOOT while connecting USB), then copy `macrohaackpad_default.uf2` to `RPI-RP2`.

## 3. Install LibreHardwareMonitor

Download the official application from https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases. Run LibreHardwareMonitor, open Options, and enable its Remote Web Server. The default local address is normally `http://localhost:8085`.

Check in a browser that `http://127.0.0.1:8085/data.json` returns JSON. If the server uses a different port, edit `settings.json` or use `--url http://127.0.0.1:PORT`.

Some sensors require administrator privileges or a supported hardware driver. Start LibreHardwareMonitor as administrator if values are missing. Sensor availability depends on the CPU/GPU and driver.

## 4. Install and run the Windows bridge

In PowerShell:

```powershell
cd "$env:USERPROFILE\Downloads\macrohaackpad_libre_interface\windows_companion"
python -m pip install -r requirements.txt
python macrohaackpad_monitor.py --list-sensors
python macrohaackpad_monitor.py
```

If `--list-sensors` shows different labels for CPU/GPU/RAM sensors, edit the keyword arrays in `settings.json` to match the sensor names printed on your PC. CPU and RAM usage have Windows fallback readings; GPU usage and temperatures need matching LibreHardwareMonitor sensors.

## HID protocol

QMK Raw HID report length is 32 bytes. Byte layout:

| Byte | Meaning |
|---|---|
| 0 | `0xA1` packet ID |
| 1 | protocol version `1` |
| 2 | CPU load percent (0..100, 255 unavailable) |
| 3 | GPU load percent |
| 4 | RAM load percent |
| 5 | Windows volume percent |
| 6 | CPU temperature Celsius + 40 (255 unavailable) |
| 7 | GPU temperature Celsius + 40 (255 unavailable) |
| 8..31 | reserved |

The Python bridge writes a leading zero report-ID byte required by hidapi for an unnumbered HID report.

## Troubleshooting

- If the bridge says LibreHardwareMonitor cannot be reached, enable its Remote Web Server and verify `/data.json` in a browser.
- If it cannot find the macropad, verify the matching firmware is flashed and that Windows enumerates VID `0xFEED`, PID `0x0001`, usage page `0xFF60`, usage `0x61`.
- If a sensor is `--`, run `list_sensors.bat`, then adjust `settings.json`. GPU sensors vary significantly by vendor.
- If OLED noise returns, reflash the known-good `macrohaackpad_oled_test_firmware.zip` first. The hardware/driver setup is intentionally retained; compare the two keymaps and share the compiler output before changing wiring.
