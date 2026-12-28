"""Observational forecasts only. No HA calls or changes to the control plan."""
from math import ceil, exp
from statistics import median


def valid(t):
    return t is not None and -5 < t < 50


def rates(data, mode):
    values = data.get(mode, [])
    return round(60 * median(values), 2) if len(values) >= 3 else None


def predict(data, temp, outdoor, weather, neighbor):
    """Match half-hour observations by indoor/outdoor and adjacent gradients."""
    history = data.get("twin", {}).get("idle", [])
    drift = data.get("drift", [])
    result = []
    value = temp
    adjacent = False
    methods = []
    for step in (1, 2):
        ambient = outdoor
        if outdoor is not None and weather is not None:
            ambient += (weather-outdoor)*(step-0.5)/2
        candidates = []
        for start, outside, nearby, change in history:
            if abs(value-start)>3 or (outside is None)!=(ambient is None):
                continue
            distance = abs(value-start)
            if ambient is not None:
                gap = abs((outside-start)-(ambient-value))
                if gap>5:
                    continue
                distance += gap
            if neighbor is not None and nearby is not None:
                distance += abs((nearby-start)-(neighbor-value))
            candidates.append((distance,change,nearby is not None))
        if len(candidates)>=3:
            chosen = sorted(candidates,key=lambda x:x[0])[:9]
            value += median(row[1] for row in chosen)
            adjacent |= neighbor is not None and any(row[2] for row in chosen)
            methods.append("storico")
        elif len(drift)>=3 and ambient is not None:
            value = ambient+(value-ambient)*exp(-median(drift)/2)
            methods.append("dispersione")
        else:
            break
        result.append(round(value,2))
    return (result+[None,None])[:2], "+".join(dict.fromkeys(methods)), adjacent


class Twin:
    def __init__(self):
        self.interval = self.energy = self.last = None

    def update(self,model,row,stamp,nearby=None):
        data = model.data
        temp = row["temperature"]
        outdoor = row["outdoor"]
        neighbor = nearby if valid(nearby) else None
        mode = row["current"]
        cfg = [row.get(k) for k in ("weather","neighbor","split_meter","window","compressor")]
        mem = data.get("twin",{})
        if mem.get("config")!=cfg:
            mem = data["twin"] = dict(config=cfg,idle=[],errors=[],heat=[],cool=[])
            self.interval = self.energy = None
            model.dirty = True
        elapsed = stamp-self.last if self.last is not None else 0
        self.last = stamp
        if not 0<=elapsed<=90:
            self.interval = self.energy = None
        clean = (valid(temp) and row["window_state"]=="off" and mode in ("heat","cool","off")
                 and row["owner"]!="Attesa VMC")
        idle = clean and mode=="off" and row["compressor"]!="on" and row.get("hvac_action") in (None,"idle","off")
        if not idle:
            self.interval = None
        elif self.interval:
            start,initial,ambient,adjacent,forecast = self.interval
            duration = stamp-start
            if abs(temp-initial)>3 or (ambient is None)!=(outdoor is None):
                self.interval = None
            elif duration>=1800:
                if duration<=1890:
                    delta = round((temp-initial)*1800/duration,3)
                    mem["idle"] = (mem["idle"]+[[initial,ambient,adjacent,delta]])[-48:]
                    if forecast is not None:
                        mem["errors"] = (mem["errors"]+[round(abs(temp-forecast),3)])[-24:]
                    model.dirty = True
                self.interval = None
        watts = row.get("split_power")
        if (not clean or mode=="off" or row["compressor"]=="off" or watts is None
                or watts<=max(0,row.get("activity_watts",0))
                or row.get("hvac_action") not in (None,"heating" if mode=="heat" else "cooling")):
            self.energy = None
        elif not self.energy or self.energy[0]!=mode:
            self.energy = [mode,stamp,temp,watts,0.0]
        else:
            block = self.energy
            block[4] += (block[3]+watts)*elapsed/7200000
            block[3] = watts
            if stamp-block[1]>=900:
                gain = (temp-block[2])*(1 if mode=="heat" else -1)
                if 0<=gain<=4 and block[4]>=0.02:
                    mem[mode]=(mem[mode]+[round(gain/block[4],2)])[-24:]
                    model.dirty=True
                self.energy=None
        values,method,adjacent = ([None,None],"",False)
        if clean:
            values,method,adjacent=predict(data,temp,outdoor,row["forecast"],neighbor)
        if idle and self.interval is None:
            self.interval=(stamp,temp,outdoor,neighbor,values[0])
        errors=mem["errors"]
        out = dict(off30=values[0],off60=values[1],method=method,adjacent=adjacent,
                   idle_count=len(mem["idle"]),checks=len(errors),
                   mae=round(sum(errors)/len(errors),2) if len(errors)>=3 else None)
        for key in ("heat","cool"):
            out[key]=rates(data,key)
            out[key+"_count"]=len(data.get(key,[]))
            out[key+"_per_kwh"]=median(mem[key]) if len(mem[key])>=3 else None
        if not clean:
            out["note"]="Verifica sonda, finestra e disponibilità"
            return out
        if not method:
            out["note"]="Apprendimento a split spento"
        if row["owner"]=="VMC Smart":
            goal=row["vmc"].get("ac_goal")
        elif row["auto"] and row["profile"]!="Spento":
            goal=row["goal"]
        else:
            goal=None
        season=row["season"]
        if goal is not None and out[season]:
            gap=(goal-temp)*(1 if season=="heat" else -1)
            if gap>0:
                eta=model.estimate(temp,goal,season)
                out["minutes"]=model.weather_adjust(eta,season,outdoor,row["forecast"])
                out["target"]=goal
                out["direction"]=season
        left=row.get("starts_in")
        if (row["owner"]=="Clima Smart" and mode=="off" and left and 0<left<=60
                and row["occupied"]=="on" and values[1] is not None and row.get("lead_max")):
            # Compare passive drift and active recovery at each possible start.
            def passive(m):
                if m<=30:
                    return temp+(values[0]-temp)*m/30
                return values[0]+(values[1]-values[0])*(m-30)/30
            target=row.get("ordinary_target")
            kind=season
            end=passive(left)
            if row["virtual"] and row["comfort"]["regulation"]=="Auto caldo/freddo":
                low,high=row["comfort"]["heat_min"],row["comfort"]["cool_max"]
                if low<=end<=high:
                    return out
                kind="heat" if end<low else "cool"
                target=low if kind=="heat" else high
            if target is not None and out[kind] and (target-end)*(1 if kind=="heat" else -1)>0:
                for lead in range(min(left,row["lead_max"])+1):
                    gap=(target-passive(left-lead))*(1 if kind=="heat" else -1)
                    if lead*out[kind]/60>=gap:
                        out.update(start_at=int(stamp+(left-lead)*60),by=int(stamp+left*60),
                                   next_goal=target)
                        break
                else:
                    out["short_lead"]=True
        return out
