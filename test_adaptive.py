from test_handoff import cs,vm,NS,asyncio,datetime
from clima_smart.forecast import hourly
from clima_smart.engine import plan
from clima_smart.learning import Thermal

def test_outside():
    m=Thermal()
    for i in range(91):
        m.passive(i*60,21-i/60,10,True)
    assert len(m.data['drift'])==3
    m.data['heat']=[.05]*3
    assert 60<m.weather_adjust(60,'heat',10,-5)<=72
    assert m.weather_adjust(60,'heat',10,None)==60
    assert m.weather_adjust(60,'heat',10,20)<60
    assert m.weather_adjust(60,'heat',10,-40)==72
    m.passive(5500,19,10,False)
    assert m.idle is None
    now=datetime.datetime.now(datetime.timezone.utc)
    assert len(hourly([dict(datetime=(now+datetime.timedelta(hours=h)).isoformat(),temperature=5) for h in (-1,1,7)],now.timestamp()))==1
    assert plan("Automatica","auto",18,21,"heat","off","on","on",False,False)[0]=="heat"
    assert plan("Automatica","auto",26,23,"cool","off","on","on",True,False)[0] is None
    assert plan("Manuale","auto",18,21,"heat","off","on","on",False,False)[0] is None

async def test_auto():
    calls=[]
    async def send(*args,**kw):
        calls.append(args)
    eid="climate.example"
    s=NS(state="auto",attributes=dict(hvac_modes=["cool","heat","auto","off"],temperature=21,current_temperature=18,supported_features=937))
    e=NS(options={"split":eid},data={},state=NS(value="loaded"))
    hass=NS(data={},states={eid:s},services=NS(async_call=send),config_entries=NS(async_entries=lambda d:[e] if d=="vmc_smart" else []))
    h=e.runtime_data=NS(entry=e,hass=hass,lock=asyncio.Lock(),closed=False,sources={},values=dict(season_now="Inverno",status="Conferma software",t0=18),p=dict(ac_enabled=True,ac_heat=21,ac_start=True,ac_set=True,ac_bound=eid,ac_presence=False,ac_free=False,ac_prev=['auto',21],mode='ACH'))
    h.split=vm.Split(h)
    h.split.ready=True
    vm.split_period=lambda *args:'Comfort'
    now=datetime.datetime.now()
    assert 'protetta' in await h.split.step(now)
    advice=dict(expires=now.timestamp()+30,manage_auto=True,blocked=True)
    hass.data['clima_smart_advice']={eid:advice}
    assert 'esterna' in await h.split.step(now)
    advice["blocked"]=False
    assert not calls
    await h.split.step(now)
    assert calls[-1][2]['hvac_mode']=='heat'
    print('OK · Auto stagionale, consenso VMC e blocco dual, meteo e deriva')

if __name__=='__main__':
    test_outside()
    asyncio.run(test_auto())
