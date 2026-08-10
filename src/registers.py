"""
Register catalog for Sungrow SH-RS / SH-RT hybrid inverters.

Source: Sungrow "Communication Protocol of Residential Hybrid Inverter"
V1.1.5 (official manufacturer document, supplied via Sungrow support).

All addresses below are the *protocol* addresses as printed in that
document. Per the doc: "Communication address = protocol address - 1".
The client module (modbus_client.py) applies that -1 offset for you -
always use the protocol address (i.e. the numbers in this file, which
match the numbers in the PDF) everywhere else in the codebase.

Two register types exist on these inverters, and they use different
Modbus function codes:
  - READ_REGISTERS  -> function code 0x04 (read input registers)
  - HOLDING_REGISTERS -> function codes 0x03 / 0x06 / 0x10 (read/write)

Holding registers are WRITABLE and can change inverter behaviour
(operating mode, forced charge/discharge, SOC limits, export limits).
Treat writes with care - see control_sh5_0rs.py and its warnings.
"""

from dataclasses import dataclass, field
from typing import Optional

# The register addresses, scaling, and behaviour below are transcribed
# from this exact document version and have been field-validated only
# against the model listed here. Other SH-RS/RT/T models are included
# in the catalog per the official doc (see DEVICE_TYPE_CODES), but
# haven't been confirmed against real hardware - see CONTRIBUTING.md
# if you can verify one.
PROTOCOL_DOC_VERSION = "V1.1.5"
VALIDATED_MODEL = "SH5.0RS"
VALIDATED_GATEWAY = "WiNet-S2"


@dataclass
class Register:
    name: str
    address: int          # protocol address, per the Sungrow doc
    count: int             # number of 16-bit registers (1 or 2)
    signed: bool
    scale: float
    unit: str
    category: str
    note: str = ""
    models: Optional[list] = field(default=None)  # None = all known SH-RS/RT models
    verified: bool = False  # confirmed against real hardware, not just transcribed from the doc


# ---------------------------------------------------------------------------
# Read-only registers (function code 0x04) - section 3.1 of the protocol doc
# ---------------------------------------------------------------------------

READ_REGISTERS = [
    # --- device info ---
    Register("Device type code", 5000, 1, False, 1, "", "device_info",
             note="Look up in DEVICE_TYPE_CODES below", verified=True),
    Register("Nominal output power", 5001, 1, False, 0.1, "kW", "device_info", verified=True),
    Register("Output type", 5002, 1, False, 1, "", "device_info",
             note="0=Single phase, 1=3P4L, 2=3P3L", verified=True),

    # --- PV production ---
    Register("Inside temperature", 5008, 1, True, 0.1, "degC", "diagnostics", verified=True),
    Register("MPPT1 voltage", 5011, 1, False, 0.1, "V", "production", verified=True),
    Register("MPPT1 current", 5012, 1, False, 0.1, "A", "production", verified=True),
    Register("MPPT2 voltage", 5013, 1, False, 0.1, "V", "production", verified=True),
    Register("MPPT2 current", 5014, 1, False, 0.1, "A", "production", verified=True),
    Register("MPPT3 voltage", 5015, 1, False, 0.1, "V", "production",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS - this model likely only "
                  "has 2 physical MPPT trackers despite the doc not restricting this register by model"),
    Register("MPPT3 current", 5016, 1, False, 0.1, "A", "production",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS - see MPPT3 voltage note"),
    Register("Total DC power (PV production)", 5017, 2, False, 1, "W", "production", verified=True),
    Register("MPPT4 voltage", 5115, 1, False, 0.1, "V", "production",
             models=["SH8.0RS", "SH10RS"],
             note="Illegal Data Address on SH5.0RS as expected (not listed for this model)"),
    Register("MPPT4 current", 5116, 1, False, 0.1, "A", "production",
             models=["SH8.0RS", "SH10RS"],
             note="Illegal Data Address on SH5.0RS as expected (not listed for this model)"),

    # --- grid / AC side ---
    Register("Reactive power", 5033, 2, True, 1, "var", "grid", verified=True),
    Register("Power factor", 5035, 1, True, 0.001, "", "grid", verified=True),
    Register("Grid frequency", 5036, 1, False, 0.01, "Hz", "grid",
             note="Doc lists this as 0.1Hz scale, but that produces implausible ~500Hz "
                  "readings on real hardware. Cross-checked against Backup frequency "
                  "(5734, correctly 0.01Hz scale) on the same unit at the same moment - "
                  "0.01Hz is very likely the correct scale despite what the doc says."),
    Register("Grid frequency (high precision)", 5242, 1, False, 0.01, "Hz", "grid",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS - added in protocol v1.1.0, "
                  "may not be exposed on this gateway/firmware"),
    Register("Meter Phase A active power", 5603, 2, True, 1, "W", "grid",
             note="Only populated if inverter has its own meter", verified=True),
    Register("Meter Phase B active power", 5605, 2, True, 1, "W", "grid",
             note="Only populated if inverter has its own meter", verified=True),
    Register("Meter Phase C active power", 5607, 2, True, 1, "W", "grid",
             note="Only populated if inverter has its own meter", verified=True),

    # --- battery (populate 0/absent until a battery is fitted) ---
    Register("Battery power - wide range", 5214, 2, True, 1, "W", "battery",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS with no battery fitted - "
                  "may require a physical BDC/battery to be present to be addressable"),
    Register("BDC rated power", 5628, 1, False, 100, "W", "battery", verified=True),
    Register("Battery current (wide range)", 5631, 1, True, 0.1, "A", "battery",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS with no battery fitted - see Battery power - wide range note"),
    Register("Max. charging current (BMS)", 5635, 1, False, 1, "A", "battery", verified=True),
    Register("Max. discharging current (BMS)", 5636, 1, False, 1, "A", "battery", verified=True),
    Register("Battery capacity (high precision)", 5639, 1, False, 0.01, "kWh", "battery",
             note="Illegal Data Address via WiNet-S2 on SH5.0RS with no battery fitted - see Battery power - wide range note"),

    # --- backup / off-grid ---
    Register("Phase A backup power", 5723, 1, True, 1, "W", "backup", verified=True),
    Register("Phase B backup power", 5724, 1, True, 1, "W", "backup", verified=True),
    Register("Phase C backup power", 5725, 1, True, 1, "W", "backup", verified=True),
    Register("Total backup power", 5726, 2, True, 1, "W", "backup", verified=True),
    Register("Backup frequency", 5734, 1, False, 0.01, "Hz", "backup", verified=True),

    # --- daily / lifetime PV energy ---
    Register("Daily PV Generation", 13002, 1, False, 0.1, "kWh", "production",
             note="Pure PV yield today - matches the app's daily figure", verified=True),
    Register("Total PV Generation (lifetime)", 13003, 2, False, 0.1, "kWh", "production", verified=True),

    # --- load / export (only valid if the inverter has its own meter) ---
    Register("Daily export power from PV", 13005, 1, False, 0.1, "kWh", "self_consumption",
             note="Requires inverter's own meter", verified=True),
    Register("Total export energy from PV (lifetime)", 13006, 2, False, 0.1, "kWh", "self_consumption",
             note="Requires inverter's own meter", verified=True),
    Register("Load power", 13008, 2, True, 1, "W", "self_consumption",
             note="Requires inverter's own meter - reads 0 without one rather than erroring, "
                  "so don't mistake a clean-looking 0 for a real zero-load reading"),
    Register("Export power", 13010, 2, True, 1, "W", "self_consumption",
             note="Requires inverter's own meter - without one this returns the sentinel "
                  "2147483647 (0x7FFFFFFF, 'no data'), not a real wattage. "
                  "modbus_client.read() now detects and rejects this sentinel automatically."),
    Register("Daily direct energy consumption", 13017, 1, False, 0.1, "kWh", "self_consumption",
             note="Electricity used directly from PV, today. Requires inverter's own meter - "
                  "confirmed on real hardware it silently mirrors Daily PV Generation exactly "
                  "when no meter is attached (i.e. it isn't measuring anything, just assuming "
                  "100% self-consumption by default)"),
    Register("Total direct energy consumption (lifetime)", 13018, 2, False, 0.1, "kWh", "self_consumption",
             note="Requires inverter's own meter - see Daily direct energy consumption note"),

    # --- battery telemetry ---
    Register("Battery voltage", 13020, 1, False, 0.1, "V", "battery", verified=True),
    Register("Battery current", 13021, 1, False, 0.1, "A", "battery", verified=True),
    Register("Battery power", 13022, 1, False, 1, "W", "battery", verified=True),
    Register("Battery level (SOC)", 13023, 1, False, 0.1, "%", "battery", verified=True),
    Register("Battery state of health", 13024, 1, False, 0.1, "%", "battery", verified=True),
    Register("Battery temperature", 13025, 1, True, 0.1, "degC", "battery", verified=True),
    Register("Daily battery discharge energy", 13026, 1, False, 0.1, "kWh", "battery", verified=True),
    Register("Total battery discharge energy (lifetime)", 13027, 2, False, 0.1, "kWh", "battery", verified=True),
    Register("Battery capacity", 13039, 1, False, 0.1, "kWh", "battery",
             note="0.1kWh for Li-ion, 1Ah for lead-acid. SH5.0-10.0RT / SH8.0-10RS only",
             models=["SH5.0RT", "SH6.0RT", "SH8.0RT", "SH10RT", "SH8.0RS", "SH10RS"]),
    Register("Daily charge energy", 13040, 1, False, 0.1, "kWh", "battery", verified=True),
    Register("Total charge energy (lifetime)", 13041, 2, False, 0.1, "kWh", "battery", verified=True),

    # --- self-consumption summary ---
    Register("Self-consumption of today", 13029, 1, False, 0.1, "%", "self_consumption",
             note="Inverter's own calculation - confirmed unreliable without a meter: reads "
                  "a flat 100% on real hardware because it's derived from 'Daily direct energy "
                  "consumption', which itself just mirrors PV generation with no meter attached. "
                  "Use your independent meter reader for real self-consumption figures instead."),

    # --- whole-system status ---
    Register("Running state", 13000, 1, False, 1, "", "status",
             note="Bitmask, see RUNNING_STATE below", verified=True),
    Register("Power Flow Status", 13001, 1, False, 1, "", "status",
             note="Bitmask, see POWER_FLOW_BITS below", verified=True),

    # --- grid import/export (only valid if the inverter has its own meter) ---
    Register("Phase A current", 13031, 1, True, 0.1, "A", "grid", verified=True),
    Register("Phase B current", 13032, 1, True, 0.1, "A", "grid", verified=True),
    Register("Phase C current", 13033, 1, True, 0.1, "A", "grid", verified=True),
    Register("Total active power", 13034, 2, True, 1, "W", "grid", verified=True),
    Register("Daily import energy", 13036, 1, False, 0.1, "kWh", "grid",
             note="Requires inverter's own meter", verified=True),
    Register("Total import energy (lifetime)", 13037, 2, False, 0.1, "kWh", "grid",
             note="Requires inverter's own meter", verified=True),
]


# ---------------------------------------------------------------------------
# Holding registers (function codes 0x03 / 0x06 / 0x10) - section 3.2
# WRITABLE. See control_sh5_0rs.py for the guarded write path.
# ---------------------------------------------------------------------------

HOLDING_REGISTERS = [
    Register("Start/Stop", 13000, 1, False, 1, "", "control",
             note="0xCF=Start, 0xCE=Stop"),
    Register("EMS mode selection", 13050, 1, False, 1, "", "control",
             note="0=Self-consumption (default), 2=Forced mode, 3=External EMS, 4=VPP"),
    Register("Charge/discharge command", 13051, 1, False, 1, "", "control",
             note="0xAA=Charge, 0xBB=Discharge, 0xCC=Stop. Only used in Forced mode."),
    Register("Charge/discharge power", 13052, 1, False, 1, "W", "control",
             note="0-5000W on SH3.0-6.0RS; 0-100% of BDC rated power on SH5.0-10.0RT"),
    Register("Max. SOC", 13058, 1, False, 0.1, "%", "control", note="Range 50.0-100.0"),
    Register("Min. SOC", 13059, 1, False, 0.1, "%", "control", note="Range 0.0-50.0"),
    Register("Export power limitation", 13074, 1, False, 1, "W", "control"),
    Register("Off-grid option", 13075, 1, False, 1, "", "control",
             note="0x55=Disable, 0xAA=Enable"),
    Register("External EMS heartbeat", 13080, 1, False, 1, "s", "control",
             note="Range 0-1000, default 20s. Required if EMS mode = External EMS"),
]


# ---------------------------------------------------------------------------
# Appendix lookup tables
# ---------------------------------------------------------------------------

# Appendix 4.1 - Running state (not exhaustive, most relevant subset).
# NOTE: the source document lists some states with two alternate codes
# (older/newer firmware revisions) in a format that didn't extract
# cleanly; this table is a best-effort simplification. If you find a
# mismatch against your inverter's actual behaviour, please contribute
# a correction.
RUNNING_STATE = {
    0x0000: "Running", 0x0040: "Running",
    0x0041: "Off-grid Charge",
    0x0200: "Update Failed",
    0x0400: "Running in maintain mode",
    0x0800: "Running in forced mode",
    0x1000: "Running in off-grid mode",
    0x1111: "Uninitialized",
    0x0010: "Initial standby",
    0x0002: "Shutdown",
    0x0008: "Standby",
    0x0004: "Emergency Stop",
    0x0020: "Startup",
    0x2000: "Open loop",
    0x4000: "Running in External EMS mode",
    0x4001: "Emergency Charging Operation",
    0x0100: "Fault",
    0x0001: "Stop",
    0x8100: "Derating Running",
    0x8200: "Dispatch Running",
    0x9100: "Warn Run",
}

# Appendix 4.2 - Power Flow Status (bitmask, register 13001)
POWER_FLOW_BITS = {
    0: "PV power generating",
    1: "Battery charging",
    2: "Battery discharging",
    3: "Load is active power",
    4: "Feeding power into the grid",
    5: "Importing power from the grid",
    7: "Power generated from Load (refitting system)",
}

# Appendix 4.6 - Device type codes (register 5000)
DEVICE_TYPE_CODES = {
    0x0D17: "SH3.0RS", 0x0D0D: "SH3.6RS", 0x0D18: "SH4.0RS",
    0x0D0F: "SH5.0RS", 0x0D10: "SH6.0RS",
    0x0D1A: "SH8.0RS", 0x0D1B: "SH10RS",
    0x0E00: "SH5.0RT", 0x0E01: "SH6.0RT", 0x0E02: "SH8.0RT", 0x0E03: "SH10RT",
    0x0E10: "SH5.0RT-20", 0x0E11: "SH6.0RT-20", 0x0E12: "SH8.0RT-20", 0x0E13: "SH10RT-20",
    0x0E0C: "SH5.0RT-V112", 0x0E0D: "SH6.0RT-V112", 0x0E0E: "SH8.0RT-V112", 0x0E0F: "SH10RT-V112",
    0x0E08: "SH5.0RT-V122", 0x0E09: "SH6.0RT-V122", 0x0E0A: "SH8.0RT-V122", 0x0E0B: "SH10RT-V122",
    0x0E20: "SH5T-V11", 0x0E21: "SH6T-V11", 0x0E22: "SH8T-V11", 0x0E23: "SH10T-V11",
    0x0E24: "SH12T-V11", 0x0E25: "SH15T-V11", 0x0E26: "SH20T-V11", 0x0E28: "SH25T-V11",
}


def by_category(registers, category):
    return [r for r in registers if category in ("all", r.category)]


CATEGORIES = sorted(set(r.category for r in READ_REGISTERS))
