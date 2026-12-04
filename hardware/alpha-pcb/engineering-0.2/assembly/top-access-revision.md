# Alpha 0.2: top access and charging while OFF

USB-C center is x=54, y=5 mm. SW_POWER center is x=22, y=2.5 mm.
Coordinates are viewed from the component side, origin at upper left; the
marked ENCLOSURE TOP edge is y=0. Both openings face that edge. Main-board
size stays 64 x 64 mm; mounting-hole locations remain unchanged.

The complete main layout is rotated 180 degrees, including pad orientation
and power loops. Nonpolygon pad rotations are now explicitly honored by the
independent geometry model. The RF connector approach was adjusted to clear
its ground pads; stackup-specific RF review remains required. The RF connector is reached with the antenna pigtail;
the enclosure antenna remains on top. The LED connector is now near the bottom.
The LED carrier is unchanged.

SW_POWER uses SHOU HAN SK12D07VG3, LCSC C431547. Pin 2 is REG_EN,
pin 1 GND, pin 3 unused; case anchors 4/5 connect to GND. OFF closes 2-1,
forcing the TPS63031 into shutdown. ON releases that connection; the existing
100k resistor pulls EN up. The switch carries enable current, not load current.
The charger, protection, and battery connection are unchanged. This is neither
a physical battery disconnect nor firmware sleep. Battery quiescent draw remains.

The LED driver is still supplied by SYS, but its enable pulldown and GPIO gate
pulldowns leave the LED off when the 3.3 V node supply shuts down. USB-UART
power remains independent; its isolation buffers prevent UART back-powering
in the normal USB configuration. Verify shutdown, USB insertion and charging
on the first assembled board; no physical measurements are claimed here.

Use POWER on the PCB. Confirm the actuator detent/contact relationship on the
actual switch before labeling OFF/ON on the enclosure. Its actuator extends
beyond the top board edge; reserve actuator travel and plug clearance in the
housing. Cutout dimensions remain subject to the selected part drawing/tolerance.

Sources:
- TPS63031: https://www.ti.com/lit/ds/symlink/tps63031.pdf
- Switch: https://www.lcsc.com/product-detail/C431547.html
- Charger: https://www.ti.com/lit/ds/symlink/bq24074.pdf
