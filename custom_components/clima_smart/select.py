from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.components.select import SelectEntity
from homeassistant.util import dt
from .base import Base
from . import DIRECT,MODES,refresh

class Profile(Base,SelectEntity,RestoreEntity):
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        old=await self.async_get_last_state()
        if old and old.state in MODES and old.state!="Boost":
            self.z.mode=old.state
    _attr_options=MODES
    @property
    def current_option(self):
        return self.z.mode

    async def async_select_option(self,option):
        if self.z.authority()!="Clima Smart" or not self.z.d["enabled"]:
            from homeassistant.exceptions import HomeAssistantError
            raise HomeAssistantError("Zona in monitoraggio o riservata alla VMC")
        if option in DIRECT:
            await self.z.direct(option=option)
            self.async_write_ha_state()
            await refresh(self.hass,requested=self.z)
            return
        self.z.revision+=1
        if option=="Spento" and self.z.stop_sent is not None and dt.now().timestamp()-self.z.stop_sent>=30:
            self.z.stop_sent=None
        self.z.mode=option
        self.z.until=dt.now().timestamp()+1800
        self.z.override=None
        self.async_write_ha_state()
        await refresh(self.hass,requested=self.z)

from .engine import REGULATIONS

class Regulation(Base,SelectEntity):
    _attr_options=REGULATIONS
    @property
    def current_option(self):
        return self.z.comfort()["regulation"]

    async def async_select_option(self,option):
        await self.z.configure("regulation",option)

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Regulation(entry.runtime_data,"regulation","Regolazione","thermostat"),Profile(entry.runtime_data,"mode","Profilo locale","tune")])
