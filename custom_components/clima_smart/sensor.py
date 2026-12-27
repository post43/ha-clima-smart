from homeassistant.components.sensor import SensorEntity
from .base import Base

class Status(Base,SensorEntity):
    @property
    def native_value(self):
        return self.z.status

    @property
    def extra_state_attributes(self):
        return {"clima_smart":True,**self.z.info}

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Status(entry.runtime_data,"status","Stato clima","air-conditioner")])
