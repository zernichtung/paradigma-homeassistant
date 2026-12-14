"""Select platform for Paradigma (EMS Tariff)."""
from homeassistant.components.select import SelectEntity
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, CONF_EMS

# Unit ID 2 (heat pump / EMS), holding register 2
TARIFF_REGISTER = 2
EMS_UNIT = 2

OPTIONS_MAP = {
    0: "no_tariff",
    1: "high_tariff",
    2: "low_tariff"
}
REVERSE_MAP = {v: k for k, v in OPTIONS_MAP.items()}

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    if entry.data.get(CONF_EMS, False):
        async_add_entities([ParadigmaTariffSelect(coordinator, entry)])

class ParadigmaTariffSelect(CoordinatorEntity, SelectEntity):
    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._hub = coordinator.hub
        self._entry_id = entry.entry_id
        self._attr_has_entity_name = True
        self._attr_translation_key = "ems_tariff"
        self._attr_unique_id = f"{entry.entry_id}_select_tariff_u2"
        self._attr_options = list(OPTIONS_MAP.values())
        self._optimistic = None

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self._entry_id)})

    @property
    def current_option(self):
        if self._optimistic is not None:
            return self._optimistic
        raw = self.coordinator.get_register(EMS_UNIT, "holding", TARIFF_REGISTER)
        return OPTIONS_MAP.get(raw)

    @callback
    def _handle_coordinator_update(self):
        self._optimistic = None
        super()._handle_coordinator_update()

    async def async_select_option(self, option: str) -> None:
        val_int = REVERSE_MAP[option]
        success = await self.hass.async_add_executor_job(
            self._hub.write_register, TARIFF_REGISTER, val_int, EMS_UNIT
        )
        if not success:
            raise HomeAssistantError("Fehler beim Senden des Tarifs an die Wärmepumpe.")

        self._optimistic = option
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
