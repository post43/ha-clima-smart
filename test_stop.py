from test_handoff import cs,NS,asyncio,datetime

async def scenario():
    calls=[]
    async def send(domain,service,args,**kw):
        calls.append((service,args))
    now=datetime.datetime.now()
    stamp=now.timestamp()
    eid="climate.example"
    state=NS(state="heat",attributes=dict(current_temperature=20,temperature=23,hvac_modes=["heat","cool","off"]))
    hass=NS(data={},states={eid:state},services=NS(async_call=send),config_entries=NS(async_entries=lambda _:[]))
    zone=cs.Zone(hass,NS(options={},data=dict(split=eid,name="Ufficio",vmc=False,group="D2",priority=3,enabled=True,limit=0,winter=21,summer=26,delay=5)))
    shared=dict(zones=[zone],last=stamp-1)
    zone.mode="Spento"
    async def tick(offset):
        row=zone.read(now+datetime.timedelta(seconds=offset))
        return await zone.drive(row,[row],set(),stamp+offset,shared)
    assert 'conferma' in await tick(0)
    assert calls==[('set_hvac_mode',{'entity_id':eid,'hvac_mode':'off'})]
    assert 'conferma' in await tick(15) and len(calls)==1
    assert 'non confermato' in await tick(31) and len(calls)==1
    state.state='off'
    assert await tick(32)=='Spento'
    zone.mode='Caldo'
    assert 'Attesa caldo' in await tick(33) and zone.info['wait_seconds']==299
    assert len(calls)==1
    await tick(333)
    assert calls[-1][1]['hvac_mode']=='heat'
    state.state='heat'
    zone.mode='Freddo'
    assert 'conferma' in await tick(334)
    assert calls[-1][1]['hvac_mode']=='off'
    zone.mode='Spento'
    zone.required=True
    assert await tick(335)=='Attesa VMC'
    assert len(calls)==3
    print('OK · stop immediato, conferma, ritardo riavvio, cambio, VMC')

asyncio.run(scenario())
