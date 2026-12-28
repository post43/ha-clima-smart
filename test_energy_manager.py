"""Simulate the complete site without talking to real HVAC devices."""
from test_handoff import cs,NS,asyncio,datetime
from clima_smart.energy_manager import Manager
from datetime import timedelta

async def run():
    calls=[]
    async def send(domain,service,args,**kwargs):
        calls.append(args)
    start=datetime.datetime(2026,12,28,10)
    meter=NS(state="2.4",attributes={"unit_of_measurement":"kW"},last_reported=start)
    hass=NS(data={},states={"sensor.site":meter},services=NS(async_call=send),
            config_entries=NS(async_entries=lambda _:[]))
    zones=[]
    for i,group in enumerate(["D1","D1","D2","D2","",""]):
        eid=f"climate.z{i}"
        hass.states[eid]=NS(state="off",attributes=dict(current_temperature=18,temperature=21,
                                                     hvac_modes=["heat","cool","off"]))
        d=dict(split=eid,name=eid,vmc=False,group=group,priority=i+1,enabled=True,
               energy_manager=True,start_gap=60,reserve=300,limit=4000,watts=1000,
               meter="sensor.site",winter=21,summer=26,delay=5)
        z=cs.Zone(hass,NS(options={},data=d))
        z.last=0
        zones.append(z)
    manager=Manager()
    shared=hass.data[cs.DOMAIN]=dict(zones=zones,last=0,lock=asyncio.Lock(),manager=manager)
    def tick(sec):
        t=start+timedelta(seconds=sec)
        rows=[z.read(t) for z in zones]
        cut=cs.shed(rows)
        manager.allocate(rows,t.timestamp(),cut)
        return rows,cut,t.timestamp()
    rows,cut,s=tick(0)
    assert rows[0]["manager"]["available"]==1300
    assert [r["manager"]["queue"] for r in rows]==[1,2,3,4,5,6]
    for z,r in reversed(list(zip(zones,rows))):
        await z.drive(r,rows,cut,s,shared)
    assert calls==[dict(entity_id="climate.z0",hvac_mode="heat")]
    hass.states["climate.z0"].state="heat"
    rows,_,_=tick(10)
    assert rows[1]["manager"]["held"]==1000
    rows,_,_=tick(80)
    assert rows[1]["defer"]=="Margine insufficiente"
    meter.last_reported=start+timedelta(seconds=90)
    rows,_,_=tick(90)
    assert rows[1]["manager"]["queue"]==1
    meter.state="unavailable"
    assert tick(95)[0][1]["defer"]=="Misuratore assente"
    meter.state="2.4"
    assert tick(401)[0][1]["defer"]=="Misura non aggiornata"
    meter.last_reported=start+timedelta(seconds=410)
    hass.states["climate.z1"].state="heat"
    meter.state="4.3"
    rows,cut,s=tick(410)
    assert cut=={"climate.z1"}
    meter.state="1"
    hass.states["climate.z0"].state="off"
    hass.states["climate.z1"].state="off"
    rows,_,s=tick(420)
    rows,_,s=tick(750)
    assert rows[0]["manager"]["queue"] is None
    for z in zones:
        z.d.update(meter=None,limit=0,watts=0)
    rows,_,s=tick(760)
    for r in rows:
        r.pop("defer",None)
    rows[0].update(owner="VMC Smart",auto=False,priority=99,vmc_start=True,
                   vmc={"ac_goal":21,"t0":19,"ac_period":"Ridotta","ac_status":"OK"})
    manager.allocate(rows,s,set())
    assert rows[0]["manager"]["queue"]==1 and rows[0]["manager"]["available"] is None
    await zones[0].drive(rows[0],rows,set(),s,shared)
    assert not hass.data["clima_smart_advice"]["climate.z0"]["reduce"]
    assert len(calls)==1
    assert manager.check(rows[4],rows,s)=="Precedenza VMC"
    for r in rows:
        r["energy_manager"]=False
        r.pop("manager",None)
    manager.allocate(rows,s,set())
    assert not any("manager" in r for r in rows)
    print("OK • sei zone, coda, carichi, misure, limiti, priorità VMC, esclusione")

if __name__=="__main__":
    asyncio.run(run())
