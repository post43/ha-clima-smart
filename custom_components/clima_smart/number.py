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
            if z.info.get("virtual"):
                heating=z.info["season"]=="heat"
                key=(("night_heat" if heating else "night_cool") if z.info["reduced"]
                     else ("heat_min" if heating else "cool_max"))
                if z.mode=="Eco":
                    raise HomeAssistantError("Regola i limiti ordinari nel pannello Termostato")
                await z.configure(key,round(value))
                if z.d.get("preferences") and not z.info.get("reduced"):
                    z.model.choice(dt.now(),z.info["season"],round(value))
                    z.persist()
                return
            await z.direct(target=round(value))
            if z.d.get("preferences") and z.mode not in ("Manuale","Spento","Eco"):
                z.model.choice(dt.now(),z.info["season"],z.override)
                z.persist()
        await refresh(self.hass,requested=z)

from .engine import LIMITS

class ComfortNumber(Base,NumberEntity):
    _attr_native_unit_of_measurement="°C"
    def __init__(self,z,key,name):
        super().__init__(z,key,name,"thermometer")
        self.key=key
        self._attr_native_min_value=0.3 if key=="band" else 16
        self._attr_native_max_value=3 if key=="band" else 30
        self._attr_native_step=0.1 if key=="band" else 1

    @property
    def native_value(self):
        return self.z.comfort()[self.key]

    async def async_set_native_value(self,value):
        await self.z.configure(self.key,round(value,1) if self.key=="band" else round(value))

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([ComfortNumber(entry.runtime_data,k,v) for k,v in LIMITS.items()])
    async_add_entities([Target(entry.runtime_data,"goal","Obiettivo clima","thermometer")])
