"""Central Modbus polling for Paradigma.

Every entity of this integration is fed from this single coordinator. Instead of
one Modbus request per register (which used to be ~50 round trips per cycle, all
serialised through the hub's lock), the registers are fetched as a handful of
contiguous blocks.

If the controller rejects a block read, that block falls back to single-register
reads, so a device with a different register layout still works -- just slower.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_EMS, CONF_EXPRESSO, CONF_SOLAR, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

# How often a block read may fail (while other blocks still work) before this
# integration gives up on reading it as a block and stays on single reads.
MAX_BLOCK_FAILURES = 3

# Unit ID 1 is the controller itself. Its address is configurable (slave_id),
# so reads for unit 1 are sent with slave=None and the hub uses the configured
# one. Unit ID 2 is the heat pump / EMS extension, which is fixed by the protocol.
PRIMARY_UNIT = 1


@dataclass(frozen=True)
class RegisterBlock:
    """One contiguous range of registers read in a single Modbus request."""

    unit_id: int
    kind: str  # "input" | "holding" | "coil"
    start: int
    count: int
    # Addresses actually consumed by entities. Only used for the fallback, so a
    # degraded block does not re-read gaps nobody looks at.
    needs: tuple[int, ...]
    # Name of the config option this block depends on; None means always read.
    requires: str | None = None

    @property
    def end(self) -> int:
        return self.start + self.count - 1

    def __str__(self) -> str:
        return f"Unit {self.unit_id} {self.kind} {self.start}-{self.end}"


# Covered addresses, as used by the platforms of this integration:
#   input   0-16, 19-21 .... temperatures (HK1/HK2, DHW, buffer, boiler, wood, pool)
#   input   36 .............. solar outdoor temperature
#   input   40-44 ........... fresh water station (SystaExpresso II)
#   holding 2, 3 ............ flow setpoints HK1/HK2        (number)
#   holding 8 ............... DHW setpoint                  (water_heater)
#   holding 10, 11 .......... flow setpoint upper limits    (number)
#   holding 12 .............. error code
#   holding 19-33 ........... solar, heat meters, boiler and pellet counters
#   holding 34-43 ........... status registers
#   holding 44, 45 .......... read-only target values
#   coil    4, 6 ............ DHW enable, circulation enable
#   unit 2, holding 0-7 ..... heat pump / EMS
BLOCKS: tuple[RegisterBlock, ...] = (
    RegisterBlock(1, "input", 0, 22, tuple(range(0, 22))),
    RegisterBlock(1, "input", 36, 1, (36,), CONF_SOLAR),
    RegisterBlock(1, "input", 40, 5, tuple(range(40, 45)), CONF_EXPRESSO),
    RegisterBlock(1, "holding", 0, 19, (2, 3, 4, 8, 9, 10, 11, 12, 13, 14)),
    RegisterBlock(1, "holding", 19, 27, tuple(range(19, 46))),
    RegisterBlock(1, "coil", 0, 8, (4, 6)),
    RegisterBlock(2, "holding", 0, 8, tuple(range(0, 8)), CONF_EMS),
)


class ParadigmaCoordinator(DataUpdateCoordinator):
    """Polls the controller block by block and hands values to all platforms."""

    def __init__(self, hass, entry, hub):
        interval = timedelta(
            seconds=entry.data.get("scan_interval", DEFAULT_SCAN_INTERVAL)
        )
        try:
            super().__init__(
                hass, _LOGGER, name=DOMAIN, update_interval=interval, config_entry=entry
            )
        except TypeError:
            # Home Assistant < 2024.11 does not know the config_entry argument.
            super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=interval)
        self.hub = hub
        self._blocks = tuple(
            b for b in BLOCKS if not b.requires or entry.data.get(b.requires)
        )
        self._failures: dict[RegisterBlock, int] = {}
        self._degraded: set[RegisterBlock] = set()

    # ---------------------------------------------------------------- polling

    async def _async_update_data(self) -> dict:
        """Read every block in one executor job."""
        try:
            data = await self.hass.async_add_executor_job(self._read_all)
        except Exception as err:  # noqa: BLE001 - surfaced to HA as UpdateFailed
            _LOGGER.error("Modbus Kommunikationsfehler: %s", err)
            raise UpdateFailed(f"Verbindung fehlgeschlagen: {err}") from err

        if not data:
            raise UpdateFailed("Keine gueltigen Modbus-Antworten erhalten.")
        return data

    def _read_all(self) -> dict:
        data: dict[tuple[int, str, int], int | bool] = {}
        failed: list[RegisterBlock] = []

        for block in self._blocks:
            if block in self._degraded:
                self._read_singles(block, data)
                continue

            values = self._read(block.kind, block.start, block.count, block.unit_id)
            if values is None:
                failed.append(block)
                # Fall back right away so entities keep their values this cycle.
                self._read_singles(block, data)
                continue

            self._failures.pop(block, None)
            for index, value in enumerate(values):
                data[(block.unit_id, block.kind, block.start + index)] = value

        # Only count a block as broken when the connection as such is fine --
        # otherwise a short outage would degrade every block at once.
        if failed and len(failed) < len(self._blocks):
            for block in failed:
                count = self._failures.get(block, 0) + 1
                self._failures[block] = count
                if count >= MAX_BLOCK_FAILURES:
                    self._degraded.add(block)
                    _LOGGER.warning(
                        "%s laesst sich nicht blockweise lesen (%s Versuche). "
                        "Diese Register werden ab jetzt einzeln gelesen.",
                        block,
                        count,
                    )

        return data

    def _read_singles(self, block: RegisterBlock, data: dict) -> None:
        """Fallback: read the addresses of a block one by one."""
        for address in block.needs:
            values = self._read(block.kind, address, 1, block.unit_id)
            if values:
                data[(block.unit_id, block.kind, address)] = values[0]

    def _read(self, kind: str, address: int, count: int, unit_id: int):
        """Dispatch a read to the hub. Unit 1 uses the configured slave id."""
        slave = None if unit_id == PRIMARY_UNIT else unit_id
        if kind == "input":
            return self.hub.read_input_registers(address, count, slave)
        if kind == "holding":
            return self.hub.read_holding_registers(address, count, slave)
        if kind == "coil":
            return self.hub.read_coils(address, count, slave)
        raise ValueError(f"Unbekannter Registertyp: {kind}")

    # ---------------------------------------------------------------- getters

    def _raw(self, unit_id: int, kind: str, address: int):
        if not self.data:
            return None
        return self.data.get((unit_id, kind, address))

    def get_register(self, unit_id: int, kind: str, address: int) -> int | None:
        """Raw 16 bit register value, or None if it was not read."""
        return self._raw(unit_id, kind, address)

    def get_u32(self, unit_id: int, kind: str, address: int) -> int | None:
        """Two consecutive registers combined into one 32 bit value."""
        high = self._raw(unit_id, kind, address)
        low = self._raw(unit_id, kind, address + 1)
        if high is None or low is None:
            return None
        return (high << 16) | low

    def get_coil(self, unit_id: int, address: int) -> bool | None:
        value = self._raw(unit_id, "coil", address)
        return None if value is None else bool(value)
