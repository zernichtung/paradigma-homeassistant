"""Water Heater platform for Paradigma."""
import logging
from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.core import callback
from homeassistant.const import (
    UnitOfTemperature,
    ATTR_TEMPERATURE,
    PRECISION_TENTHS,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

INVALID = (0x8000, 0xFFFF)

CURRENT_TEMP_REGISTER = 3   # input register, DHW temperature
TARGET_TEMP_REGISTER = 8    # holding register, DHW setpoint

# Coil 4 is the DHW enable flag. It reads back the actual state, which is why it
# is used for reading and writing here. Upstream switched DHW off by writing
# coil 5 instead; that register is undocumented and does not read back, so it is
# left alone. If coil 4 ever turns out not to switch the controller off, coil 5
# is the thing to try.
COIL_DHW_ENABLE = 4

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ParadigmaWaterHeater(coordinator, entry)])

class ParadigmaWaterHeater(CoordinatorEntity, WaterHeaterEntity):
    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._hub = coordinator.hub
        self._entry_id = entry.entry_id
        self._attr_has_entity_name = True
        self._attr_translation_key = "dhw"
        self._attr_unique_id = f"{entry.entry_id}_wh_ww"
        self._attr_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_precision = PRECISION_TENTHS
        self._attr_supported_features = (WaterHeaterEntityFeature.TARGET_TEMPERATURE | WaterHeaterEntityFeature.ON_OFF)
        self._attr_min_temp = 30
        self._attr_max_temp = 70
        self._attr_operation_list = [STATE_ON, STATE_OFF]
        # Last setpoint the controller actually reported. While DHW is disabled
        # it reports 0, and this keeps the last real value visible instead.
        self._last_target = None
        self._optimistic_target = None
        self._optimistic_operation = None

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self._entry_id)}, name="Paradigma Heizung", manufacturer="Paradigma", model="SystaSmartC II")

    @property
    def current_temperature(self):
        raw = self.coordinator.get_register(1, "input", CURRENT_TEMP_REGISTER)
        if raw is None or raw in INVALID:
            return None
        if raw > 32767:
            raw -= 65536
        return raw * 0.1

    @property
    def target_temperature(self):
        if self._optimistic_target is not None:
            return self._optimistic_target

        raw = self.coordinator.get_register(1, "holding", TARGET_TEMP_REGISTER)
        # 0 means "no setpoint", which the controller reports while DHW is off.
        if raw is not None and raw not in INVALID and raw != 0:
            self._last_target = raw * 0.1
        return self._last_target

    @property
    def current_operation(self):
        """Read from the DHW enable coil instead of assuming it is on."""
        if self._optimistic_operation is not None:
            return self._optimistic_operation

        enabled = self.coordinator.get_coil(1, COIL_DHW_ENABLE)
        if enabled is None:
            return None
        return STATE_ON if enabled else STATE_OFF

    @callback
    def _handle_coordinator_update(self):
        self._optimistic_target = None
        self._optimistic_operation = None
        super()._handle_coordinator_update()

    async def async_set_temperature(self, **kwargs):
        temp = kwargs.get(ATTR_TEMPERATURE)
        if temp is None:
            return

        success = await self.hass.async_add_executor_job(
            self._hub.write_register, TARGET_TEMP_REGISTER, round(temp * 10), None
        )
        if not success:
            raise HomeAssistantError(
                f"Fehler beim Senden der Warmwasser-Solltemperatur {temp} an die Heizung."
            )

        self._optimistic_target = temp
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs):
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs):
        await self._async_set_enabled(False)

    async def _async_set_enabled(self, enabled: bool) -> None:
        success = await self.hass.async_add_executor_job(
            self._hub.write_coil, COIL_DHW_ENABLE, enabled, None
        )
        if not success:
            raise HomeAssistantError("Fehler beim Schalten der Warmwasser-Freigabe.")

        self._optimistic_operation = STATE_ON if enabled else STATE_OFF
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
