from test_handoff import cs,NS,asyncio,datetime,stub
stub("homeassistant.exceptions",HomeAssistantError=RuntimeError)

async def run():
    log=[]
    async def send(domain,service,args,**kw):
        log.append((service,args))
    now=datetime.datetime.now().timestamp()
    eid="climate.example"
    state=NS(state="heat",attributes=dict(current_temperature=24,temperature=21,hvac_modes=["heat","auto","cool","off","fan_only","dry"],supported_features=937))
    hass=NS(data={},states={eid:state},services=NS(async_call=send),config_entries=NS(async_entries=lambda _:[]))
    zone=cs.Zone(hass,NS(options={},data=dict(split=eid,name="Zona",vmc=False,group="D1",priority=3,enabled=True,limit=0,winter=21,summer=26,delay=5)))
    shared=hass.data["clima_smart"]=dict(zones=[zone],last=now,lock=asyncio.Lock())
    await zone.direct(target=23)
    await zone.direct(target=22)
    assert [a[1]["temperature"] for a in log]==[23,22]
    await zone.direct(option='Freddo')
    assert log[-1]==("set_hvac_mode",dict(entity_id=eid,hvac_mode="cool"))
    state.state='cool'
    await zone.direct(option='Ventilazione')
    assert log[-1][1]["hvac_mode"]=="fan_only" and zone.mode=="Manuale"
    state.state="off"
    await zone.direct(target=24)
    assert len(log)==4 and zone.override==24
    async def blocked():
        try:
            await zone.direct(option='Caldo')
        except RuntimeError:
            return
        raise AssertionError('Expected control guard')
    await blocked()
    zone.off_since=now-400
    peer=NS(d={"group":"D1","name":"Seconda"},read=lambda _:dict(current="cool",owner="Clima Smart"))
    shared['zones'].append(peer)
    await blocked()
    shared['zones'].pop()
    zone.required=True
    await blocked()
    zone.required=False
    zone.d['enabled']=False
    await blocked()
    assert len(log)==4
    zone.d['enabled']=True
    await zone.direct(option='Caldo')
    assert log[-1][1]["hvac_mode"]=="heat"
    print("OK · temperatura consecutiva, cambio diretto, ventola, stop, dual, VMC, monitor")
asyncio.run(run())
