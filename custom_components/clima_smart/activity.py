"""Observational only. No actuator or thermostat decisions depend on this module."""
from collections import deque
from statistics import median

class Activity:
    def __init__(self):
        self.history=deque(maxlen=40)
        self.mode=None

    def trend(self,now,mode,temp):
        h=self.history
        if mode!=self.mode or temp is None or (h and not 0<=now-h[-1][0]<=90):
            h.clear()
        self.mode=mode
        if temp is None:
            return None
        if not h or now-h[-1][0]>=14:
            h.append((now,temp))
        while h and now-h[0][0]>600:
            h.popleft()
        if len(h)<6 or h[-1][0]-h[0][0]<240:
            return None
        first=median(x[1] for x in list(h)[:3])
        last=median(x[1] for x in list(h)[-3:])
        return round((last-first)*60/(h[-2][0]-h[1][0]),4)

    def evaluate(self,stamp,row,rows,model):
        mode=row["current"]
        temp=row["temperature"]
        goal=row.get("split_target")
        slope=self.trend(stamp,mode,temp)
        def result(code,source,why):
            return dict(activity=code,activity_source=source,activity_reason=why,
                        trend_c_per_hour=None if slope is None else round(slope*60,2))
        if mode in (None,"unknown","unavailable"):
            return result("unknown","unknown","Split non disponibile")
        if mode=="off":
            return result("off","device","Split spento")
        action=row.get("hvac_action")
        if action in ("heating","cooling","drying","fan","fan_only","idle","off","preheating","defrosting"):
            return result(action,"device","Attività dichiarata dallo split")
        if mode in ("fan_only","dry"):
            return result("fan" if mode=="fan_only" else "drying","estimate","Modalità selezionata")
        if mode not in ("auto","heat_cool","heat","cool"):
            return result("unknown","unknown","Modalità non riconosciuta")
        if temp is None or goal is None:
            return result("unknown","unknown","Temperatura o obiettivo assente")
        delta=round(goal-temp,4)
        season=mode if mode in ("heat","cool") else ("heat" if delta>0 else "cool")
        sign=1 if season=="heat" else -1
        demand=sign*delta
        code="heating" if season=="heat" else "cooling"
        peers=[r for r in rows if row.get("group") and r["group"]==row["group"] and r["split"]!=row["split"]]
        for peer in peers:
            if peer["current"] in ("off","unavailable","unknown",None):
                continue
            other=peer.get("hvac_action")
            if other==("cooling" if season=="heat" else "heating") or (
                peer["current"]==("cool" if season=="heat" else "heat") and other not in ("idle","off")):
                return result("idle","estimate","Richiesta opposta sul dual")
        if row.get("compressor")=="off":
            return result("reached" if abs(delta)<=.3 else "idle","estimate","Sensore compressore fermo")
        if row.get("compressor")=="on" and (mode in ("heat","cool") or abs(delta)>.3):
            return result(code,"estimate","Compressore attivo, direzione stimata")
        watts=row.get("split_power")
        threshold=row.get("activity_watts",0)
        if watts is not None and threshold>0:
            if watts<threshold:
                return result("reached" if abs(delta)<=.3 else "idle","estimate","Potenza dedicata sotto soglia")
            if demand>.3:
                return result(code,"estimate","Assorbimento dedicato e richiesta termica")
        if abs(delta)<=.3:
            return result("reached","estimate","Entro 0,3 °C dal setpoint")
        if demand<0:
            return result("idle","estimate","Nessuna richiesta nella modalità selezionata")
        rates=model.data.get(season,[])
        minimum=max(.01,min(.04,.25*median(rates))) if len(rates)>=3 else .015
        drift=(row.get("drift_per_hour") or 0)/60
        if slope is not None:
            progress=sign*(slope-drift)
            if progress>=minimum:
                return result(code,"estimate","Andamento termico coerente con la richiesta")
            if progress<=-minimum:
                return result("idle","estimate","Temperatura in direzione opposta")
            if demand<.8:
                return result("holding","estimate","Temperatura stabile vicino al setpoint")
        fan=str(row.get("fan_mode") or "").lower()
        if demand>=(.5 if fan in ("high","strong","turbo","mid-high") else .8):
            return result(code,"estimate","Scarto dal setpoint e modalità impostata")
        return result("idle","estimate","In attesa di andamento termico")
