from homeassistant.components.number import NumberEntity
from homeassistant.exceptions import HomeAssistantError
from .base import Base
from . import refresh

class Target(Base,NumberEntity):
    _attr_native_min_value=16
    _attr_native_max_value=30
    _attr_native_step=1
    _attr_native_unit_of_measurement="°C"
    @property
    def native_value(self):
        return self.z.info.get("goal")

    async def async_set_native_value(self,value):
        z=self.z
        auth=z.authority()
        if auth!=z.info.get("owner") or auth=="Attesa VMC":
            raise HomeAssistantError("Controllo non disponibile")
        if auth=="VMC Smart":
            h=z.hub()
            if not z.d["enabled"] or not h or not h.p["ac_enabled"]:
                raise HomeAssistantError("Inoltro disabilitato")
            await h.change("ac_"+z.info["season"],round(value))
        else:
            z.override=round(value)
        await refresh(self.hass)

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Target(entry.runtime_data,"goal","Obiettivo clima","thermometer")])
