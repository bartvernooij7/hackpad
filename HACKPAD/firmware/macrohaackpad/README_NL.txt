MACROHAACKPAD - QMK configuratie voor Seeed Studio XIAO RP2040
===============================================================

BESTANDSSTRUCTUUR
-----------------
Deze map bevat:
  keyboard.json
  config.h
  halconf.h
  mcuconf.h
  rules.mk
  keymaps/default/keymap.c
  keymaps/default/rules.mk

INSTALLEREN
-----------
1. Pak de ZIP uit.
2. Kopieer de map 'macrohaackpad' naar:
      qmk_firmware/keyboards/
   Je krijgt dan qmk_firmware/keyboards/macrohaackpad/keyboard.json enz.
3. Compileer vanuit de QMK-firmwaremap:
      qmk compile -kb macrohaackpad -km default
4. Flash de nieuw gebouwde macrohaackpad_default.uf2 naar de XIAO RP2040.

PINNEN
------
Knoppen:
  SW1 GP1 = Ctrl+C (kopiëren)
  SW2 GP2 = Ctrl+V (plakken)
  SW3 GP4 = Ctrl+Z (ongedaan maken)
  SW4 GP3 = Enter
  Encoderdrukknop GP28 = Mute

Encoder:
  A = GP26
  B = GP27
  Rechtsom = volume omlaag
  Linksom  = volume omhoog

OLED 0.91 inch, 128x32, SSD1306 via I2C:
  SDA = GP6
  SCL = GP7
  VCC = 3V3
  GND = GND
  I2C-adres ingesteld op 0x3C (sommige modules gebruiken 0x3D).

OLED-TEST
---------
Na een succesvolle build en flash hoort het scherm te tonen:
  MACROHAACKPAD
  OLED TEST OK
  SDA: GP6
  SCL: GP7

LET OP
------
De features bootmagic, encoder, oled en extrakey staan in keyboard.json.
Ze zijn daarom niet nogmaals als *_ENABLE in rules.mk gezet, om dubbele
feature-waarschuwingen te voorkomen.

De configuratie is gebaseerd op QMK-documentatie, maar is niet op jouw
lokale QMK-installatie gecompileerd of op de fysieke hardware getest.
Als het OLED zwart blijft: controleer 3V3/GND, GP6/GP7, of het scherm een
SSD1306 is en probeer eventueel OLED_DISPLAY_ADDRESS 0x3D.
