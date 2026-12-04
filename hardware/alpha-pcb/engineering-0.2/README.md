# MarketSys alpha PCB engineering package — 0.2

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
