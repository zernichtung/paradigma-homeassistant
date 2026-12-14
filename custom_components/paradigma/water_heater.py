"""Water Heater platform for Paradigma."""
import logging
from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.core import callback
from homeassistant.const import UnitOfTemperature, ATTR_TEMPERATURE, PRECISION_TENTHS
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

INVALID = (0x8000, 0xFFFF)

CURRENT_TEMP_REGISTER = 3   # input register
TARGET_TEMP_REGISTER = 8    # holding register
COIL_DHW_ON = 4
COIL_DHW_OFF = 5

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
        self._attr_operation_list = ["on", "off"]
        self._attr_current_operation = "on"
        self._last_target = None
        self._optimistic = None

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
        if self._optimistic is not None:
            return self._optimistic

        raw = self.coordinator.get_register(1, "holding", TARGET_TEMP_REGISTER)
        if raw is not None and raw not in INVALID and raw != 0 and raw != 32768:
            self._last_target = raw * 0.1
            return self._last_target

        # Controller reports no setpoint: keep the last known one, otherwise fall
        # back to 50 degrees so the slider in the UI stays usable.
        return self._last_target if self._last_target is not None else 50.0

    @callback
    def _handle_coordinator_update(self):
        self._optimistic = None
        super()._handle_coordinator_update()

    async def async_set_temperature(self, **kwargs):
        temp = kwargs.get(ATTR_TEMPERATURE)
        if temp is None:
            return

        success = await self.hass.async_add_executor_job(
            self._hub.write_register, TARGET_TEMP_REGISTER, round(temp * 10), None
        )
        if success:
            self._optimistic = temp
            self.async_write_ha_state()
            await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs):
        if await self.hass.async_add_executor_job(self._hub.write_coil, COIL_DHW_ON, True, None):
            self._attr_current_operation = "on"
            self.async_write_ha_state()
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        if await self.hass.async_add_executor_job(self._hub.write_coil, COIL_DHW_OFF, True, None):
            self._attr_current_operation = "off"
            self.async_write_ha_state()
            await self.coordinator.async_request_refresh()
