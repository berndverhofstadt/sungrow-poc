#!/usr/bin/env python3
"""
Sungrow SH-RS / SH-RT - EMS / battery control CLI.

*** THIS SCRIPT WRITES TO YOUR INVERTER. READ THIS BEFORE USING IT. ***

Holding registers control real inverter behaviour: switching operating
mode, forcing the battery to charge or discharge, changing SOC limits,
setting export limits. A mistake here can mean unexpected grid export,
unwanted battery cycling, or the inverter refusing to behave as your
utility/contract expects. This is not a place to experiment casually.

Safe usage guidelines:
  - Only write on a genuine state change (e.g. an automation decision),
    never on a polling cadence.
  - Always know what the register's current value is before writing
    (use sungrow_poc_read.py --category control if you add read
    support for the 13000-range holding registers, or check the app).
  - Test one write at a time and confirm the effect before chaining
    automation on top of this.
  - This script requires --i-understand-the-risk AND an interactive
    "yes" confirmation before any write goes out, on purpose.

Requires: pip install pymodbus
"""

import argparse
import sys

from modbus_client import SungrowModbusClient
import registers as reg_catalog

# Named actions mapped to (register name, raw value to write)
ACTIONS = {
    "self-consumption-mode": [("EMS mode selection", 0)],
    "stop-forced-charge-discharge": [
        ("EMS mode selection", 2),
        ("Charge/discharge command", 0xCC),
    ],
    "force-charge": [
        ("EMS mode selection", 2),
        ("Charge/discharge command", 0xAA),
        # Charge/discharge power is set separately via --power
    ],
    "force-discharge": [
        ("EMS mode selection", 2),
        ("Charge/discharge command", 0xBB),
    ],
}

REGISTER_BY_NAME = {r.name: r for r in reg_catalog.HOLDING_REGISTERS}


def main():
    parser = argparse.ArgumentParser(
        description="Sungrow SH-RS/RT EMS/battery control (WRITES to the inverter)"
    )
    parser.add_argument("host", help="WiNet-S2 IP address")
    parser.add_argument("--port", type=int, default=502, help="Modbus TCP port (default 502)")
    parser.add_argument("--unit", type=int, default=1, help="Modbus unit/slave id (default 1)")
    parser.add_argument("action", choices=list(ACTIONS.keys()), help="Action to perform")
    parser.add_argument(
        "--power", type=int, default=None,
        help="Charge/discharge power in W, required for force-charge/force-discharge",
    )
    parser.add_argument(
        "--i-understand-the-risk", action="store_true",
        help="Required flag acknowledging this writes real inverter settings",
    )
    args = parser.parse_args()

    if not args.i_understand_the_risk:
        print(
            "Refusing to run: this script writes to your inverter and can change\n"
            "its real behaviour (operating mode, battery charge/discharge, export\n"
            "limits). Re-run with --i-understand-the-risk once you've read the\n"
            "warnings at the top of this file.",
            file=sys.stderr,
        )
        sys.exit(1)

    steps = list(ACTIONS[args.action])
    if args.action in ("force-charge", "force-discharge"):
        if args.power is None:
            print(f"--power is required for '{args.action}'", file=sys.stderr)
            sys.exit(1)
        steps.append(("Charge/discharge power", args.power))

    print(f"About to write to {args.host}:{args.port} (unit {args.unit}):")
    for reg_name, raw_value in steps:
        print(f"  - {reg_name} = {raw_value}")
    confirm = input("Type 'yes' to proceed: ").strip().lower()
    if confirm != "yes":
        print("Aborted, nothing was written.")
        sys.exit(0)

    try:
        with SungrowModbusClient(args.host, port=args.port, unit_id=args.unit) as client:
            for reg_name, raw_value in steps:
                register = REGISTER_BY_NAME[reg_name]
                client.write(register, raw_value)
                print(f"Wrote {reg_name} = {raw_value}")
    except ConnectionError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    print("Done.")


if __name__ == "__main__":
    main()
