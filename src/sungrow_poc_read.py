#!/usr/bin/env python3
"""
Sungrow SH-RS / SH-RT - read-only Modbus TCP CLI.

Single connect -> read -> disconnect run (no polling loop by design -
see modbus_client.py for why). Use this to validate values against the
Sungrow app, or as a one-shot read from a cron job / external scheduler
if you build your own polling on top of it.
"""

import argparse
import sys

from modbus_client import SungrowModbusClient
import registers as reg_catalog


def format_status(name, value):
    if name == "Running state":
        return reg_catalog.RUNNING_STATE.get(int(value), f"Unknown (0x{int(value):04X})")
    if name == "Power Flow Status":
        bits = int(value)
        active = [label for bit, label in reg_catalog.POWER_FLOW_BITS.items() if bits & (1 << bit)]
        return ", ".join(active) if active else "None"
    if name == "Device type code":
        return reg_catalog.DEVICE_TYPE_CODES.get(int(value), f"Unknown (0x{int(value):04X})")
    return None


def main():
    parser = argparse.ArgumentParser(description="Sungrow SH-RS/RT Modbus TCP reader")
    parser.add_argument("host", help="WiNet-S2 IP address")
    parser.add_argument("--port", type=int, default=502, help="Modbus TCP port (default 502)")
    parser.add_argument("--unit", type=int, default=1, help="Modbus unit/slave id (default 1)")
    parser.add_argument(
        "--category",
        default="all",
        choices=["all"] + reg_catalog.CATEGORIES,
        help="Only read registers in this category (default: all)",
    )
    args = parser.parse_args()

    to_read = reg_catalog.by_category(reg_catalog.READ_REGISTERS, args.category)

    try:
        with SungrowModbusClient(args.host, port=args.port, unit_id=args.unit) as client:
            print(f"Connected to {args.host}:{args.port}, unit {args.unit}\n")
            print(f"{'Value':50s} {'Reading':>14s}  Unit")
            print("-" * 80)

            results = client.read_many(to_read)
            for register in to_read:
                value, error = results[register.name]
                if error:
                    print(f"{register.name:50s} {'ERROR':>14s}  ({error})")
                    continue
                decoded_label = format_status(register.name, value)
                if decoded_label is not None:
                    print(f"{register.name:50s} {decoded_label:>14s}")
                else:
                    print(f"{register.name:50s} {value:14.2f}  {register.unit}")
    except ConnectionError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
