"""Simulated zone tests, no connection to real splits."""
from test_handoff import cs,NS,asyncio,datetime

async def main():
    calls=[]
    async def send(domain,service,args,**kw):
        calls.append(args)
    start=datetime.datetime(2026,12,28,10)
    eid="climate.example"
    state=NS(state="off",attributes=dict(hvac_modes=["heat","cool","off"],temperature=21))
    schedule=NS(state="on",attributes={})
    hass=NS(data={},states={eid:state,"schedule.open":schedule},services=NS(async_call=send),
            config_entries=NS(async_entries=lambda _:[]))
    zone=cs.Zone(hass,NS(options={},data=dict(split=eid,name="Zona",vmc=False,group="",priority=1,
            enabled=True,limit=0,winter=21,summer=26,delay=5,schedule="schedule.open")))
    shared=dict(zones=[zone],last=0,lock=asyncio.Lock())
    hass.data[cs.DOMAIN]=shared
    zone.last=0
    assert zone.comfort()["regulation"]=="Standard"
    zone.model.data["comfort"]=dict(regulation="Auto caldo/freddo")
    async def check(sec,temp,mode="off",peer=None):
        calls.clear()
        state.state=mode
        state.attributes["current_temperature"]=temp
        now=start+datetime.timedelta(seconds=sec)
        row=zone.read(now)
        status=await zone.drive(row,[row,peer] if peer else [row],set(),now.timestamp(),shared)
        return calls[0].get("hvac_mode") if calls else status
    assert await check(0,23)=="In fascia"
    assert await check(40,26.5)=="cool"
    assert "Attesa" in await check(60,26,"cool")
    assert await check(380,26,"cool")=="off"
    assert "inversione" in await check(400,18)
    assert "inversione" in await check(999,18)
    assert await check(1000,20.5)=="heat"
    schedule.state="off"
    assert await check(1400,20)=="In fascia" and zone.info["reduced"]
    assert zone.info["comfort_range"]==[19,29]
    assert await check(1800,18.5)=="heat"
    zone.d["group"]="Dual"
    peer=dict(limit=0,current="heat",owner="Clima Smart",group="Dual",split="climate.peer",state=None)
    assert await check(2200,30,peer=peer)=="Vincolo unità esterna"
    zone.d["window"]="binary_sensor.window"
    hass.states["binary_sensor.window"]=NS(state="on")
    assert "Finestra" in await check(2600,30)
    zone.mode="Manuale"
    assert await check(3000,30)=="Manuale"
    assert not calls
    zone.required=True
    assert await check(3500,30)=="Attesa VMC"
    assert not calls
    print("OK • stagioni, soglie, ridotta, inversione, gruppo, finestra, manuale e autorità")

if __name__=="__main__":
    asyncio.run(main())
