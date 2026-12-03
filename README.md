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

# Script outputs explained
The script prints three kinds of lines:

1. Startup line:
```
Listening on GPIO4 (BCM). Waiting for DCF77 signal (module may need up to 20 minutes to sync)...
```
Printed once after GPIO initialization. Confirms the script is running and which pin it reads.

2. Status lines while there is no valid time yet:
```
resync
```
The script saw a gap or a glitch inside a minute, so the collected bits are incomplete and it starts over searching for the minute boundary (the second-59 gap). A few `resync` lines after startup are normal.

```
minute received but parity/plausibility check failed
```
All 59 bits arrived, but the decode failed: the start bit (bit 20) was not 1, one of the three parity checks (minute, hour, date) failed, the CET/CEST flags were both set or both clear, or the decoded values were implausible, for example minute 60. This means the signal was disturbed during that minute. Both status lines also reset the "valid minutes in a row" counter.

3. The result line, printed once per successfully decoded minute:
```
DCF77 time: 2026-12-03 11:19  (system clock offset: +12 s, 3 valid minute(s) in a row)
```
Three parts:
- `DCF77 time`: the time decoded from the signal. This is the time of the minute that starts right after the second-59 gap, so it is the current minute. It is already local time (CET or CEST), because DCF77 transmits local time.
- `system clock offset`: the difference in seconds between the decoded DCF77 time and the Pi's system clock, rounded to whole seconds. A positive value means the Pi clock is behind DCF77, negative means it is ahead. This tells you at a glance whether the Pi clock is off and by how much.
- `valid minute(s) in a row`: how many consecutive minutes passed all parity checks. One valid minute can still be a coincidence; a rising count means stable reception and lets you trust the displayed time.

The script prints one such line per minute. There is no other output unless you interrupt it with Ctrl+C, which ends the loop and cleans up the GPIO configuration.

# Antenna alignment
The DCF1 module has a ferrite rod antenna which, according to the datasheet photo, lies parallel to the circuit board along its longer edge. The rod is directional, so orientation matters:

- Horizontal is mandatory. Standing upright, reception is practically zero. The rod must always lie or point horizontally.
- The rod must sit perpendicular to the direction of Mainflingen. A ferrite antenna has its reception maximum broadside to the rod axis and a sharp null when the rod axis points directly at the transmitter. The DCF77 transmitter is located in Mainflingen near Frankfurt. From Austria it lies roughly west-northwest to northwest, depending on your location. Concretely: align the module's long edge (the rod) horizontally, and perpendicular to the imaginary line toward Frankfurt. From Graz that line points at about 320 degrees, so the ideal rod axis runs along the northeast-southwest direction. Since the antenna has a two-sided maximum, the position rotated by 180 degrees works as well.
- Calibrate in practice. Theory gives the starting position, but indoors local interference dominates. Rotate the module slowly, about 45 degrees per minute, and watch the script output. Reception is only truly good when valid minutes with passing parity checks arrive. Only when several minutes decode in a row have you found the optimal position. Position and orientation influence each other, so test both together.
- Environment. The rod needs distance from anything metallic (switch cabinet, metal shelf, rebar in concrete walls, metal cabinets) and from interference sources. Raspberry Pi, power supply, monitor, switched-mode power supplies, LED lamps, chargers and wall adapters interfere heavily at 77.5 kHz. One to two meters of distance from the Pi is sensible, longer data wires are not critical.
- Timing. At night the interference level is often lower, but at the same time the signal can weaken after dark due to interference between the ground wave and the sky wave. If reception does not work during the day, test in the evening too. According to the datasheet the module can need up to 20 minutes for the initial sync anyway.