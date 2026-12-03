# dcf77_dcf1
DCF77 time reader for the Neuhold Elektronic DCF1 module (Best.Nr. N0955) connected to a Raspberry Pi.
Neuhold Elektronik: https://www.neuhold-elektronik.at/bausaetze/dcf77-empfangsmodul

# DCF1 to RPI 3B GPIO header
| DCF1 pin | Header pin | Header pin name |
|---|---|---|
| VDD | Pin 1 | 3.3 V |
| GND | Pin 6 | GND |
| DATA | Pin 7 | GPIO4 (BCM4) |
| PON | Pin 9 | GND |

PON to GND keeps the receiver permanently on. Optionally, connect PON to a free GPIO instead: LOW = on, HIGH = off, and a HIGH-to-LOW edge restarts the receiver.

The script reads DATA on GPIO4 (set `DCF_PIN` in the canvas script if you use another pin).

# Antenna alignment
The DCF1 module has a ferrite rod antenna which, according to the datasheet photo, lies parallel to the circuit board along its longer edge. The rod is directional, so orientation matters:

- Horizontal is mandatory. Standing upright, reception is practically zero. The rod must always lie or point horizontally.
- The rod must sit perpendicular to the direction of Mainflingen. A ferrite antenna has its reception maximum broadside to the rod axis and a sharp null when the rod axis points directly at the transmitter. The DCF77 transmitter is located in Mainflingen near Frankfurt. From Austria it lies roughly west-northwest to northwest, depending on your location. Concretely: align the module's long edge (the rod) horizontally, and perpendicular to the imaginary line toward Frankfurt. From Graz that line points at about 320 degrees, so the ideal rod axis runs along the northeast-southwest direction. Since the antenna has a two-sided maximum, the position rotated by 180 degrees works as well.
- Calibrate in practice. Theory gives the starting position, but indoors local interference dominates. Rotate the module slowly, about 45 degrees per minute, and watch the script output. Reception is only truly good when valid minutes with passing parity checks arrive. Only when several minutes decode in a row have you found the optimal position. Position and orientation influence each other, so test both together.
- Environment. The rod needs distance from anything metallic (switch cabinet, metal shelf, rebar in concrete walls, metal cabinets) and from interference sources. Raspberry Pi, power supply, monitor, switched-mode power supplies, LED lamps, chargers and wall adapters interfere heavily at 77.5 kHz. One to two meters of distance from the Pi is sensible, longer data wires are not critical.
- Timing. At night the interference level is often lower, but at the same time the signal can weaken after dark due to interference between the ground wave and the sky wave. If reception does not work during the day, test in the evening too. According to the datasheet the module can need up to 20 minutes for the initial sync anyway.