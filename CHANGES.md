# Changes against upstream

This repository is a modified copy of
[nussfuellung/paradigma-homeassistant](https://github.com/nussfuellung/paradigma-homeassistant).
As required by GPL-3.0 section 5(a), the modifications are listed here.

Base: upstream `main` at commit `3cb967e` (version 2.6.4).

## 2026-12-14 — block reads instead of one request per register

Upstream polled the controller with one Modbus request per register: the sensor
coordinator looped over all ~45 sensor definitions every cycle, and `number`,
`switch`, `select` and `water_heater` each polled on their own on top of that.
Every one of those requests was serialised through the hub's lock.

- New `custom_components/paradigma/coordinator.py`: a single `ParadigmaCoordinator`
  reads the register map as contiguous blocks — **6 requests per cycle instead of
  ~63** (4 if neither solar nor a heat pump is configured), all in one executor job.
  Blocks that depend on optional hardware (solar input 36, unit 2 for the heat pump)
  are skipped when the component is disabled, so no request runs into a timeout.
  If a block read fails, its registers are read individually right away; after three
  such failures the block stays on single reads and that is logged once.
- `__init__.py` creates the coordinator and stores it in `hass.data` (previously the
  hub was stored). Setup now waits for the first poll, so an unreachable controller
  makes Home Assistant retry the setup instead of creating dead entities.
- `sensor.py`: the per-register coordinator moved out; values now come from
  `get_register()` / `get_u32()`. Sensor definitions and scaling are unchanged.
- `number.py`, `switch.py`, `select.py`, `water_heater.py`: now `CoordinatorEntity`
  with `should_poll = False`. They no longer read on their own; writes are applied
  optimistically and then confirmed by a refresh. `number` no longer fetches the
  limit registers (holding 10/11) separately — they come from the block.
- Reads for unit 1 now use the configured `slave_id` consistently. Upstream mixed
  this: sensors read unit 1 literally while switches used the configured id. With
  the default `slave_id = 1` nothing changes.
- `switch` now raises an error when a write fails instead of silently ignoring it,
  like `number` already did.

Unchanged on purpose: register addresses, scaling factors, status mappings, and the
write logic of the water heater (coil 4 on / coil 5 off, `current_operation` still
tracked locally rather than read back).

## 2026-12-14 — repository setup

- `hacs.json`: removed `zip_release` and `filename`. Upstream ships a `paradigma.zip`
  release asset built by `.github/workflows/release.yml`; this copy publishes no GitHub
  releases, so HACS has to install the current state of the `main` branch instead.
- `custom_components/paradigma/manifest.json`:
  - `version` set to `2.6.4+local.1` to make the running build identifiable in Home Assistant.
  - `documentation`, `issue_tracker` and `codeowners` point at this copy.
- `README.md`: notice that this is a modified GPL-3.0 copy, badges repointed, and the
  marketplace install steps replaced with custom-repository instructions.
