"""Switch platform for Paradigma."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SWITCHES = [
    ("dhw_enable", 4),   # Coil 4
    ("circ_enable", 6),  # Coil 6
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ParadigmaSwitch(coordinator, key, address, entry) for key, address in SWITCHES
    )

class ParadigmaSwitch(CoordinatorEntity, SwitchEntity):
    def __init__(self, coordinator, key, address, entry):
        super().__init__(coordinator)
        self._hub = coordinator.hub
        self._address = address
        self._entry_id = entry.entry_id
        self._attr_has_entity_name = True
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_switch_{address}"
        self._optimistic = None

    @property
    def device_info(self):
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Paradigma Heizung",
            manufacturer="Paradigma",
            model="SystaSmartC II",
        )

    @property
    def is_on(self):
        if self._optimistic is not None:
            return self._optimistic
        return self.coordinator.get_coil(1, self._address)

    @callback
    def _handle_coordinator_update(self):
        self._optimistic = None
        super()._handle_coordinator_update()

    async def _async_set(self, state: bool) -> None:
        success = await self.hass.async_add_executor_job(
            self._hub.write_coil, self._address, state, None
        )
        if not success:
            raise HomeAssistantError(
                f"Fehler beim Schalten von Coil {self._address} an der Heizung."
            )

        self._optimistic = state
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs):
        await self._async_set(True)

    async def async_turn_off(self, **kwargs):
        await self._async_set(False)
