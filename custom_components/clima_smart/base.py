from homeassistant.helpers.entity import Entity

class Base(Entity):
    _attr_should_poll=False
    _attr_has_entity_name=True
    def __init__(self,z,key,name,icon):
        self.z=z
        self._attr_unique_id=z.entry.entry_id+"_"+key
        self._attr_name=name
        self._attr_icon="mdi:"+icon
        self._attr_device_info={"identifiers":{("clima_smart",z.entry.entry_id)},"name":z.d["name"],"manufacturer":"Clima Smart"}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.z.listeners.append(self.async_write_ha_state)
        self.async_on_remove(lambda:self.z.listeners.remove(self.async_write_ha_state))
