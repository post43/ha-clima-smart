from homeassistant.components.sensor import SensorEntity
from .split_options import view
from homeassistant.helpers import entity_registry as er
from .base import Base
from .engine import LIMITS

class Status(Base,SensorEntity):
    @property
    def native_value(self):
        return self.z.status

    @property
    def extra_state_attributes(self):
        registry=er.async_get(self.hass)
        prefix=self.z.entry.entry_id+"_"
        return {"clima_smart":True,"split_options":view(self.z,False),**self.z.info,
                "comfort_entities":{k:registry.async_get_entity_id("select" if k=="regulation" else "number",
                                      "clima_smart",prefix+k) for k in ["regulation",*LIMITS]},
                "profile_entity":registry.async_get_entity_id("select","clima_smart",prefix+"mode"),
                "target_entity":registry.async_get_entity_id("number","clima_smart",prefix+"goal")}

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Status(entry.runtime_data,"status","Stato clima","air-conditioner")])
