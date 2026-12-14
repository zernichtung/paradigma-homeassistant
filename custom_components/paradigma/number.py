"""Number platform for Paradigma."""
from homeassistant.components.number import NumberEntity
from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import UnitOfTemperature, UnitOfPower
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN, CONF_HK2, CONF_EMS
import logging

_LOGGER = logging.getLogger(__name__)

INVALID = (0x8000, 0xFFFF)

# Format: (key, address, min_val, max_val, step, req_hk2, req_ems, limit_reg, unit_id)
NUMBERS = [
    ("setpoint_flow_hk1", 2, 20, 80, 1, False, False, 10, 1),
    ("setpoint_flow_hk2", 3, 20, 80, 1, True, False, 11, 1),
    ("ems_pv_surplus", 0, 0, 20000, 100, False, True, None, 2),
    ("ems_grid_limit", 3, 0, 20000, 100, False, True, None, 2),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    hk2_active = entry.data.get(CONF_HK2, False)
    ems_active = entry.data.get(CONF_EMS, False)

    for n in NUMBERS:
        if n[5] and not hk2_active: continue
        if n[6] and not ems_active: continue
        entities.append(ParadigmaNumber(coordinator, n[0], n[1], n[2], n[3], n[4], n[7], n[8], entry))
    async_add_entities(entities)

class ParadigmaNumber(CoordinatorEntity, NumberEntity):
    def __init__(self, coordinator, key, address, min_val, max_val, step, limit_reg, unit_id, entry):
        super().__init__(coordinator)
        self._hub = coordinator.hub
        self._key = key
        self._address = address
        self._limit_reg = limit_reg
        self._unit_id = unit_id
        self._slave = None if unit_id == 1 else unit_id
        self._entry_id = entry.entry_id
        self._default_max = max_val
        # Temperatures are transmitted in 1/10 degree, power values as-is.
        self._scale = 10 if "flow" in key else 1
        # Value written but not yet confirmed by a read, so the UI does not
        # jump back to the old reading until the next poll.
        self._optimistic = None

        self._attr_has_entity_name = True
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_num_{address}_u{unit_id}"

        self._attr_native_min_value = min_val
        self._attr_native_step = step

        if "flow" in key:
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        elif "ems" in key:
            self._attr_native_unit_of_measurement = UnitOfPower.WATT

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self._entry_id)}, name="Paradigma Heizung", manufacturer="Paradigma", model="SystaSmartC II")

    @property
    def native_value(self):
        if self._optimistic is not None:
            return self._optimistic
        raw = self.coordinator.get_register(self._unit_id, "holding", self._address)
        if raw is None or raw in INVALID:
            return None
        return raw / self._scale

    @property
    def native_max_value(self):
        """Upper limit as configured in the controller (HK1/HK2), else the default."""
        if self._limit_reg is None:
            return self._default_max
        raw = self.coordinator.get_register(self._unit_id, "holding", self._limit_reg)
        if raw is None or raw in INVALID:
            return self._default_max
        return raw / 10

    @callback
    def _handle_coordinator_update(self):
        self._optimistic = None
        super()._handle_coordinator_update()

    async def async_set_native_value(self, value: float) -> None:
        val_int = round(value * self._scale)
        success = await self.hass.async_add_executor_job(
            self._hub.write_register, self._address, val_int, self._slave
        )
        if not success:
            raise HomeAssistantError(f"Fehler beim Senden des Wertes {value} an die Heizung.")

        self._optimistic = value
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
