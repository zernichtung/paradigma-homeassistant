# Changes against upstream

This repository is a modified copy of
[nussfuellung/paradigma-homeassistant](https://github.com/nussfuellung/paradigma-homeassistant).
As required by GPL-3.0 section 5(a), the modifications are listed here.

Base: upstream `main` at commit `3cb967e` (version 2.6.4).

## 2026-12-16 - one decimal for the flow rates of the fresh water station

Input registers 43 and 44 resolve to 0,1 l/min, but Home Assistant renders the
device class `volume_flow_rate` without decimals unless a sensor says otherwise, so
a reading of 3,4 l/min appeared as 3. The two sensors now carry
`suggested_display_precision = 1`, which users can still override per entity.

## 2026-12-16 - read the fresh water station (SystaExpresso II)

The SystaExpresso II heats the domestic water as it flows through a plate heat
exchanger; there is no hot water store. Its own measurements sit on input registers
40 to 44 (TH-3000 V1.1) and were not read at all, even though the integration already
reported the station's heat meters from holding 23-26.

| sensor | register | unit |
| --- | --- | --- |
| Fresh water station DHW outlet (TWW) | input 41 | 0,1 °C |
| Fresh water station cold water inlet (TKW) | input 42 | 0,1 °C |
| Fresh water station buffer inlet (TSP) | input 40 | 0,1 °C |
| Fresh water station flow rate DHW (VKW) | input 43 | 0,1 l/min |
| Fresh water station flow rate buffer (VSPm) | input 44 | 0,1 l/min |

The five sensors are gated by a new option `expresso_installed`, detected during
setup by probing input 41. They need one additional Modbus request per cycle, since
they lie outside every existing block; a fully equipped installation now reads seven
blocks instead of six.

The two's complement conversion, which so far only ran for temperatures, now also
covers the two flow rates: the documentation types them as int16 as well.

Note that `dhw_temp` (input 3) is the temperature at the top of the buffer, not the
temperature at the tap. With a fresh water station the tap temperature is input 41.

## 2026-12-16 - corrected the boiler status mapping

`STATUS_BOILER` (holding 41) did not match the table "Status Kessel" in the vendor
documentation (TH-3000 V1.1) from value 2 onward, and stopped at 7. The controller
reported 3 while it was heating, which the integration displayed as "Lädt Puffer".

| value | upstream | per documentation |
| --- | --- | --- |
| 2 | `on_heating` | the boiler is heating domestic hot water |
| 3 | `loading_buffer` | the boiler is on for the heating circuit |
| 4 | `blocked` | blocked by the wood boiler |
| 5 | `cooling_hp` | blocked by the Wodtke pellet stove |
| 6 | `combi_dhw` | blocked, outdoor temperature above the heating limit |
| 7 | `ww_prep` | heat pump is cooling |
| 8-13 | missing | combi boiler DHW, the three slave states, minimum runtime, cascade start delay |

The mapping now covers 0 to 13 with keys named after the documented meanings, and the
state translations follow. Verified on a real installation: value 3 appears while the
boiler heats, matching the documentation.

The other status tables were checked against the same document at the same time.
Heating circuit (36-38), domestic hot water (34), circulation (35), solar (39) and
the Wodtke pellet stove (42) are correct. Still wrong, but inert on this
installation and therefore left alone for now: `STATUS_POOL` (holding 40 defines only
0, 3, 4, 7 and 12 to 15, which the current mapping does not reflect) and value 6 of
`STATUS_WOOD` (holding 43 ends at 6, "pump PKH switched on briefly", while the
mapping calls 6 `shutdown` and invents a 7).

## 2026-12-15 - support for a third heating circuit

Upstream knows HK1 and HK2 only. The installation this copy is maintained for has a
third heating circuit retrofitted, which the vendor documentation covers as the
extension "SystaComfort Heat". All of its registers were already being fetched by the
existing blocks and simply went unused, so the request count per cycle is unchanged.

New config option `hk3_installed`, and five sensors gated on it:

| sensor | register |
| --- | --- |
| `flow_hk3` | input 17 |
| `return_hk3` | input 18 |
| `setpoint_flow_hk3` | holding 4 |
| `limit_flow_hk3` | holding 11 |
| `status_hk3` | holding 38 |

There is no room temperature sensor for HK3: the input register table defines room
temperature for HK1 (9) and HK2 (10) only.

Also fixed in `config_flow.py`: the hardware detection read the coils starting at
address 1 and then evaluated `coils[2]`, which is coil 3. Coil 3 is "Heizkreis 3
vorhanden"; coil 2 is "Heizkreis 2 vorhanden". HK2 was therefore detected from the
HK3 bit - a house with HK2 but no HK3 ended up without its second heating circuit,
and one with HK3 but no HK2 got a second circuit it does not have. HK2 now reads
`coils[1]` and HK3 `coils[2]`.

The detection only runs when the integration is first set up, so an existing entry
does not learn about HK3 on its own: tick "Heizkreis 3 vorhanden" in the options.

## 2026-12-14 - corrected the registers of the flow temperature limits

`limit_flow_hk1` read holding 10 and `limit_flow_hk2` read holding 11, which is one
register too high. Both vendor documents (TH-2833 for SystaSmartC, TH-3000 for
SystaComfort II) put the maximum flow temperature of heating circuit 1 at holding 9,
of circuit 2 at holding 10 and of circuit 3 at holding 11. Upstream therefore showed
the limit of HK2 as HK1, and the limit of a third heating circuit as HK2.

- `sensor.py`: `limit_flow_hk1` now reads holding 9, `limit_flow_hk2` holding 10.
- `coordinator.py`: the `needs` of the first holding block follow along (9 added, 11
  no longer required). The block still spans 0 to 18, so the request count is unchanged
  and holding 11 keeps being fetched.

Not changed, on the owner's instruction: the factor of the two heat quantities in
holding 23/24 and 25/26. The documentation gives 0,1 kWh, but the values the
integration reports with factor 1,0 match what the controller shows on its own
display, so the documentation does not describe this installation correctly here.

## 2026-12-14 - the two enable coils became binary sensors

The `switch` platform is gone; `binary_sensor.py` takes its place and `PLATFORMS` is
now `[SENSOR, BINARY_SENSOR]`. The switches were already display-only and raised an
error on every click, which made them look broken rather than read-only. A binary
sensor says what they are.

- `binary_sensor.py`: `dhw_enable` (coil 4) and `circ_enable` (coil 6), same coil
  addresses and the same `get_coil` lookup as before, without `async_turn_on` /
  `async_turn_off`.
- `switch.py` deleted, including `READ_ONLY_MESSAGE`, which has no caller left.
- Translations: the `switch` block moved to `binary_sensor` unchanged in
  `strings.json`, `translations/de.json` and `translations/en.json`.
- The unique ids change from `<entry>_switch_<coil>` to `<entry>_<key>`, matching the
  sensor platform. Entity ids move from `switch.*` to `binary_sensor.*`, so the two
  old registry entries have to be deleted by hand once.

Worth knowing when reading these two values: the vendor documentation describes both
coils as commands a building management system *sets* ("Trinkwassererwaermung
freigeben", "Trinkwasserzirkulation freigeben"), not as a report of what the plant is
doing. A read-only integration never sets them, so they normally read off. The coils
that do report hardware state are 0 to 3 and 8 ("Leitsystem aktiv", "Heizkreis 1/2/3
vorhanden", "Schwimmbadheizkreis vorhanden"); they are fetched by the block but not
exposed as entities.

## 2026-12-14 - fault codes of the heat generator and the solar controller

The only fault sensor upstream provides is `error_code`, which reads holding 12.
According to the vendor documentation (Paradigma TH-2833 V1.0 for SystaSmartC and
TH-3000 V1.1 for SystaComfort II / Compact C) that register carries the fault code
of the *controller* only. A fault of the boiler is reported in holding 14 to 18,
which this integration never read: its blocks covered holding 0-12 and 19-45.

On the installation this copy is maintained for, an active boiler fault therefore
never showed up anywhere in Home Assistant.

- `coordinator.py`: the first holding block grew from `0-12` to `0-18`, so 13 to 18
  come along. The cycle still needs the same number of requests.
- `sensor.py`: two sensors added.
  - `error_code_boiler` reads holding 14 (fault code of heat generator 1, the boiler
    on terminal OT / OT1 / LAN id 0). TH-3000 notes that this value is repeated in
    registers 14 to 18 for compatibility, so 14 is enough.
  - `error_code_solar` reads holding 13 (fault code of the solar controller), shown
    only when solar is configured.
- `sensor.py`: `0xFFFF` is a "value not available" marker for every other register,
  but for holding 14 the documentation defines it as *no fault*. The new register
  type `holding_error_ffff` is therefore evaluated before that filter runs, otherwise
  the sensor would read "unknown" whenever everything is in order. A raw `0` is
  treated as "no fault" there as well: a boiler that reports nothing over OT/LAN
  leaves the register at 0, and "fault code 0" would be misleading.

Registers 15 to 18 are fetched but deliberately not exposed: on SystaComfort II they
repeat holding 14, and on SystaSmartC they belong to boiler types (PMI, Pelletti)
that this installation does not have.

## 2026-12-14 — read-only: the integration can no longer write

Requested by the owner of the installation: the controller regulates itself, this
integration is for monitoring only and must not be able to change anything.

- `hub.py`: `write_register()` and `write_coil()` are **removed**, not just unused.
  There is no code path left that could reach the controller with a write, and a
  future change cannot accidentally reintroduce one without adding them back.
- `number.py`, `select.py` and `water_heater.py` are deleted; `PLATFORMS` is now
  `[SENSOR, SWITCH]`. Everything they displayed is kept as read-only sensors:
  flow setpoints HK1/HK2 (holding 2/3), their upper limits (holding 10/11), the DHW
  setpoint (holding 8), and for the heat pump PV surplus, grid limit and tariff
  (unit 2, holding 0/3/2). The tariff keeps its clear-text mapping.
- `switch.py` only displays the state of coils 4 and 6 now. `async_turn_on` and
  `async_turn_off` raise with an explanation instead of writing.
- Translations: the names of the removed entities moved into the `sensor` section,
  the heat pump tariff finally has one (upstream had no `select` translation at all),
  and `strings.json` was brought back in line with `translations/en.json`, which had
  drifted apart upstream.

Register coverage is unchanged at 63 addresses in 6 block reads — the setpoints were
being read before as well, just by writable entities.

## 2026-12-14 — water heater reports its real state

Measured against the controller (192.168.178.155): while DHW is disabled, coil 4
reads `False` and the setpoint in holding 8 reads `0`. Upstream showed neither —
it assumed `current_operation = "on"` and substituted a fake 50 °C setpoint — so
the entity claimed hot water was being prepared at 50 °C while it was switched off.

- `current_operation` now comes from coil 4 (the DHW enable flag), which reads back
  the actual state; `None` while the coil has not been read yet.
- `target_temperature` returns the last setpoint the controller actually reported.
  The 50 °C placeholder is gone: with DHW off there is no setpoint, and the entity
  now says so instead of inventing one.
- Switching off writes coil 4 = `False` instead of coil 5 = `True`. Coil 4 is the
  flag that reads back and the one the `dhw_enable` switch has always used, while
  coil 5 does not read back and its semantics are undocumented. If coil 4 turns out
  not to switch the controller off, coil 5 is the thing to try — see the comment in
  `water_heater.py`.
- Failed writes now raise instead of being swallowed, as elsewhere in this copy.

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
