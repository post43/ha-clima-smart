import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector as sel
from homeassistant.core import callback

DOMAIN = "clima_smart"
FIELDS = dict(split="climate", temperature="sensor", humidity="sensor", neighbor="sensor", window="binary_sensor",
              presence="binary_sensor", schedule="schedule", meter="sensor", energy="sensor", weather="weather", compressor="binary_sensor", split_meter="sensor")
DEFAULTS = dict(energy_manager=False, reserve=0, start_gap=60, twin_enabled=True, group="", priority=3, winter=21, summer=26, delay=5, watts=0, limit=0,
                tariff=0.0, activity_watts=0, lead_max=0, away_delay=0, humidex=True, learn_presence=False, preferences=False, manage_auto=True, vmc=False, enabled=False)

def form(data):
    schema = {vol.Required("name", default=data.get("name","")): str}
    for key, domain in FIELDS.items():
        field = vol.Required if key=="split" else vol.Optional
        schema[field(key,description={"suggested_value":data.get(key)})] = sel.EntitySelector(
            sel.EntitySelectorConfig(domain=domain))
    for k,v in DEFAULTS.items():
        check = type(v)
        if check in (int,float):
            lo,hi = {"start_gap":(30,600),"lead_max":(0,120),"away_delay":(0,240),"winter":(16,30),"summer":(16,30),"priority":(1,99),"delay":(1,60)}.get(k,(0,1000000))
            check = vol.All(vol.Coerce(check),vol.Range(min=lo,max=hi))
        schema[vol.Optional(k,default=data.get(k,v))]=check
    return vol.Schema(schema)

def prepare(hass,d,own=None):
    for key,value in DEFAULTS.items():
        d.setdefault(key,value)
    if not d["name"].strip() or any(e.entry_id!=own and (e.options or e.data)["split"]==d["split"]
        for e in hass.config_entries.async_entries(DOMAIN)):
        return "duplicate"
    if d.get("split_meter") and (d.get("meter")==d["split_meter"] or any(
        e.entry_id!=own and d["split_meter"] in ((e.options or e.data).get("split_meter"),(e.options or e.data).get("meter"))
        for e in hass.config_entries.async_entries(DOMAIN))):
        return "dedicated"
    if d["activity_watts"] and not d.get("split_meter"):
        return "dedicated"
    if d["energy_manager"] and (d["reserve"] and not d["limit"] or
                                d["limit"] and d["reserve"]+d["watts"]>d["limit"]):
        return "budget"
    if d["limit"] and (not d.get("meter") or not d["watts"]):
        return "power"
    if any(e.options.get("split")==d["split"] for e in hass.config_entries.async_entries("vmc_smart")):
        d["vmc"]=True

class Flow(config_entries.ConfigFlow,domain=DOMAIN):
    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()

    async def async_step_user(self,user_input=None):
        errors={}
        if user_input:
            error=prepare(self.hass,user_input)
            if not error:
                return self.async_create_entry(title=user_input["name"],data=user_input)
            errors["base"]=error
        return self.async_show_form(step_id="user",data_schema=form(user_input or {}),errors=errors)

class Options(config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        e=self.config_entry
        errors={}
        if user_input:
            error=prepare(self.hass,user_input,e.entry_id)
            if not error:
                return self.async_create_entry(title="",data=user_input)
            errors["base"]=error
        return self.async_show_form(step_id="init",data_schema=form(user_input or e.options or e.data),errors=errors)
