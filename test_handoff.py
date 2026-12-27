"""Simula la dipendenza Home Assistant senza collegare dispositivi."""
import asyncio,sys,types,datetime,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
root=Path(__file__).parent
def stub(name,**kw):
    obj=types.ModuleType(name)
    vars(obj).update(kw)
    sys.modules[name]=obj
stub("homeassistant")
stub("homeassistant.helpers")
stub("homeassistant.helpers.event",async_track_time_interval=None)
stub("homeassistant.util",dt=datetime.datetime)
stub("homeassistant.exceptions",HomeAssistantError=Exception)
stub("vmc")
stub("vmc.engine",SPLIT_PROFILES=[],number=float,split_period=lambda *a:"Fuori fascia")
stub("vmc.probes",SETTINGS={})
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,root/path)
    obj=importlib.util.module_from_spec(spec)
    sys.modules[name]=obj
    spec.loader.exec_module(obj)
    return obj
cs=load("clima_smart","custom_components/clima_smart/__init__.py")
vm=load("vmc.split","tests/fixtures/vmc_390_split.py")
async def main():
    calls=[]
    async def send(*args,**kwargs):
        calls.append(args)
    eid="climate.ambulatorio"
    s=NS(state="off",attributes={"current_temperature":18,"hvac_modes":["off","heat"]})
    e=NS(options={"split":eid},data={},state=NS(value="loaded"))
    hass=NS(data={},states={eid:s},services=NS(async_call=send),config_entries=NS(async_entries=lambda d:[e] if d=="vmc_smart" else []))
    h=e.runtime_data=NS(entry=e,hass=hass,lock=asyncio.Lock(),closed=False,sources={},values={"season_now":"Inverno"},p=dict(ac_enabled=True,ac_heat=21,ac_start=True))
    h.split=vm.Split(h)
    z=cs.Zone(hass,NS(options={},data=dict(split=eid,name="Ambulatorio",vmc=True,group="",priority=1,enabled=True,limit=0,winter=21,summer=26,delay=5)))
    z.last=0
    shared=dict(zones=[z],last=0)
    async def check():
        now=datetime.datetime.now()
        r=z.read(now)
        await z.drive(r,[r],set(),now.timestamp(),shared)
    await check()
    assert not calls and z.authority()=="VMC Smart"
    h.split.change("ac_enabled",False)
    await check()
    assert len(calls)==1 and calls[0][2]["hvac_mode"]=="heat"
    h.split.change("ac_enabled",True)
    h.p["ac_enabled"]=True
    assert z.authority()=="VMC Smart"
    e.state.value="not_loaded"
    assert z.authority()=="Attesa VMC"
    await check()
    assert len(calls)==1
    print("OK • VMC → Clima → VMC → indisponibile")
async def multi():
    sent=[]
    async def send(domain,service,args,**kwargs):
        sent.append(args["entity_id"])
        states[args["entity_id"]].state=args["hvac_mode"]
    states={}
    hass=NS(data={},states=states,services=NS(async_call=send),config_entries=NS(async_entries=lambda d:[]))
    zones=[]
    for i in range(6):
        eid=f"climate.s{i}"
        states[eid]=NS(state="heat",attributes={"current_temperature":19,"hvac_modes":["heat","cool","off"]})
        z=cs.Zone(hass,NS(options={},data=dict(split=eid,name=eid,vmc=False,group=f"D{i//2}" if i<4 else "",priority=i+1,enabled=True,limit=0,winter=21,summer=26,delay=5)))
        z.mode="Spento"
        z.last=0
        zones.append(z)
    shared=dict(zones=zones,last=0)
    now=datetime.datetime.now()
    for i in range(6):
        rows=[z.read(now) for z in zones]
        for z,r in zip(zones,rows):
            await z.drive(r,rows,set(),now.timestamp()+i*31,shared)
        assert len(sent)==i+1
    assert len(set(sent))==6
    print("OK • sei spegnimenti scaglionati, due dual e due mono")

if __name__=="__main__":
    asyncio.run(main())
    asyncio.run(multi())
