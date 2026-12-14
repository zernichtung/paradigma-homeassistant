"""Switch platform for Paradigma.

Display only. These two entities show the state of the DHW and circulation
enable coils; they deliberately cannot switch anything, because this copy of the
integration is read-only and must not change the heating system. The hub has no
write methods at all, so there is nothing here that could reach the controller.
"""
from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SWITCHES = [
    ("dhw_enable", 4),   # Coil 4
    ("circ_enable", 6),  # Coil 6
]

READ_ONLY_MESSAGE = (
    "Diese Integration arbeitet ausschließlich lesend. Die Heizungsanlage regelt "
    "selbst; {name} zeigt den Zustand nur an und kann ihn nicht ändern."
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ParadigmaSwitch(coordinator, key, address, entry) for key, address in SWITCHES
    )

class ParadigmaSwitch(CoordinatorEntity, SwitchEntity):
    def __init__(self, coordinator, key, address, entry):
        super().__init__(coordinator)
        self._key = key
        self._address = address
        self._entry_id = entry.entry_id
        self._attr_has_entity_name = True
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_switch_{address}"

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
        """State of the coil; None while it has not been read yet."""
        return self.coordinator.get_coil(1, self._address)

    async def async_turn_on(self, **kwargs):
        raise HomeAssistantError(READ_ONLY_MESSAGE.format(name=self._key))

    async def async_turn_off(self, **kwargs):
        raise HomeAssistantError(READ_ONLY_MESSAGE.format(name=self._key))
