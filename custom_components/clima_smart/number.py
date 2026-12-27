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
            from homeassistant.util import dt
            if not z.d["enabled"] or z.info.get("away_eco"):
                raise HomeAssistantError("Regolazione sospesa durante monitoraggio o assenza Eco")
            await z.direct(target=round(value))
            if z.d.get("preferences") and z.mode not in ("Manuale","Spento","Eco"):
                z.model.choice(dt.now(),z.info["season"],z.override)
                z.persist()
        await refresh(self.hass,requested=z)

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Target(entry.runtime_data,"goal","Obiettivo clima","thermometer")])
