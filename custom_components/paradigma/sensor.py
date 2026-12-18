"""Sensors for Paradigma (V2.5.0 Mega Update)."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import (UnitOfTemperature, UnitOfEnergy, UnitOfPower,
                                 UnitOfTime, UnitOfMass, UnitOfVolumeFlowRate)
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity import DeviceInfo
import logging
from .const import (DOMAIN, CONF_SOLAR, CONF_HK2, CONF_HK3, CONF_POOL, CONF_ROOM,
                    CONF_BOILER, CONF_WOOD, CONF_EMS, CONF_EXPRESSO)

_LOGGER = logging.getLogger(__name__)

STATUS_HK = { 
    0: "off", 1: "outdoor_limit", 2: "room_limit", 3: "buffer_block", 
    4: "dhw_priority", 6: "frost", 7: "solar_excess", 8: "preheat", 
    9: "normal", 10: "comfort", 11: "reduced", 16: "station_dhw", 17: "screed", 25: "control_system"
}

STATUS_WW = { 
    0: "no_demand", 1: "loading", 2: "frost", 3: "waiting", 
    4: "pump_runon", 5: "buffer_hot", 
    6: "wait_draw", 7: "draw_off", 8: "startup", 
    9: "manual", 10: "circ_active", 11: "circ_runon", 
    12: "circ_lock", 13: "blocked_smarthome" 
}

STATUS_POOL = { 
    0: "no_extension", 1: "off", 2: "blocked", 3: "warm_enough", 
    4: "frost", 5: "heating_normal", 6: "heating_comfort", 
    7: "solar_excess", 8: "blocked_buffer_cold", 
    9: "blocked_ww_prio", 10: "cooling" 
}

STATUS_CIRC = { 
    0: "unused", 1: "runon", 2: "blocked", 3: "off", 
    4: "blocked_sensor", 5: "on", 6: "frost", 7: "blocked_smarthome" 
}

# Status Kessel, holding 41. Values taken from the table "Status Kessel" in the
# vendor documentation (Paradigma TH-3000 V1.1). Upstream had 2 and 3 swapped with
# unrelated meanings and stopped at 7; 3 is the heating case, verified on a real
# installation against the controller display.
STATUS_BOILER = {
    0: "off",
    1: "on_manual",
    2: "dhw",
    3: "heating",
    4: "blocked_wood",
    5: "blocked_stove",
    6: "blocked_outdoor",
    7: "hp_cooling",
    8: "combi_dhw",
    9: "slave_dhw",
    10: "slave_hp_cooling",
    11: "slave_heating",
    12: "min_runtime",
    13: "cascade_delay",
}

STATUS_SOLAR = { 
    0: "waiting", 1: "frost", 2: "push", 3: "delay", 
    4: "loading", 5: "storage_full", 6: "collector_overheat", 
    7: "manual", 8: "measuring", 9: "emergency" 
}

# Moved here from the removed select platform (read-only now)
STATUS_TARIFF = { 0: "no_tariff", 1: "high_tariff", 2: "low_tariff" }

STATUS_WOOD = { 0: "off", 1: "ignition", 2: "burning", 3: "burnout", 4: "off", 5: "cooling", 6: "shutdown", 7: "pump_push" }
STATUS_PELLET = { 0: "off", 1: "standby", 2: "ignition", 3: "burning", 4: "test", 5: "runon", 6: "cleaning", 7: "error", 8: "unknown" }

# Format: (key, unit, device_class, multiplier, register_type, offset, condition, unit_id)
SENSOR_DEFINITIONS = [
    # HK1 & General
    ("outdoor_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 0, None, 1),
    ("flow_hk1", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 1, None, 1),
    ("return_hk1", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 2, None, 1),
    ("dhw_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 3, None, 1),
    ("buffer_top", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 4, None, 1),
    ("buffer_bottom", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 5, None, 1),
    ("circ_return_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 6, None, 1),
    ("room_temp_hk1", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 9, CONF_ROOM, 1),
    ("room_temp_hk2", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 10, CONF_ROOM, 1),
    
    # Read-Only Target Setpoints (Moved from number.py)
    ("target_buffer_top", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 44, None, 1),
    ("target_boiler", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 45, None, 1),

    # Setpoints and limits. These were writable number / water_heater entities
    # upstream; this copy only reads them.
    ("setpoint_flow_hk1", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 2, None, 1),
    ("setpoint_flow_hk2", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 3, CONF_HK2, 1),
    ("dhw_setpoint", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 8, None, 1),
    ("limit_flow_hk1", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 9, None, 1),
    ("limit_flow_hk2", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 10, CONF_HK2, 1),

    # Heat Quantities (SystaExpresso)
    ("heat_dhw", UnitOfEnergy.KILO_WATT_HOUR, SensorDeviceClass.ENERGY, 1.0, "holding_32", 23, None, 1),
    ("heat_circ", UnitOfEnergy.KILO_WATT_HOUR, SensorDeviceClass.ENERGY, 1.0, "holding_32", 25, None, 1),

    # Frischwasserstation SystaExpresso II. Das Trinkwasser wird im Durchfluss
    # ueber einen Plattenwaermetauscher erwaermt, Puffer- und Trinkwasser sind
    # hydraulisch getrennt. Register laut TH-3000: 40 TSP (Eintritt Speicher),
    # 41 TWW (Austritt Warmwasser), 42 TKW (Eintritt Kaltwasser),
    # 43 VKW (Volumenstrom Trinkwasser), 44 VSPm (Volumenstrom Speicherseite).
    ("fws_dhw_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 41, CONF_EXPRESSO, 1),
    ("fws_cold_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 42, CONF_EXPRESSO, 1),
    ("fws_buffer_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 40, CONF_EXPRESSO, 1),
    ("fws_flow_water", UnitOfVolumeFlowRate.LITERS_PER_MINUTE, SensorDeviceClass.VOLUME_FLOW_RATE, 0.1, "input", 43, CONF_EXPRESSO, 1),
    ("fws_flow_buffer", UnitOfVolumeFlowRate.LITERS_PER_MINUTE, SensorDeviceClass.VOLUME_FLOW_RATE, 0.1, "input", 44, CONF_EXPRESSO, 1),

    # HK2
    ("flow_hk2", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 7, CONF_HK2, 1),
    ("return_hk2", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 8, CONF_HK2, 1),

    # HK3 (Erweiterung SystaComfort Heat)
    ("flow_hk3", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 17, CONF_HK3, 1),
    ("return_hk3", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 18, CONF_HK3, 1),
    ("setpoint_flow_hk3", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 4, CONF_HK3, 1),
    ("limit_flow_hk3", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "holding", 11, CONF_HK3, 1),

    # Boiler
    ("boiler_flow", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 12, CONF_BOILER, 1),
    ("boiler_return", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 13, CONF_BOILER, 1),
    ("boiler_hours", UnitOfTime.HOURS, SensorDeviceClass.DURATION, 1.0, "holding_32", 27, None, 1),
    ("boiler_starts", None, None, 1.0, "holding_32", 29, None, 1),

    # Wood / Pellets (FIX: Pellet addresses @31 and @33)
    ("wood_flow", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 14, CONF_WOOD, 1),
    ("wood_return", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 15, CONF_WOOD, 1),
    ("wood_buffer_top", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 16, CONF_WOOD, 1),
    ("pellet_hours", UnitOfTime.HOURS, SensorDeviceClass.DURATION, 1.0, "holding_32", 31, CONF_WOOD, 1),
    ("pellet_consumption", UnitOfMass.KILOGRAMS, SensorDeviceClass.WEIGHT, 100.0, "holding", 33, CONF_WOOD, 1), # 1/10 t = 100kg
    
    # Solar
    ("collector_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 11, CONF_SOLAR, 1),
    ("solar_outdoor_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 36, CONF_SOLAR, 1),
    ("solar_power", UnitOfPower.KILO_WATT, SensorDeviceClass.POWER, 0.1, "holding", 19, CONF_SOLAR, 1), 
    ("solar_day", UnitOfEnergy.KILO_WATT_HOUR, SensorDeviceClass.ENERGY, 0.1, "holding", 20, CONF_SOLAR, 1),
    ("solar_total", UnitOfEnergy.KILO_WATT_HOUR, SensorDeviceClass.ENERGY, 0.1, "holding_32", 21, CONF_SOLAR, 1),

    # Pool
    ("pool_temp", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 19, CONF_POOL, 1),
    ("pool_flow", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 20, CONF_POOL, 1),
    ("pool_return", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, 0.1, "input", 21, CONF_POOL, 1),
    
    # EMS / Heat Pump (Unit ID 2)
    ("ems_hp_power", UnitOfPower.WATT, SensorDeviceClass.POWER, 1.0, "holding", 1, CONF_EMS, 2),
    ("ems_heater_power", UnitOfPower.WATT, SensorDeviceClass.POWER, 1.0, "holding", 7, CONF_EMS, 2),
    ("ems_model_id", None, None, 1.0, "holding", 4, CONF_EMS, 2),
    ("ems_sw_version", None, None, 1.0, "holding_32", 5, CONF_EMS, 2),
    ("ems_pv_surplus", UnitOfPower.WATT, SensorDeviceClass.POWER, 1.0, "holding", 0, CONF_EMS, 2),
    ("ems_grid_limit", UnitOfPower.WATT, SensorDeviceClass.POWER, 1.0, "holding", 3, CONF_EMS, 2),
    ("ems_tariff", None, None, 1, "holding_status_tariff", 2, CONF_EMS, 2),

    # Status / Errors
    ("error_code", None, None, 1, "holding", 12, None, 1),
    ("error_code_solar", None, None, 1, "holding_error_zero", 13, CONF_SOLAR, 1),
    ("error_code_boiler", None, None, 1, "holding_error_ffff", 14, CONF_BOILER, 1),
    ("status_ww", None, None, 1, "holding_status_ww", 34, None, 1),
    ("status_circ", None, None, 1, "holding_status_circ", 35, None, 1),
    ("status_hk1", None, None, 1, "holding_status_hk", 36, None, 1),
    ("status_hk2", None, None, 1, "holding_status_hk", 37, CONF_HK2, 1),
    ("status_hk3", None, None, 1, "holding_status_hk", 38, CONF_HK3, 1),
    ("status_solar", None, None, 1, "holding_status_solar", 39, CONF_SOLAR, 1),
    ("status_pool", None, None, 1, "holding_status_pool", 40, CONF_POOL, 1),
    ("status_boiler", None, None, 1, "holding_status_boiler", 41, CONF_BOILER, 1),
    ("status_pellet", None, None, 1, "holding_status_pellet", 42, CONF_WOOD, 1),
    ("status_wood", None, None, 1, "holding_status_wood", 43, CONF_WOOD, 1),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]

    entities = []
    for s in SENSOR_DEFINITIONS:
        req_conf = s[6]
        if req_conf and not entry.data.get(req_conf):
            continue
        entities.append(ParadigmaSensor(coordinator, entry, s))
    async_add_entities(entities)

class ParadigmaSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, entry, definition):
        super().__init__(coordinator)
        self._key = definition[0]
        self._unit = definition[1]
        self._dev_class = definition[2]
        self._factor = definition[3]
        self._type = definition[4]
        self._reg_idx = definition[5]
        self._unit_id = definition[7]
        self._entry_id = entry.entry_id
        
        self._attr_has_entity_name = True
        self._attr_translation_key = self._key
        # FIX: Unique ID uses definition key
        self._attr_unique_id = f"{entry.entry_id}_{self._key}"
        
        if self._dev_class == SensorDeviceClass.ENERGY:
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        elif self._dev_class in [SensorDeviceClass.TEMPERATURE, SensorDeviceClass.POWER,
                                 SensorDeviceClass.VOLUME_FLOW_RATE]:
            self._attr_state_class = SensorStateClass.MEASUREMENT
        else:
            self._attr_state_class = None

        # Die Volumenstroeme der Frischwasserstation stehen in 0,1 l/min im
        # Register. Ohne Vorgabe zeigt Home Assistant sie als ganze Zahlen an
        # und verschenkt damit die Aufloesung des Geraets.
        if self._dev_class == SensorDeviceClass.VOLUME_FLOW_RATE:
            self._attr_suggested_display_precision = 1

    @property
    def device_info(self):
        return DeviceInfo(identifiers={(DOMAIN, self._entry_id)}, name="Paradigma Heizung", manufacturer="Paradigma", model="SystaSmartC II")

    @property
    def native_value(self):
        if "input" in self._type:
            raw = self.coordinator.get_register(self._unit_id, "input", self._reg_idx)
        elif "holding_32" in self._type:
            raw = self.coordinator.get_u32(self._unit_id, "holding", self._reg_idx)
        else:
            raw = self.coordinator.get_register(self._unit_id, "holding", self._reg_idx)
        
        if raw is None: return None

        # Stoercode Waermeerzeuger (holding 14): hier ist 0xFFFF laut
        # Herstellerdokumentation die Meldung "keine Stoerung" und darf
        # deshalb nicht als Ungueltig-Marker herausgefiltert werden.
        if "error_ffff" in self._type:
            # 0 wird hier mit abgefangen: meldet der Kessel nichts ueber OT/LAN,
            # liefert das Register 0 statt 0xFFFF, und "Stoercode 0" waere falsch.
            return "no_error" if raw in (0, 0xFFFF) else str(raw)

        if raw in [0x7FFF, 0x8000, 0xFFFF, 0xFFFFFFFF]: return None

        # Stoercode Heizungsregler (12) und Solarregler (13): 0 = keine Stoerung
        if self._key == "error_code" or "error_zero" in self._type:
            return "no_error" if raw == 0 else str(raw)

        if "status_hk" in self._type: return STATUS_HK.get(raw, str(raw))
        if "status_ww" in self._type: return STATUS_WW.get(raw, str(raw))
        if "status_circ" in self._type: return STATUS_CIRC.get(raw, str(raw))
        if "status_solar" in self._type: return STATUS_SOLAR.get(raw, str(raw))
        if "status_boiler" in self._type: return STATUS_BOILER.get(raw, str(raw))
        if "status_wood" in self._type: return STATUS_WOOD.get(raw, str(raw))
        if "status_pellet" in self._type: return STATUS_PELLET.get(raw, str(raw))
        if "status_pool" in self._type: return STATUS_POOL.get(raw, str(raw))
        if "status_tariff" in self._type: return STATUS_TARIFF.get(raw, str(raw))

        # int16 im Zweierkomplement. Betrifft die Temperaturen und die beiden
        # Volumenstroeme der Frischwasserstation, die laut Doku ebenfalls
        # vorzeichenbehaftet gemeldet werden.
        if self._unit in (UnitOfTemperature.CELSIUS,
                          UnitOfVolumeFlowRate.LITERS_PER_MINUTE):
            if raw > 32767: raw -= 65536
        
        return raw * self._factor

    @property
    def native_unit_of_measurement(self):
        if self._dev_class is None and self._unit is None:
            return None
        return self._unit
    
    @property
    def device_class(self):
        if self._dev_class:
            return self._dev_class

        if self._unit is None and ("status" in self._type or "error" in self._type
                                   or self._key == "error_code"):
            return SensorDeviceClass.ENUM
        return None
