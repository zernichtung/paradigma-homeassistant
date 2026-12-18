# Working on this repository

This is the maintainer's own copy of the Paradigma Home Assistant integration,
taken from `nussfuellung/paradigma-homeassistant` (GPL-3.0). It is a plain copy,
not a GitHub fork, so pull requests upstream are not possible from here.
Deviations from upstream are logged in `CHANGES.md`, as GPL-3.0 section 5(a)
requires.

## Hard rules

- **The integration must never write to the controller.** `hub.py` has no
  write methods and must not get any. An entity that only displays a state is
  fine; it must not offer a control that writes. This is the owner's explicit
  instruction, not a design preference.
- **Do not change `unique_id` generation.** Renaming entities would orphan the
  owner's registry entries, dashboards and automations.
- **Keep this repository free of the owner's personal data.** It is public on
  GitHub. Plant details, room temperatures, schedules, host names, addresses
  and credentials belong in the private `heizung/` folder next to this clone.

## Conventions

- Code, comments, commit messages and `CHANGES.md` are English. The owner
  writes German; answer him in German.
- `manifest.json` carries a `+local.N` version suffix so the running build is
  identifiable in Home Assistant. Bump it with every change and add a
  `CHANGES.md` section describing what changed and why.
- `hacs.json` deliberately has no `zip_release`, so the marketplace installs
  straight from `main`.

## Write down what you learn

The knowledge here was rebuilt once from a chat log already. Do not let that
happen again.

- Every code change gets a `CHANGES.md` section and a version bump, in the same
  commit. State what changed and *why*, including what was wrong before.
- A register meaning that turns out to differ from the vendor documentation goes
  into `CHANGES.md` as well, with how it was settled.
- Findings about the plant itself — measurements, decisions, settings the owner
  changed — belong in the private `heizung/` folder beside this clone, not here.

If a session ends without either, say so rather than leaving it unsaid.

## Testing

Deploy by copying `custom_components/paradigma/` onto the Home Assistant config
share, then verify with a hash comparison. Do not test through the marketplace:
the push, redownload and restart loop is far too slow for debugging.

Two traps that look like a broken deployment but are not:

- **A config entry reload does not re-import changed Python modules.** After
  copying new code, Home Assistant needs a *full restart*; a reload only re-runs
  `async_setup_entry` against the module already in `sys.modules`, so new
  entities never appear.
- **The controller accepts only one Modbus TCP client at a time.** While Home
  Assistant is polling, a direct probe runs into a TCP timeout although the host
  pings fine. Disable the integration before reading registers directly.

New options added to the config flow do not appear in an existing entry. The
owner has to open the options flow once and tick the new box.

## Register work

The coordinator reads blocks, not single registers — see `BLOCKS` in
`coordinator.py`. Every address a platform reads must be inside a block and
listed in that block's `needs` tuple. After touching either, run:

    python tools/check_blocks.py .

It reports the required addresses, the number of requests per cycle and any
address that no block covers.

The vendor documentation is the reference for register meanings, but **a reading
taken at the plant beats the documentation**. Two documented values are wrong
for this installation, both settled by measurement; `CHANGES.md` records which.
Text extracts of the vendor PDFs, with the full register tables, live in the
private `heizung/doku/` folder.

## Enum sensors

Status and fault sensors are `SensorDeviceClass.ENUM`. Their state machine value
is the **key** (`no_error`, `normal`), never the translated German text. Any
automation or template that compares against the display text will silently
never match.
