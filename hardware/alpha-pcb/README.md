# MarketSys alpha PCB

Current engineering candidate: **0.2**, top-access USB-C and power switch.

- `engineering-0.2/README.md`: files, assembly options and review status.
- `engineering-0.2/assembly/top-access-revision.md`: switch behavior and mechanics.
- `MarketSys-alpha-0.2-engineering-package.zip`: complete review handoff.
- `build-sources/rev02/`: generators for this revision. Dependencies remain external.

Revision 0.1 is retained for comparison; do not mix its BOM/CPL with revision 0.2.
Both are engineering candidates, not manufacturing releases. No physical tests
or assembly order have been performed.

For regeneration, install shapely, numpy, Pillow, pymupdf and gerbonara into
`build-sources/tool-libs`; obtain FreeRouting 1.9.0 from its official repository
and run on Java 17. Run build_alpha.py, route the generated DSN into SES, then
refine_power_routes.py, check_routes.py, export_fabrication.py, package_alpha.py.
Check reports must pass before exporting. verify_revision.py additionally
compares to the prior local deliverable or engineering-0.1 when used from this
repository layout. Geometry checks do not replace native ERC/DRC,
RF/power review or physical bring-up. Original component library metadata and
licenses are retained.
