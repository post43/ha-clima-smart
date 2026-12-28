"""Offline diagnostic tests. No HA connection or commands."""
import sys
import asyncio
import tracemalloc
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).parent/"custom_components/clima_smart"))
from trace_log import KEY, History, Monitor

def state(value):
    return NS(state=value,attributes={})

async def main():
    hass=NS(data={},loop=asyncio.get_running_loop())
    monitor=Monitor(hass)
    assert monitor.snapshot()==dict(enabled=False,events=[])
    monitor.bind=lambda:None
    monitor.set_enabled(True)
    log=monitor.log
    log.names={"a":"Ambulatorio","b":"Volontari"}
    log.groups={"a":"D1","b":"D1"}
    for i in range(3):
        log.change("a",state("off"),state("heat"),1200*i)
        log.change("b",state("off"),state("heat"),1200*i+1)
    assert sum(e[2]=="Anomalia" for e in log.events)==5
    log.change("a",state("heat"),state("heat"))
    assert len(log.events)==11
    log.aux["p"]=("a","Power Switch")
    log.change("p",state("off"),state("on"))
    assert log.events[-1][2]=="Power Switch"
    monitor.command("a","VMC Smart","set_hvac_mode",{"hvac_mode":"off"})
    assert monitor.snapshot()["events"][0][2]=="VMC Smart"
    tracemalloc.start()
    for i in range(10000):
        log.record('a','Stato split',str(i)+' · '+'X'*210)
    used,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("RAM buffer test",used,"peak",peak)
    assert len(log.events)==200 and log.events[0][3].startswith('9800')
    stop=[]
    monitor.stop=lambda:stop.append(True)
    seen=[]
    monitor.clients[0]=seen.append
    monitor.notify()
    pending=monitor.pending
    monitor.set_enabled(False)
    assert pending.cancelled() and stop==[True] and KEY not in hass.data
    assert seen[-1]==dict(enabled=False,events=[]) and monitor.log is None
    monitor.set_enabled(True)
    assert not monitor.log.events
    monitor.set_enabled(False)
    print("OK • anomaly, ring, disable, clear and restart")
if __name__=="__main__":
    asyncio.run(main())
