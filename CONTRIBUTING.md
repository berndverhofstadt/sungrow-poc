# Contributing

This started as a proof-of-concept for a single inverter (SH5.0RS via a
WiNet-S2 module) and is shared in case it's useful to others with the
same or similar Sungrow hybrid inverters. Contributions are welcome,
especially from owners of other SH-RS/RT/T models who can confirm or
correct register behaviour.

## Ways to help

- **Confirm register values on your model.** The `models` field on a
  `Register` in `registers.py` is `None` (meaning "assumed to apply to
  all SH-RS/RT models") unless the source doc restricted it. If you
  find a register behaves differently (or not at all) on your model,
  please open an issue or PR with the correction. The `verified` flag
  on each `Register` should stay `False` until someone has actually
  confirmed it against real hardware (not just checked it matches the
  doc) - flip it to `True` in your PR and mention which model/gateway
  you tested on.
- **Add missing registers.** The official protocol doc covers more
  than what's included here (fault/alarm bitmasks, timing-mode load
  control, additional holding registers for advanced charging
  schedules, etc.) - PRs adding these to `registers.py` are welcome.
  Please reference the register's protocol address and section from
  the doc in your PR description.
- **Fix the `RUNNING_STATE` table.** This was transcribed from an
  OCR'd copy of the protocol doc and some of the state codes were
  ambiguous in the source. If your inverter reports a state that
  doesn't match what's listed, please report the raw hex value and
  what the app/inverter display was actually showing.
- **Report WiNet-S2 gateway restrictions.** Not every register in the
  official protocol doc is actually reachable over the WiNet-S2's
  Modbus TCP gateway (some are RS485-only, or throw "Illegal Data
  Address"). If you find one that's blocked (or one that we've marked
  as blocked but isn't on your firmware), let us know.

## Ground rules for PRs touching `control_sh5_0rs.py` or any write path

Because this touches real inverter hardware and battery behaviour:

- New write actions must default to the safest reasonable state and
  must NOT remove the `--i-understand-the-risk` flag or the
  interactive confirmation prompt.
- Don't add automatic retry/polling around writes. Writes should
  happen once, deliberately, per invocation.
- Document the register's valid range and what happens outside it, if
  known.

## Style

- Keep `registers.py` as the single source of truth for register
  metadata - don't hardcode addresses elsewhere.
- Prefer small, focused PRs (e.g. "add BMS fault registers") over
  large restructures.
