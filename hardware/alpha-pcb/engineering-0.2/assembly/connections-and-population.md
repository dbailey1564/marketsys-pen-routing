# Alpha connections and population

All pin numbers refer to the manufacturer's cavity/footprint numbering, not an
assumed view of the mating plug. Inspect pin-1 marks and perform continuity checks.

| Connector | Pin assignment | Mating cable housing |
| --- | --- | --- |
| J_BAT, JST PH 2-pin | 1 BAT+, 2 raw cell negative | PHR-2 |
| J_NTC, JST PH 3-pin | 1 cell NTC, 2 system ground, 3 unused | PHR-3 |
| J_LED / J_LED_CARRIER, JST PH 4-pin | 1 LED common anode, 2 red cathode, 3 green cathode, 4 blue cathode | PHR-4, straight-through cable |
| J_DAP, JST PH 6-pin | 1 GND, 2 SWDIO, 3 SWCLK, 4 NRST, 5 programmer TX to RAK RX selection, 6 RAK TX to programmer RX | PHR-6 |
| J_ANT | Hirose U.FL RF connector | matching U.FL pigtail to antenna |

The battery connector is for ONE correctly wired 4.2 V-charge lithium-ion cell.
The cell model and holder are separate items; qualify their charge, discharge
and temperature limits before charging. This circuit is not specified for
LiFePO4, series cells, or reversed-cell insertion. A keyed plug is not electrical
reverse-polarity protection. Raw cell negative must not be shorted to system
ground externally: that bypasses the low-side battery-protection switches.

The enclosure-mounted NTC must be electrically insulated from the cell terminals
and connected to J_NTC. Do not return it to raw cell negative. Use a compatible
10 kOhm thermistor characteristic and verify charging temperature limits with
the BQ24074 datasheet. An absent/invalid NTC is not to be bypassed silently.

## Default fitted options

- R_UART_USB fitted; R_UART_DAP omitted. To use DAP UART, remove the USB selection
  resistor and fit the DAP resistor. Never fit both. SWD does not require that change.
- R_ILIM_500 omitted: charger input uses its 100 mA setting. This limit applies
  to the charger branch; the USB bridge also consumes input power. This prototype
  has no USB-PD or USB charging-port negotiation. Check total USB power allowance;
  use an adequate 5 V charging source. The optional higher input setting requires
  an authorized source and review of the full input budget.
- SW_POWER is fitted. OFF connects REG_EN to GND; ON releases that clamp.
  USB charging remains available in either position. This is not battery isolation.
- R_OFF omitted. Fitting it holds regulator EN low for service; charging remains
  available. It is not a battery disconnect switch.
- TMR/ITERM are intentionally unconnected for charger datasheet defaults.
- USB bridge DTR/RTS are not wired to reset or boot.

## Indicator and measurements

PB3 = BLUE, PB4 = RED, PB5 = GREEN. The three anodes share the CN5711 output.
Only one color is selected at a time. The CE input is diode-ORed from the three
color GPIOs so no selected color leaves the driver enabled with a floating CE.

R_LED_SET = 13 kOhm gives about 138.5 mA nominal using I = 1800/R.
Allowing +5% driver and -1% resistor gives approximately 146.9 mA before thermal
derating. The selected TC3535RGBF60-3CSA-E35 has a 150 mA continuous rating.
This component choice supersedes the module prototype's approximately 160 mA
setting. Never substitute a 20 mA indicator LED. Carrier thermal pad/pad 2 is
RED ANODE / LED_PLUS, not ground; its copper spreader must remain insulated.

Battery ADC: PB2, SiP pad 58; sample-enable PB12, pad 59. Enable the switched
divider, allow settling, then measure. The 100k/100k divider gives nominal
VBAT = 2 x VADC. Use ADC reference calibration and account for tolerance.
The regulator's 3.3 V reading is a separate measurement, not battery voltage.

Test points: TP_USB USB5V, TP_BAT battery positive referenced to system GND,
TP_SYS charger system rail, TP_3V3 RAK supply, TP_GND system ground,
TP_LED current-source output, TP_ADC divided battery signal, TP_BOOT BOOT0.
Test points are fabricated copper and have no purchased BOM/CPL item.

Battery FAULT flashing red, qualification time, hysteresis and final low-power
shutdown remain firmware requirements. This package does not claim that these
features have been compiled or flashed. Hardware protection is independent of
firmware. 2.6 V is not an approved operating threshold.

Sources: [RAK pinout/reference](https://docs.rakwireless.com/product-categories/wisduo/rak3172-sip/datasheet/),
[JST PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf),
[BQ24074](https://www.ti.com/lit/ds/symlink/bq24074.pdf),
[BQ2970](https://www.ti.com/lit/ds/symlink/bq2970.pdf),
[CN5711](https://www.consonance-elec.com/static/upload/file/20240118/1705572396141832.pdf),
[LED manufacturer drawing](https://datasheet.lcsc.com/datasheet/pdf/d5426a2459f6a55ab5567794ec498386.pdf?productCode=C5137302).
