# Controller USB UART selection notes

November29,2026. Planning only: no hardware, wiring or firmware change authorized or performed. Continue using the existing DAPLink for the engineer's integration setup.

Recommended candidate for a permanent PCB: WCH CH340C, LCSC C84681, SOP16 with1.27mm lead pitch, integrated clock (no external crystal), 3.3V or5V operation, up to2Mbps. Use a properly designed3.3V implementation for the RAK UART. Alternative: CH340N, LCSC C2977777, SOP8 with the same lead pitch and integrated clock; smaller footprint. Both are bare ICs, not complete USB adapters.

Indicative indexed LCSC pricing gathered November29: CH340C $0.6114 quantity1/$0.521 quantity10; CH340N $0.6833 quantity1/$0.5897 quantity10. These are not live checkout quotes and exclude connector, regulator, protection, passives and shipping. Recheck availability/pricing before BOM selection. CH340C is a recommendation based on price and accessible package, not an exhaustive lowest-cost comparison.

Future circuit needs USB connector, bridge, correct decoupling/V3 connections from WCH reference circuit,3.3V supply, USB protection and power-path consideration. Bridge TX to RAK PA3; RX from PA2; common ground. Do not apply USB5V to the RAK3V3 rail. USB-C implementation will also need appropriate CC termination. Retain SWD access for programming/debugging.

Sources:
- https://www.lcsc.com/product-detail/C84681.html
- https://www.lcsc.com/product-detail/C2977777.html
- https://www.lcsc.com/product-image/C2977777.html
- WCH CH340 datasheet: https://datasheet.lcsc.com/datasheet/pdf/e2f14e51aaa60c793f1f0cbc8a5d5faa.pdf?productCode=C84681
