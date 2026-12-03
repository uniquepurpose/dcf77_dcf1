#!/usr/bin/env python3
"""
Version 1.1
DCF77 time reader for the Neuhold DCF1 module (Best.Nr. N0955)
connected to a Raspberry Pi 3B.

Wiring (physical header pins):
  VDD  -> Pin 1  (3.3 V)
  GND  -> Pin 6  (GND)
  DATA -> Pin 7  (GPIO4, BCM numbering)
  PON  -> Pin 9  (GND)  -> receiver permanently enabled
           (or to a free GPIO driven LOW; HIGH powers the receiver down,
            a HIGH->LOW edge restarts the receiver - useful to reset it)

Signal (see manual):
  DATA = LOW  while carrier amplitude is at maximum (idle)
  DATA = HIGH while carrier amplitude is reduced (bit transmission)
    HIGH ~100 ms -> bit 0
    HIGH ~200 ms -> bit 1
    no pulse during a second -> second 59, end of minute

The module needs up to 20 minutes to lock onto the signal.
Keep the ferrite antenna away from the Pi, its power supply,
monitors and other noise sources; reception near a running
Raspberry Pi can be poor.

Usage:  python3 dcf77.py
        python3 dcf77.py --debug    (verbose: raw pulse measurements)
        (run as root only if you also want to set the system clock)
"""

import sys
import time
from datetime import datetime

try:
    import RPi.GPIO as GPIO
except ImportError:
    sys.exit("RPi.GPIO not found. Install with: sudo apt install python3-rpi.gpio")

DCF_PIN = 4        # BCM numbering (physical pin 7)
DEBUG = "--debug" in sys.argv  # verbose mode: print every raw pulse
PULL = GPIO.PUD_OFF  # module drives DATA actively in both states;
                     # its output is a current source/sink (>= 5 uA).
                     # If you see noise on DATA, use PUD_DOWN, and if
                     # levels stay marginal, add an external 470k
                     # pull-down resistor DATA->GND.

SYNC_GAP = 1.5     # LOW longer than this = second 59 (minute boundary)
PULSE_MIN = 0.040   # shorter pulses are glitches
PULSE_MID = 0.150   # threshold between bit 0 (~100 ms) and bit 1 (~200 ms)
PULSE_MAX = 0.300   # longer pulses are noise


def setup():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(DCF_PIN, GPIO.IN, pull_up_down=PULL)


def read_bit():
    """Read one DCF77 second.

    Returns 0, 1, or None (None = no pulse -> second 59 / resync).
    """
    low_start = time.monotonic()
    while GPIO.input(DCF_PIN) == GPIO.LOW:
        time.sleep(0.0005)
        if time.monotonic() - low_start > SYNC_GAP:
            if DEBUG:
                print("  [dbg] LOW > 1.5 s -> gap (minute boundary, or no signal at all)")
            return None
    low = time.monotonic() - low_start
    high_start = time.monotonic()
    while GPIO.input(DCF_PIN) == GPIO.HIGH:
        time.sleep(0.0005)
    duration = time.monotonic() - high_start
    if DEBUG:
        if duration < PULSE_MIN or duration > PULSE_MAX:
            kind = "glitch (invalid width)"
        else:
            kind = "bit 1" if duration > PULSE_MID else "bit 0"
        print(f"  [dbg] LOW {low * 1000:6.0f} ms, HIGH {duration * 1000:6.0f} ms -> {kind}")
    if duration < PULSE_MIN or duration > PULSE_MAX:
        return None  # glitch, force resync
    return 1 if duration > PULSE_MID else 0


def read_minute():
    """Wait for the minute boundary, then collect seconds 0..58.

    Returns a list of 59 bits or None on resync.
    """
    # resync until we see a gap (>= 1.5 s of LOW)
    while read_bit() is not None:
        pass
    if DEBUG:
        print("  [dbg] minute boundary found, collecting seconds 0..58")
    bits = []
    for _ in range(59):
        bit = read_bit()
        if bit is None:
            return None  # gap inside the minute -> resync
        bits.append(bit)
    return bits


def bcd(bits, indices):
    """BCD value, LSB first."""
    return sum(bits[i] << k for k, i in enumerate(indices))


def even_parity(bits, indices, parity_index):
    return (sum(bits[i] for i in indices) + bits[parity_index]) % 2 == 0


def decode(bits):
    """Decode a 59-bit DCF77 minute. Returns datetime or None."""
    if bits[20] != 1:  # start bit must be 1
        return None

    minute = bcd(bits, range(21, 28))
    hour = bcd(bits, range(29, 35))
    day = bcd(bits, range(36, 42))
    month = bcd(bits, range(45, 50))
    year = bcd(bits, range(50, 58))

    if not even_parity(bits, range(21, 28), 28):
        return None
    if not even_parity(bits, range(29, 35), 35):
        return None
    if not even_parity(bits, range(36, 58), 58):
        return None
    if not (0 <= minute <= 59 and 0 <= hour <= 23 and
            1 <= day <= 31 and 1 <= month <= 12):
        return None
    # bits 17/18: 1 = CET / 1 = CEST (both set or both clear = corrupt)
    if bits[17] == bits[18]:
        return None

    now = datetime.now()
    try:
        return datetime(now.year // 100 * 100 + year, month, day, hour, minute)
    except ValueError:
        return None


def main():
    setup()
    print(f"Listening on GPIO{DCF_PIN} (BCM). Waiting for DCF77 signal "
          f"(module may need up to 20 minutes to sync)...")
    consecutive = 0
    try:
        while True:
            bits = read_minute()
            if bits is None:
                print("resync")
                consecutive = 0
                continue
            dcf_time = decode(bits)
            if dcf_time is None:
                print("minute received but parity/plausibility check failed")
                consecutive = 0
                continue

            consecutive += 1
            system_time = datetime.now().replace(second=0, microsecond=0)
            diff = (dcf_time - system_time).total_seconds()
            print(f"DCF77 time: {dcf_time:%Y-%m-%d %H:%M}  "
                  f"(system clock offset: {diff:+.0f} s, "
                  f"{consecutive} valid minute(s) in a row)")

            # To set the system clock, run the script as root and uncomment:
            # os.system(f"date -s '{dcf_time:%Y-%m-%d %H:%M}:00'")
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.cleanup()


if __name__ == "__main__":
    main()