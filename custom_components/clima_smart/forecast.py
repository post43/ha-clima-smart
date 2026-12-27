"""Shared hourly forecasts. Never block the regulation loop on provider I/O."""
import asyncio
from datetime import datetime
from .engine import numeric

def hourly(rows,now):
    points=[]
    for row in rows:
        try:
            t=datetime.fromisoformat(str(row["datetime"]))
            value=numeric(row.get("temperature"))
            if t.tzinfo and 0<t.timestamp()-now<=10800 and value is not None and -50<value<60:
                points.append((t.timestamp(),value))
        except (ValueError,TypeError,KeyError):
            continue
    return sorted(points)

async def fetch(hass,eid,item,stamp):
    try:
        result=await asyncio.wait_for(hass.services.async_call(
            "weather","get_forecasts",{"type":"hourly","entity_id":eid},
            blocking=True,return_response=True),20)
        item["rows"]=hourly(result[eid]["forecast"],stamp)
    except Exception:
        item["rows"]=[]
    finally:
        item["busy"]=False

def weather(hass,eid,stamp):
    if not eid:
        return None,None
    state=hass.states.get(eid)
    if not state or state.state in ("unknown","unavailable") or state.attributes.get("temperature_unit")!="°C":
        return None,None
    temp=numeric(state.attributes.get("temperature"))
    if temp is None or not -50<temp<60:
        return None,None
    cache=hass.data.setdefault("clima_smart_forecasts",{})
    item=cache.setdefault(eid,{"next":0,"rows":[],"busy":False})
    if not item["busy"] and stamp>=item["next"]:
        item.update(busy=True,next=stamp+1800)
        hass.async_create_task(fetch(hass,eid,item,stamp))
    rows=[p for p in item["rows"] if stamp<p[0]<=stamp+7200]
    return temp,min(rows,key=lambda p:abs(p[0]-stamp-3600))[1] if rows else None
