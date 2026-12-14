"""Binary sensor platform for Paradigma.

Shows the state of the two enable coils for domestic hot water and circulation.
These replace the former switch entities: this copy of the integration is
read-only, so an entity that looks switchable but refuses every click was
misleading. A binary sensor has no write path at all.

Note on what these coils mean: according to the vendor documentation they are
command bits a building management system *sets* (coil 4 "Trinkwassererwaermung
freigeben", coil 6 "Trinkwasserzirkulation freigeben"). Since this integration
never writes, they normally stay off.
"""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

# (translation key, coil address on unit 1)
BINARY_SENSORS = [
    ("dhw_enable", 4),
    ("circ_enable", 6),
]


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ParadigmaBinarySensor(coordinator, key, address, entry)
        for key, address in BINARY_SENSORS
    )


class ParadigmaBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Read-only view of a single coil."""

    def __init__(self, coordinator, key, address, entry):
        super().__init__(coordinator)
        self._key = key
        self._address = address
        self._entry_id = entry.entry_id
        self._attr_has_entity_name = True
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"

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
