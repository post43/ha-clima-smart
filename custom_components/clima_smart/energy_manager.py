"""One automatic start at a time. Site readings are never inferred from BTU."""
from math import ceil
from .engine import plan


def configured(row):
    return row.get("energy_manager", False) and row["enabled"]


def headroom(row, configs):
    meter = row.get("meter")
    limits = [d["limit"] for d in configs if d.get("meter")==meter and d.get("limit")]
    if not meter or not limits:
        return None, 0, None
    reserve = max((d.get("reserve",0) for d in configs
                   if d.get("meter")==meter and configured(d)),default=0)
    power = row["power"]
    return min(limits),reserve,(None if power is None else min(limits)-reserve-max(0,power))


def demand(row):
    if row["current"]!="off" or not configured(row):
        return False
    if row["owner"]=="VMC Smart":
        v=row["vmc"]
        # The VMC publishes ac_goal only when it has reached regulation.
        status=v.get("ac_status") or ""
        if status.startswith(("Auto • free cooling", "Auto • attesa inversione",
                              "Auto • conflitto", "Auto • gruppo incompleto",
                              "Pausa manuale", "Intervallo fra comandi")):
            return False
        if v.get("ac_goal") is None or v.get("t0") is None:
            return False
        if not row.get("vmc_start") or v.get("ac_period")=="Fuori fascia":
            return False
        delta=(v["ac_goal"]-v["t0"])*(1 if row["season"]=="heat" else -1)
        return round(delta,4)>=row.get("vmc_band",0.5)
    if not row["auto"]:
        return False
    action,_=plan(row["profile"],"off",row["temperature"],row["goal"],row["season"],
                  row["window_state"],row["occupied"],row["period"],False,False,
                  row["comfort"]["band"] if row["virtual"] else 0.5,row["virtual"])
    return action in ("heat","cool")


def rank(row):
    gap=abs(row["goal"]-row["temperature"]) if row["temperature"] is not None else 0
    return (row["owner"]!="VMC Smart",row["priority"],-gap,row["split"])


class Manager:
    def __init__(self):
        self.last_start=None
        self.previous={}
        self.hold={}
        self.vmc_grant=None
        self.gap=60
        self.reservations={}

    def started(self,stamp,row):
        if row.get("meter") and row.get("watts"):
            self.reservations[row["split"]]=(row["meter"],stamp,row["watts"])
        self.last_start=stamp
        self.vmc_grant=None

    def budget(self,row,configs,stamp):
        limit,reserve,free=headroom(row,configs)
        report=row.get("meter_report")
        held=sum(w for m,start,w in self.reservations.values()
                 if m==row.get("meter") and stamp-start<180 and
                 (report is None or report<start+15))
        if report is not None and stamp-report>300:
            free=None
        return limit,reserve,None if free is None else free-held,held

    def check(self,row,configs,stamp):
        limit,_,free,_=self.budget(row,configs,stamp)
        if limit:
            if row.get("meter_report") is not None and stamp-row["meter_report"]>300:
                return "Misura non aggiornata"
            if free is None:
                return "Misuratore assente"
            if not row.get("watts"):
                return "Potenza split non configurata"
            if free<row["watts"]:
                return "Margine insufficiente"
        if self.last_start is not None and stamp-self.last_start<self.gap:
            return f"Avvii distanziati · {ceil(self.gap-stamp+self.last_start)} s"
        if self.vmc_grant and self.vmc_grant[0]!=row["split"] and stamp<self.vmc_grant[1]:
            return "Precedenza VMC"
        if self.hold.get(row["split"],0)>stamp:
            return "Attesa dopo riduzione carico"
        return None

    def allocate(self,rows,stamp,cut):
        active=[r for r in rows if configured(r)]
        self.gap=max((r.get("start_gap",60) for r in active),default=60)
        ids={r["split"] for r in active}
        self.reservations={k:v for k,v in self.reservations.items() if stamp-v[1]<180}
        self.hold={k:t for k,t in self.hold.items() if k in ids and t>stamp}
        if self.vmc_grant and (self.vmc_grant[0] not in ids or self.vmc_grant[1]<=stamp):
            self.vmc_grant=None
        for r in active:
            eid=r["split"]
            if self.previous.get(eid)=="off" and r["current"] in ("heat","cool","auto","dry","fan_only"):
                self.started(stamp,r)
        self.previous={r["split"]:r["current"] for r in active}
        candidates=[]
        for r in active:
            eid=r["split"]
            limit,reserve,free,held=self.budget(r,rows,stamp)
            e=r["manager"]=dict(limit=limit,reserve=reserve,available=free,held=held,
                gap=self.gap,watts=r.get("watts",0),meter=r.get("meter"),queue=None,
                reason="Split acceso" if r["current"]!="off" else "Nessuna richiesta")
            if eid in cut and r["owner"]=="Clima Smart":
                e["reason"]="Riduzione carico"
                continue
            if r["current"] in (None,"unavailable","unknown"):
                e["reason"]="Split non disponibile"
                continue
            if not demand(r):
                continue
            peers=[p for p in rows if p is not r and r["group"] and p["group"]==r["group"]]
            why=self.check(r,rows,stamp)
            if r["group"] and (not peers or any(
                p["current"] not in ("off",r["season"]) or p["owner"]=="Attesa VMC"
                or p["owner"]=="VMC Smart" and p["season"]!=r["season"] for p in peers)):
                why="Vincolo unità esterna"
            if r["virtual"] and any(p.get("end_cycle") and p["end_cycle"][0]!=r["season"]
                                    and stamp-p["end_cycle"][1]<600 for p in [r,*peers]):
                why="Attesa inversione"
            if r["season"] not in (r["capabilities"].get("hvac_modes") or []):
                why="Modalità non supportata"
            if r["owner"]=="Clima Smart" and stamp<r.get("eligible_at",0):
                why="Protezione riavvio"
            if why:
                e["reason"]=why
                r["defer"]=why
            else:
                candidates.append(r)
        for pos,r in enumerate(sorted(candidates,key=rank),1):
            e=r["manager"]
            e["queue"]=pos
            if pos==1:
                e["reason"]="Precedenza VMC" if r["owner"]=="VMC Smart" else "Primo in coda"
                if r["owner"]=="VMC Smart":
                    self.vmc_grant=(r["split"],stamp+45)
            else:
                e["reason"]=r["defer"]=f"In coda · posizione {pos}"
