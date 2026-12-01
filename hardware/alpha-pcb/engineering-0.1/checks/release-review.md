# Release review

This is a concrete engineering handoff, not a signed manufacturing release.

Completed checks are in the JSON reports: the routed copper was compared to
actual pad geometry; foreign-net clearances, mounting-hole margins and board
edge margins were checked. Gerber/drill files were read by an independent parser.
These checks do not replace circuit review, native CAD checks or physical tests.

Required before order release:

1. Complete native EasyEDA import of the carrier and all schematic sheets;
   the final filled main board was imported and visually inspected on 2026-12-01.
   The displayed DRC counter alone was not accepted as release verification;
   native ERC/DRC and schematic/PCB reference/net synchronization.
2. Verify the BOM/CPL orientation, through-hole assembly service, drill slots,
   stencil thermal windows and assembly quotes. Compare the full symbol/footprint
   pin mapping to the manufacturer drawings, especially the SiP, LED and USB-C.
3. RF: review the short top-layer coplanar launch and uninterrupted lower return
   copper. The 1.4 mm wide section/0.15 mm ground gap is an initial geometry,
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
