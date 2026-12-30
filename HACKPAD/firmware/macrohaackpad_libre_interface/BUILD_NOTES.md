# Build and validation notes

- Preserves exact keyboard pinout and SSD1306 I2C settings from the user's working OLED test.
- Preserves exact 512-byte OLED test bitmap bytes as a one-time splash.
- OLED code clears once at startup for splash and once at splash-to-text transition; it does not call oled_clear() in the recurring update path.
- Telemetry is sent as a 32-byte Raw HID packet with ID/version and six metrics.
- Windows app uses LibreHardwareMonitor local `/data.json` endpoint, not HWiNFO shared memory.
- Python source was syntax-checked; firmware has not been compiled against the user's QMK tree.
- Hardware sensor labels and GPU sensor availability must be confirmed on the user's machine with `--list-sensors`.
