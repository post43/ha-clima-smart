import asyncio
from math import ceil
from datetime import timedelta
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt
from .habits import routine, perceived
from .learning import Thermal
from .activity import Activity
from .twin import Twin
from .energy_manager import Manager, configured
from .forecast import weather
from .engine import owner, numeric, plan, shed, REGULATIONS, LIMITS, PROFILES, limits, cycle

DOMAIN="clima_smart"
DIRECT={"Caldo":"heat","Freddo":"cool","Auto split":"auto","Ventilazione":"fan_only","Deumidifica":"dry"}
MODES=["Automatica","Comfort","Eco","Presenza","Programmata","Manuale","Boost","Caldo","Freddo","Spento","Auto split","Ventilazione","Deumidifica"]

async def async_setup(hass, config):
    from .trace_log import setup
    setup(hass)
    from . import split_options
    split_options.register(hass,DOMAIN,Zone)
    from pathlib import Path
    from homeassistant.components.http import StaticPathConfig
    await hass.http.async_register_static_paths([
        StaticPathConfig("/clima_smart/static", str(Path(__file__).parent / "static"), False)
    ])
    return True

def trace(hass,method,*args):
    monitor=hass.data.get("clima_smart_trace")
    if monitor:
        try:
            getattr(monitor,method)(*args)
        except Exception:
            import logging
            logging.getLogger(__name__).exception("Diagnostica non disponibile")


class Zone:
    def __init__(self,hass,entry):
        self.hass=hass
        self.entry=entry
        self.d=dict(entry.options or entry.data)
        self.mode="Automatica"
        self.override=None
        self.until=0
        self.info={}
        self.status="Sincronizzazione"
        self.listeners=[]
        self.last=dt.now().timestamp()
        self.required=self.d["vmc"]
        self.previous=None
        self.off_since=None
        self.stop_sent=None
        self.revision=0
        self.last_season=None
        self.model=Thermal()
        self.activity=Activity()
        self.twin=Twin()
        self.store=None

    def comfort(self):
        return dict(regulation="Standard",heat_min=self.d["winter"],cool_max=self.d["summer"],
                    night_heat=min(19,self.d["winter"]),night_cool=max(29,self.d["summer"]),
                    band=0.5) | self.model.data.get("comfort",{})

    async def configure(self,key,value):
        from homeassistant.exceptions import HomeAssistantError
        async with self.hass.data[DOMAIN]["lock"]:
            if self.authority()!="Clima Smart" or not self.d["enabled"]:
                raise HomeAssistantError("Zona in monitoraggio o riservata alla VMC")
            cfg=self.comfort()
            cfg[key]=value
            if (cfg["regulation"] not in REGULATIONS or not 0.3<=cfg["band"]<=3 or
                any(not 16<=cfg[k]<=30 for k in LIMITS if k!="band")):
                raise HomeAssistantError("Valore non valido")
            if cfg["regulation"]!="Standard" and not (
                cfg["night_heat"]<=cfg["heat_min"]<cfg["cool_max"]<=cfg["night_cool"]):
                raise HomeAssistantError("Verifica i limiti: ridotta inverno ≤ inverno < estate ≤ ridotta estate")
            self.revision+=1
            self.override=None
            self.model.data["comfort"]=cfg
            if self.store:
                await self.store.async_save(self.model.data)
        await refresh(self.hass,requested=self)

    def persist(self):
        if self.store and self.model.dirty:
            self.store.async_delay_save(lambda: self.model.data,15)
            self.model.dirty=False

    def links(self):
        return [e for e in self.hass.config_entries.async_entries("vmc_smart")
                if e.options.get("split")==self.d["split"]]

    def hub(self):
        links=self.links()
        if len(links)==1 and links[0].state.value=="loaded":
            h=getattr(links[0],"runtime_data",None)
            if h and not h.closed and hasattr(h,"split") and h.sources==links[0].data:
                return h

    def authority(self):
        h=self.hub()
        return owner(self.required,len(self.links()),h.p if h else None,self.d["split"])

    def read(self,now):
        d=self.d
        eid=d["split"]
        if self.links() and not self.required:
            self.required=True
            key="options" if self.entry.options else "data"
            self.hass.config_entries.async_update_entry(self.entry,**{key:{**d,"vmc":True}})
        h=self.hub()
        v=h.values if h else {}
        p=h.p if h else {}
        control=self.authority()
        if self.mode=="Boost" and now.timestamp()>=self.until:
            self.mode="Automatica"
        def state(k,default=None):
            if not d.get(k):
                return default
            s=self.hass.states.get(d[k])
            return s.state if s else None
        s=self.hass.states.get(eid)
        a=s.attributes if s else {}
        current=state("split")
        if self.previous and self.previous!=current:
            self.last=now.timestamp()
            self.off_since=self.last if current=="off" else None
        history=self.model.data
        if current in ("heat","cool") and history.get("running_cycle")!=current:
            history["running_cycle"]=current
            self.model.dirty=True
        if current=="off" and history.get("running_cycle"):
            history["end_cycle"]=[history.pop("running_cycle"),now.timestamp()]
            self.model.dirty=True
        self.previous=current
        if current=="off":
            self.stop_sent=None
        season=("cool" if v["season_now"]=="Estate" else "heat") if v.get("season_now") else (
            "cool" if 5<=now.month<=9 else "heat")
        if control=="Clima Smart" and self.mode in ("Caldo","Freddo"):
            season="heat" if self.mode=="Caldo" else "cool"
        if self.mode=="Manuale" and current in ("heat","cool") and control=="Clima Smart":
            season=current
        temp=numeric(state("temperature",v.get("t0")))
        if temp is None and not d.get("temperature"):
            temp=numeric(a.get("current_temperature"))
        cfg=self.comfort()
        virtual=(control=="Clima Smart" and d["enabled"] and self.mode in PROFILES
                 and cfg["regulation"]!="Standard")
        adaptive=virtual and cfg["regulation"]=="Auto caldo/freddo"
        low,high=limits(cfg,eco=self.mode=="Eco")
        if adaptive:
            season=cycle(current,temp,low,high,season)
        if self.last_season!=season or control!="Clima Smart":
            self.override=None
        self.last_season=season
        goal=self.override or d["winter" if season=="heat" else "summer"]
        if self.mode=="Manuale" and self.override is None and numeric(a.get("temperature")) is not None:
            goal=numeric(a.get("temperature"))
        if self.mode=="Eco" and self.override is None:
            goal=max(16,min(30,goal+(-2 if season=="heat" else 2)))
        if control=="VMC Smart":
            goal=numeric(v.get("ac_goal")) or p["ac_"+season]
        if virtual:
            goal=low if season=="heat" else high
        active=control=="Clima Smart" and d["enabled"]
        window=state("window","off")
        occupied=state("presence",None if self.mode=="Presenza" else "on") if self.mode in ("Presenza","Automatica") else "on"
        period=state("schedule",None if self.mode=="Programmata" else "on") if self.mode in ("Programmata","Automatica") else "on"
        schedule=self.hass.states.get(d["schedule"]) if d.get("schedule") else None
        stamp=now.timestamp()
        model=self.model
        action=a.get("hvac_action")
        compressor=state("compressor")
        compressor=compressor if compressor in ("on","off") else None
        running=current==season and compressor!="off" and action in (None,"heating" if season=="heat" else "cooling")
        outdoor,predicted=weather(self.hass,d.get("weather"),stamp)
        if outdoor is None and not d.get("weather") and v.get("outside_ready"):
            outdoor=numeric(v.get("t1"))
        model.passive(stamp,temp,outdoor,current=="off" and window=="off" and compressor!="on")
        model.observe(stamp,temp,season,running and window=="off" and control!="Attesa VMC")
        away_delay=d.get("away_delay",0)
        reduce_away=active and self.mode=="Automatica" and occupied=="off" and period=="on" and away_delay>0
        eco_away=model.away(stamp,reduce_away,away_delay)
        if reduce_away:
            occupied="on"
            if eco_away:
                goal=max(16,min(30,goal+(-2 if season=="heat" else 2)))
        eta=model.estimate(temp,goal,season)
        predicted_eta=model.weather_adjust(eta,season,outdoor,predicted)
        ordinary_target=goal
        early,starts_in=model.anticipate(now,schedule.attributes.get("next_event") if schedule else None,
            predicted_eta,d.get("lead_max",0),active and period=="off" and occupied=="on" and window=="off"
            and temp is not None and current in ("off",season) and self.mode in ("Programmata","Automatica"))
        if early:
            period="on"
        reduced=virtual and period=="off" and bool(d.get("schedule"))
        if virtual:
            low,high=limits(cfg,reduced,self.mode=="Eco" or eco_away)
            if adaptive:
                season=cycle(current,temp,low,high,season)
            goal=low if season=="heat" else high
            if reduced:
                period="on"
            eta=model.estimate(temp,goal,season)
            predicted_eta=model.weather_adjust(eta,season,outdoor,predicted)
        suggested=model.choice(now,season) if active and d.get("preferences") else None
        meter_state=self.hass.states.get(d["meter"]) if d.get("meter") else None
        reported=getattr(meter_state,"last_reported",None)
        power=numeric(state("meter"))
        if power is not None:
            unit=self.hass.states.get(d["meter"]).attributes.get("unit_of_measurement")
            power=power*1000 if unit=="kW" else power if unit=="W" else None
        split_power=numeric(state("split_meter"))
        if split_power is not None:
            unit=self.hass.states.get(d["split_meter"]).attributes.get("unit_of_measurement")
            split_power=split_power*1000 if unit=="kW" else split_power if unit=="W" else None
        target=numeric(a.get("temperature"))
        if target is None and current!="heat_cool" and (active or control=="VMC Smart"):
            target=numeric(v.get("ac_goal")) if control=="VMC Smart" else goal
        humidity=numeric(state("humidity",v.get("h0",a.get("current_humidity"))))
        pattern=routine(model,now,d.get("presence") if d.get("learn_presence") else None,state("presence"))
        self.persist()
        if d.get("learn_presence") and not d.get("presence"):
            pattern="Configura un sensore di presenza"
        energy=numeric(state("energy"))
        info=dict(enabled=d["enabled"],room=d["name"],split=eid,owner=control,current=current,temperature=temp,
                  humidity=humidity,insights=dict(comfort=perceived(temp,humidity) if d.get("humidex",True) else None,
                  presence=pattern,preferences=bool(d.get("preferences"))),
                  split_power=split_power,split_target=target,
                  outdoor=outdoor,forecast=predicted,forecast_eta=predicted_eta,drift_samples=len(model.data.get("drift",[])),
                  drift_per_hour=self.drift(outdoor,temp),compressor=compressor,
                  capabilities={key:a.get(key) for key in ("hvac_modes","fan_modes","swing_modes","target_temp_step","min_temp","max_temp","supported_features")},
                  fan_mode=a.get("fan_mode"),manage_auto=d.get("manage_auto",True),
                  samples=len(model.data[season]),eta=eta if running or early else None,
                  early=early,starts_in=starts_in,away_eco=eco_away,hvac_action=action,
                  suggestion=suggested if suggested!=goal and not eco_away else None,
                  goal=goal,season=season,profile=self.mode,group=d["group"],priority=d["priority"],
                  power=power,kwh=energy,cost=round(energy*d["tariff"],2) if energy is not None else None,
                  vmc={k:v.get(k) for k in ("t0","t1","h0","h1","changes","status","ac_goal","ac_status","ac_period","q0","q1")})
        info.update(comfort=cfg,virtual=virtual,reduced=reduced,comfort_range=[low,high],
                    end_cycle=self.model.data.get("end_cycle"))
        info["energy_manager"]=bool(d.get("energy_manager"))
        self.info=info
        return {**d,**info,"revision":self.revision,"state":s,"auto":d["enabled"] and self.mode!="Manuale" and control=="Clima Smart",
                "meter_report":reported.timestamp() if reported else None,
                "eligible_at":max(self.last+60*d.get("delay",5),p.get("ac_last",0)+300 if h else 0),
                "vmc_start":p.get("ac_start") and p.get("ac_set"),
                "vmc_band":p.get("ac_band",0.5) if p.get("ac_thermostat") else 0.5,
                "ordinary_target":ordinary_target,"window_state":window,"occupied":occupied,"period":period}

    def drift(self,outdoor,temp):
        from statistics import median
        samples=self.model.data.get("drift",[])
        if len(samples)>=3 and outdoor is not None and temp is not None:
            return round(median(samples)*(outdoor-temp),2)
        return None

    async def direct(self,option=None,target=None):
        """Forward a deliberate user action, excluding automatic scheduler delays."""
        from homeassistant.exceptions import HomeAssistantError
        shared=self.hass.data[DOMAIN]
        async with shared["lock"]:
            now=dt.now()
            stamp=now.timestamp()
            if self not in shared["zones"] or not self.d["enabled"] or self.authority()!="Clima Smart":
                raise HomeAssistantError("Zona non disponibile o sotto controllo VMC")
            row=self.read(now)
            state=row["state"]
            current=row["current"]
            if not state or current in ("unknown","unavailable"):
                raise HomeAssistantError("Split non disponibile")
            eid=row["split"]
            attrs=state.attributes
            mode=DIRECT[option] if option else current
            if option and mode not in attrs.get("hvac_modes",[]):
                raise HomeAssistantError("Modalità non supportata")
            if target is not None and current in ("dry","fan_only","heat_cool"):
                raise HomeAssistantError("La modalità corrente non consente il setpoint singolo")
            if target is not None and (self.mode=="Spento" or row["away_eco"]):
                raise HomeAssistantError("Seleziona un profilo attivo prima di cambiare temperatura")
            if target is not None and current=="off":
                self.override=target
                self.revision+=1
                return
            if row["window_state"]!="off":
                raise HomeAssistantError("Finestra aperta o stato non disponibile")
            if option and mode in ("heat","cool") and row["comfort"]["regulation"]!="Standard":
                last=row.get("end_cycle")
                if current in ("heat","cool") and current!=mode:
                    raise HomeAssistantError("Spegni lo split prima di invertire il ciclo")
                if current=="off" and last and last[0]!=mode and stamp-last[1]<600:
                    raise HomeAssistantError(f"Attesa inversione · riprova fra {ceil(last[1]+600-stamp)} s")
            if option and current=="off" and self.off_since is not None:
                seconds=ceil(self.off_since+60*row["delay"]-stamp)
                if seconds>0:
                    raise HomeAssistantError(f"Protezione riavvio · riprova fra {seconds} s")
            if self.stop_sent is not None and current!="off" and stamp-self.stop_sent<30:
                raise HomeAssistantError("Spegnimento in corso")
            group=row["group"]
            if group:
                if any(e.state.value!="loaded" and (e.options or e.data).get("group")==group
                       for e in self.hass.config_entries.async_entries(DOMAIN)):
                    raise HomeAssistantError("Gruppo incompleto")
                for peer in shared["zones"]:
                    if peer is self or peer.d.get("group")!=group:
                        continue
                    other=peer.read(now)
                    ended=other.get("end_cycle")
                    if (option and mode in ("heat","cool") and current=="off" and ended
                        and row["comfort"]["regulation"]!="Standard"
                        and ended[0]!=mode and stamp-ended[1]<600):
                        raise HomeAssistantError("Attesa inversione unità esterna")
                    if (other["current"]!="off" and not (mode in ("heat","cool") and other["current"]==mode)
                        or other["owner"]=="Attesa VMC"
                        or other["owner"]=="VMC Smart" and other["season"]!=mode):
                        raise HomeAssistantError(f"Conflitto {group} con {peer.d['name']}")
            if row["limit"]:
                extra=row["watts"] if current in ("off","auto") else 0
                limits=[z.d["limit"] for z in shared["zones"] if z.d.get("meter")==row.get("meter") and z.d["limit"]]
                if row["power"] is None or row["power"]+extra>min(limits):
                    raise HomeAssistantError("Limite potenza o misuratore assente")
            if option and current=="off" and configured(row):
                manager=shared.setdefault("manager",Manager())
                configs=[z.d for z in shared["zones"]]
                manager.gap=max((d.get("start_gap",60) for d in configs if configured(d)),default=60)
                why=manager.check(row,configs,stamp)
                if why:
                    raise HomeAssistantError(why)
            if target is not None:
                step=numeric(attrs.get("target_temp_step")) or 1
                lo=numeric(attrs.get("min_temp")) or 16
                hi=numeric(attrs.get("max_temp")) or 30
                if (attrs.get("temperature_unit","°C")!="°C" or not lo<=target<=hi
                    or not int(attrs.get("supported_features",1))&1
                    or abs((target-lo)/step-round((target-lo)/step))>1e-5):
                    raise HomeAssistantError("Temperatura non supportata")
            hub=self.hub()
            async with (hub.lock if hub else asyncio.Lock()):
                if (self.hub() is not hub or self.authority()!="Clima Smart" or self.hass.states.get(eid) is not state
                    or self not in shared["zones"]):
                    raise HomeAssistantError("Stato cambiato, riprova")
                self.revision+=1
                rev=self.revision
                args={"entity_id":eid}
                if option:
                    service="set_hvac_mode"
                    args["hvac_mode"]=mode
                else:
                    service="set_temperature"
                    args["temperature"]=target
                trace(self.hass,"command",eid,"Clima Smart · diretto",service,args)
                await asyncio.wait_for(self.hass.services.async_call("climate",service,args,blocking=True),15)
                shared["last"]=stamp
                if option and current=="off" and configured(row):
                    manager.started(stamp,row)
                if self.revision!=rev:
                    return
                if option:
                    self.last=stamp
                    self.mode=option if option in ("Caldo","Freddo") else "Manuale"
                    self.override=None
                    self.last_target=0
                    self.stop_sent=None
                else:
                    self.override=target
                    self.last_target=stamp
                    self.sent_goal=target

    async def drive(self,row,rows,cut,stamp,shared):
        if row["revision"]!=self.revision:
            return "Nuova richiesta in coda"
        eid=row["split"]
        s=row["state"]
        mode=row["current"]
        if mode=="off" or not row.get("auto") or self.mode in ("Manuale","Spento"):
            self.options_cycle=None
            self.options_note=""
        season=row["season"]
        peers=[r for r in rows if row["group"] and r["group"]==row["group"] and r!=row]
        blocked=any(r["current"] not in ("off",season) or
                    (r["owner"]=="VMC Smart" and r["season"]!=season) for r in peers)
        incomplete=any(e.state.value!="loaded" and (e.options or e.data).get("group")==row["group"]
                       for e in self.hass.config_entries.async_entries(DOMAIN) if row["group"])
        blocked=blocked or incomplete or any(r["owner"]=="Attesa VMC" for r in peers)
        if row.get("virtual") and row["group"] and not peers:
            blocked=True
        if row["owner"]=="VMC Smart" and mode=="off":
            blocked=blocked or any(r.get("end_cycle") and r["end_cycle"][0]!=season
                                  and stamp-r["end_cycle"][1]<600 for r in peers)
        power=row["power"]
        limits=[r["limit"] for r in rows if r.get("meter")==row.get("meter") and r["limit"]]
        reduce=eid in cut or bool(row["limit"] and mode in ("off","auto") and power is not None
                                  and power+row["watts"]>min(limits))
        if row.get("manager"):
            self.info["manager"]=row["manager"]
            if mode=="off" and row["owner"]=="VMC Smart":
                # Wait for the VMC to expose a valid goal before granting a start.
                reduce=reduce or row["manager"]["queue"]!=1
        self.info.update(blocked=blocked,reduce=reduce)
        advice=self.hass.data.setdefault("clima_smart_advice",{})
        if row["enabled"] and row["owner"]=="VMC Smart":
            advice[eid]=dict(expires=stamp+45,manage_auto=row["manage_auto"],blocked=blocked,reduce=reduce,power=power,season=season,
                             fault=mode in (None,"unavailable","unknown"))
        else:
            advice.pop(eid,None)
        if row["owner"]!="Clima Smart":
            if row["owner"]=="VMC Smart":
                return self.info["vmc"]["ac_status"] or row["owner"]
            return "Attesa VMC"
        if self.mode!="Spento" and incomplete:
            return "Gruppo incompleto"
        if not row["auto"]:
            return "Monitor" if not row["enabled"] else "Manuale"
        if not s or mode in ("unknown","unavailable"):
            return "Split non disponibile"
        if mode=="auto" and not row["manage_auto"] and self.mode!="Spento":
            return "Auto protetta"
        virtual=row.get("virtual",False)
        if virtual and mode=="off" and "off" not in s.attributes.get("hvac_modes",[]):
            return "Termostato • arresto non supportato"
        action,reason=plan(self.mode,mode,row["temperature"],row["goal"],season,row["window_state"],
                           row["occupied"],row["period"],blocked,None if row["limit"] and power is None else reduce,
                           row["comfort"]["band"] if virtual else 0.5,virtual)
        if mode=="off" and row.get("defer") and action in ("heat","cool","off"):
            return "Energy Manager · "+row["defer"]
        if action=="off" and reason=="Cambio stagione" and season not in s.attributes.get("hvac_modes",[]):
            return "Modalità richiesta non supportata"
        if not action or action==mode=="off":
            return reason
        attrs=s.attributes
        if action not in attrs.get("hvac_modes",[]):
            return "Modalità non supportata"
        if action==mode and numeric(attrs.get("temperature"))==row["goal"]:
            config=self.model.data.get("split_options")
            if config:
                from .split_options import apply
                hub=self.hub()
                async with (hub.lock if hub else asyncio.Lock()):
                    await apply(self,eid,mode,self.mode,config,lambda: (
                        self.authority()=="Clima Smart" and self.hub() is hub and self in shared["zones"]
                        and self.d["enabled"] and self.revision==row["revision"]
                        and self.hass.states.get(eid) is s))
            return "In regolazione"
        explicit_stop=action=="off" and self.mode=="Spento"
        change_stop=action=="off" and reason=="Cambio stagione" and self.mode in ("Caldo","Freddo")
        def waiting(seconds,why):
            seconds=max(1,ceil(seconds))
            self.info.update(wait_seconds=seconds,requested_action=action)
            return f"{why} · {seconds//60}:{seconds%60:02d}"
        if virtual and action in ("heat","cool") and mode=="off":
            for other in [row,*peers]:
                last=other.get("end_cycle")
                if last and last[0]!=action and stamp-last[1]<600:
                    return waiting(last[1]+600-stamp,"Attesa inversione")
        if action=="off" and self.stop_sent is not None:
            elapsed=stamp-self.stop_sent
            if elapsed<30:
                return waiting(30-elapsed,"Attesa conferma spegnimento")
            if elapsed<60*row["delay"]:
                return "Spegnimento non confermato · riprova"
        if not (explicit_stop or change_stop):
            delay=max(self.last+60*row["delay"]-stamp if action!=mode else 0,
                      shared["last"]+30-stamp)
            if delay>0:
                return waiting(delay,"Attesa "+{"heat":"caldo","cool":"freddo","off":"arresto"}.get(action,action))
        if action!="off":
            if attrs.get("temperature_unit","°C")!="°C":
                return "Richiesti gradi Celsius"
            if "supported_features" in attrs and not int(attrs["supported_features"]) & 1:
                return "Setpoint singolo non supportato"
            step=numeric(attrs.get("target_temp_step")) or 1
            base=numeric(attrs.get("min_temp")) or 16
            steps=(row["goal"]-base)/step
            if abs(steps-round(steps))>1e-5:
                return "Passo temperatura non supportato"
        if action!="off" and not attrs.get("min_temp",16)<=row["goal"]<=attrs.get("max_temp",30):
            return "Obiettivo fuori intervallo"
        h=self.hub()
        async with (h.lock if h else asyncio.Lock()):
            if (row["revision"]!=self.revision or self.authority()!="Clima Smart" or self.hub() is not h or
                self.hass.states.get(eid) is not s or self not in shared["zones"]):
                return "Ricalcolo"
            if h and not explicit_stop and stamp-h.p.get("ac_last",0)<300:
                return waiting(300-stamp+h.p.get("ac_last",0),"Attesa ultimo comando VMC")
            if action!="off" and any(self.hass.states.get(r["split"]) is not r["state"] for r in peers):
                return "Ricalcolo gruppo"
            args={"entity_id":eid}
            if action!=mode:
                service="set_hvac_mode"
                args["hvac_mode"]=action
            else:
                service="set_temperature"
                args["temperature"]=row["goal"]
            if action==mode and getattr(self,"sent_goal",None)==row["goal"] and stamp-getattr(self,"last_target",0)<300:
                return "Attesa conferma obiettivo"
            if action==mode:
                self.last_target=stamp
                self.sent_goal=row["goal"]
            else:
                self.last_target=0
            if action=="off":
                self.stop_sent=stamp
            else:
                self.stop_sent=None
            self.last=shared["last"]=stamp
            try:
                trace(self.hass,"command",eid,"Clima Smart · automatico",service,args)
                await asyncio.wait_for(self.hass.services.async_call("climate",service,args,blocking=True),15)
            except Exception:
                self.stop_sent=None
                raise
            if row.get("manager"):
                if mode=="off" and action!="off":
                    shared["manager"].started(stamp,row)
                if action=="off" and eid in cut:
                    shared["manager"].hold[eid]=stamp+max(300,60*row["delay"])
            if action=="off":
                updated=self.hass.states.get(eid)
                if updated and updated.state=="off":
                    return "Spento" if explicit_stop else reason
                return "Attesa conferma spegnimento"
        return reason

async def refresh(hass,*args,requested=None):
    shared=hass.data[DOMAIN]
    if shared["lock"].locked():
        if requested is not None:
            shared.setdefault("pending",set()).add(requested)
        return
    async with shared["lock"]:
        now=dt.now()
        zones=sorted(shared["zones"],key=lambda z:z.d["priority"])
        rows=[]
        good=[]
        for z in zones:
            try:
                rows.append(z.read(now))
                good.append(z)
            except Exception as exc:
                z.info=dict(room=z.d["name"],split=z.d["split"],owner="Attesa dati",enabled=False)
                z.status="Errore dati "+type(exc).__name__
                for write in list(z.listeners):
                    write()
        failed_groups={z.d["group"] for z in zones if z not in good and z.d.get("group")}
        for z,r in zip(good,rows):
            if r.get("split_meter") and any(
                other.get("meter")==r["split_meter"] or
                (other is not r and other.get("split_meter")==r["split_meter"]) for other in rows):
                r["split_power"]=z.info["split_power"]=None
            try:
                z.info.update(z.activity.evaluate(now.timestamp(),r,rows,z.model))
            except Exception:
                z.info.update(activity="unknown",activity_source="unknown",activity_reason="Stima non disponibile")
            if r.get("twin_enabled",True):
                try:
                    neighbor=hass.states.get(r["neighbor"]) if r.get("neighbor") else None
                    nearby=(numeric(neighbor.state) if neighbor and
                            neighbor.attributes.get("unit_of_measurement")=="°C" else None)
                    z.info["twin"]=z.twin.update(z.model,r,now.timestamp(),nearby)
                    z.persist()
                except Exception:
                    z.info["twin"]={"note":"Modello non disponibile"}
        # Do not stop a running zone solely on an old meter reading.
        cut=shed([r for r in rows if not configured(r) or r["meter_report"] is None
                  or now.timestamp()-r["meter_report"]<=300])
        manager=shared.setdefault("manager",Manager())
        manager.allocate(rows,now.timestamp(),cut)
        ordered=sorted(zip(good,rows),key=lambda pair:pair[0] is not requested)
        for z,r in ordered:
            try:
                if r.get("group") in failed_groups and z.mode!="Spento":
                    z.status="Gruppo incompleto"
                    z.info["enabled"]=False
                    if r["owner"]=="VMC Smart":
                        hass.data.setdefault("clima_smart_advice",{})[r["split"]]=dict(
                            blocked=True,reduce=True,expires=now.timestamp()+45)
                else:
                    z.status=await z.drive(r,rows,cut,now.timestamp(),shared)
            except Exception as exc:
                z.status="Errore "+type(exc).__name__
            trace(hass,"decision",z)
            for write in list(z.listeners):
                write()

    pending=shared.pop("pending",set())
    if pending:
        hass.async_create_task(refresh(hass,requested=next(iter(pending))))

async def reload_zone(hass,entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_setup_entry(hass,entry):
    shared=hass.data.setdefault(DOMAIN,dict(lock=asyncio.Lock(),zones=[],last=0))
    from homeassistant.helpers.storage import Store
    zone=entry.runtime_data=Zone(hass,entry)
    zone.store=Store(hass,1,f"{DOMAIN}.{entry.entry_id}")
    saved=await zone.store.async_load()
    identity=[zone.d["split"],zone.d.get("temperature")]
    if saved and saved.get("source")==identity:
        zone.model.data=saved
    zone.model.data["source"]=identity
    if zone.model.data.get("weather")!=zone.d.get("weather"):
        zone.model.data.pop("drift",None)
    zone.model.data["weather"]=zone.d.get("weather")
    if not shared["zones"]:
        async def tick(now):
            await refresh(hass)
        shared["cancel"]=async_track_time_interval(hass,tick,timedelta(seconds=15))
    shared["zones"].append(zone)
    trace(hass,"bind")
    await hass.config_entries.async_forward_entry_setups(entry,["sensor","select","number"])
    entry.async_on_unload(entry.add_update_listener(reload_zone))
    await refresh(hass)
    return True

async def async_unload_entry(hass,entry):
    shared=hass.data[DOMAIN]
    if await hass.config_entries.async_unload_platforms(entry,["sensor","select","number"]):
        z=entry.runtime_data
        shared["zones"].remove(z)
        if shared["zones"]:
            trace(hass,"bind")
        else:
            trace(hass,"set_enabled",False)
        await z.store.async_save(z.model.data)
        hass.data.get("clima_smart_advice",{}).pop(z.d["split"],None)
        if not shared["zones"]:
            shared["cancel"]()
        return True
    return False

async def async_remove_entry(hass,entry):
    from homeassistant.helpers.storage import Store
    await Store(hass,1,f"{DOMAIN}.{entry.entry_id}").async_remove()
