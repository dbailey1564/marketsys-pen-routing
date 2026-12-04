from pathlib import Path
import json,csv,zipfile,hashlib,sys,warnings
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliverable';sys.path.insert(0,str(ROOT.parent/'tool-libs'))
from gerbonara.rs274x import GerberFile
from gerbonara.excellon import ExcellonFile

# Preserve manufacturer order numbers separately from short schematic comments.
for p in (OUT/'assembly').glob('*-BOM.csv'):
 rows=list(csv.DictReader(p.open(encoding='utf-8-sig')))
 for row in rows:
  j=json.loads((ROOT.parent/'library-cache'/(row['LCSC Part #']+'.json')).read_bytes())['result'];attrs=j['dataStr']['head']['c_para']
  row['Manufacturer Part']=attrs.get('Manufacturer Part',j['title']);row['Manufacturer']=attrs.get('Manufacturer','')
 with p.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# Use another application's parser to catch malformed fabrication output.
parsed=[]
for p in sorted((OUT/'fabrication-review').rglob('*')):
 if not p.is_file():continue
 if p.suffix.lower() not in ['.gtl','.gbl','.gts','.gbs','.gtp','.gto','.gko','.drl']:continue
 with warnings.catch_warnings(record=True) as ww:
  g=ExcellonFile.open(p) if p.suffix=='.drl' else GerberFile.open(p)
  bounds=g.bounding_box();parsed.append({'file':str(p.relative_to(OUT)),'objects':len(g.objects),'bounds_mm':bounds,'warnings':[str(z.message) for z in ww]})
(OUT/'checks'/'fabrication-parser-check.json').write_text(json.dumps(parsed,indent=2))

(OUT/'README.md').write_text('''# MarketSys alpha PCB engineering package — 0.2

This package contains the main PCB and a separate LED carrier for mounting at
90 degrees by cable. Enclosure, battery enclosure, cell and antenna cable are
outside the assembled-PCB order. The enclosure is a separate OrcaSlicer task.

**Status: engineering review, not approved for ordering.** The independent copper
checks and fabrication parser reports are included. Native EasyEDA electrical/
design-rule checks, schematic-to-board synchronization, placement rotations,
RF impedance/return-path review and circuit bring-up must be signed off before
calling this a manufacturing release. No prototype has been assembled or tested.

## Top access and power switch

The main PCB coordinates have been rotated by 180 degrees. Install it with its
marked ENCLOSURE TOP edge toward the antenna/top
face. USB-C and SW_POWER share that edge. OFF clamps regulator EN to ground,
shutting down the node while leaving USB charging and USB UART supply available.
The switch is not a cell disconnect; protection and charger quiescent current
remain, and USB may still enumerate with the node off. SW_POWER pin 2 is EN,
pin 1 is GND (OFF), pin 3 unconnected (ON); pins 4/5 are case anchors at GND.
The enclosure switch slot and USB cutout must match the new orientation.
The switch actuator projects beyond the PCB top edge; verify part tolerances and
travel against the enclosure. Verify the detent-to-contact relationship before
adding OFF/ON labels to the enclosure; the PCB is labeled POWER.

## Files

- `schematic/`: six main-board sheets plus a separate LED-carrier sheet, EasyEDA Standard JSON.
- `pcb/*-filled.json`: editable boards with routed copper and explicit copper fill.
- `pcb/*-routed.json`: the same routed boards before fill, useful for editing/rebuilding pours.
- `pcb/*-layout-preview.png`: actual pad/trace placement previews, not dimensional 3D models.
- `assembly/*-BOM.csv`: populated parts with LCSC identifiers; no battery, external cable or DNP parts.
- `assembly/*-CPL.csv`: top-side placement coordinates; verify assembler zero-angle conventions.
- `assembly/*-DNP.csv`: configuration resistors which must not be fitted by default.
- `fabrication-review/`: two-layer Gerber, stencil and plated/nonplated drill/slot sets.
- `checks/`: pin/net assignments, copper connectivity/clearance and independent file-parsing results.
- `library/`: actual downloaded symbols/footprints, with original source metadata retained.

Open the main board and sheets 01–06 in one EasyEDA Standard project. Open the
carrier and sheet 07 in a separate project. Do not update either PCB from a
combined main-plus-carrier netlist. Import through File > Open > EasyEDA.
Use `MarketSys-alpha-main-import.zip` and `MarketSys-alpha-led-import.zip`
for the source-document sets. These are import bundles, not cloud project IDs.

The main board is 64 x 64 mm; LED carrier 20 x 22 mm. Proposed fabrication:
two copper layers, 1.6 mm FR-4, 1 oz copper, solder mask both sides, ENIG finish.
Four 2.7 mm main mounting holes and two carrier holes are included. Mechanical
dimensions are alpha choices; check against the enclosure before purchasing.

## Population and supply

The main board includes the bare US915 SiP, USB-C/UART, isolated serial domain,
charger/power path, cell-protection IC/FETs, buck-boost regulator, LED source,
three SMD switching FETs, switched battery sensing and keyed service connectors.
The carrier contains the LED and its matching four-pin connector.

All populated purchased parts have LCSC identifiers. This is not a live stock
reservation or price quote. Confirm procurement/assembly availability, including
through-hole connectors, with the assembler. No order or payment was submitted.

Library geometry source: **JLCEDA/EasyEDA Official Library**,
https://lceda.cn/ and https://easyeda.com. Original library metadata is supplied.
''')

(OUT/'assembly'/'connections-and-population.md').write_text('''# Alpha connections and population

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
''')

(OUT/'checks'/'release-review.md').write_text('''# Release review

This is a concrete engineering handoff, not a signed manufacturing release.

Completed checks are in the JSON reports: the routed copper was compared to
actual pad geometry; foreign-net clearances, mounting-hole margins and board
edge margins were checked. Gerber/drill files were read by an independent parser.
These checks do not replace circuit review, native CAD checks or physical tests.

Required before order release:

1. Complete native EasyEDA import of the carrier and all schematic sheets;
   revision 0.2 native import and electrical checks remain pending.
   A prior revision imported successfully; that does not verify this revision;
   native ERC/DRC and schematic/PCB reference/net synchronization.
2. Verify the BOM/CPL orientation, through-hole assembly service, drill slots,
   stencil thermal windows and assembly quotes. Compare the full symbol/footprint
   pin mapping to the manufacturer drawings, especially the SiP, LED and USB-C.
3. RF: review the short top-layer coplanar launch and uninterrupted lower return
   copper. The 1.4 mm wide section/0.25 mm ground gap is an initial geometry,
   not a measured 50-ohm certification. Obtain stackup-specific impedance review.
4. Power: check current-carrying necks, switching loops, effective ceramic
   capacitance, inductor saturation, thermal copper and charge behavior under
   system load. Generic connectivity routing alone does not establish performance.
5. Select the cell/NTC/harness and match protection/charging limits; verify
   battery-removal, low-voltage and USB insertion cases on current-limited power.
6. Bring-up: rails first with LED disabled; then SWD identity/bootloader, USB
   enumeration/UART isolation, individual color current/temperature, RF link,
   battery sensing and new low-battery firmware behavior.

No physical board tests, FCC/RF certification, USB compliance, firmware upload,
manufacturing order or payment has been performed as part of this package.
''')

# Each import archive contains only that PCB and its associated schematic sheets.
for board in ('main','led'):
 with zipfile.ZipFile(ROOT/f'MarketSys-alpha-{board}-import.zip','w',zipfile.ZIP_DEFLATED) as z:
  p=OUT/'pcb'/f'MarketSys-alpha-{board}-filled.json';z.write(p,p.name)
  for p in sorted((OUT/'schematic').glob('*.json')):
   if (p.name.startswith('07-'))==(board=='led'):z.write(p,p.name)
manifest=[]
for p in sorted(OUT.rglob('*')):
 if p.is_file() and p.name!='manifest.json':manifest.append({'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(ROOT/'MarketSys-alpha-0.2-engineering-package.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in OUT.rglob('*'):
  if p.is_file():z.write(p,p.relative_to(OUT))
 for p in ROOT.glob('MarketSys-alpha-*-import.zip'):z.write(p,p.name)
with zipfile.ZipFile(ROOT/'MarketSys-alpha-0.2-engineering-package.zip') as z:assert z.testzip() is None
print('Packaged',len(manifest),'files. Independent parser checked',len(parsed),'Gerber/drill files.')
print('Package is engineering review only; see release-review.md for explicit release gates.')
