from math import isfinite

def numeric(value):
    try:
        n=float(value)
        return n if isfinite(n) else None
    except (ValueError,TypeError):
        return None

def owner(required, count, p, eid):
    if not count and not required:
        return "Clima Smart"
    if count!=1 or not p or p.get("ac_error"):
        return "Attesa VMC"
    if p.get("ac_enabled"):
        return "VMC Smart"
    if p.get("clima_release")==eid and p.get("ac_enabled") is False:
        return "Clima Smart"
    return "Attesa VMC"

def plan(mode, current, temp, goal, season, window, present, scheduled, blocked, power):
    if mode=="Spento":
        return "off","Spegnimento richiesto" if current!="off" else "Spento"
    if mode in ("Caldo","Freddo") and current in ("dry","fan_only"):
        return "off","Cambio stagione"
    if mode=="Manuale" or current not in ("heat","cool","off","auto"):
        return None,"Manuale o modalità protetta"
    if window=="on" or scheduled=="off" or present=="off":
        return "off","Finestra aperta o zona inattiva"
    if (window,scheduled,present)!=("off","on","on") or temp is None:
        return None,"Dati incompleti"
    if power is None:
        return None,"Misuratore assente"
    if power:
        return "off","Limite potenza"
    if blocked:
        return None,"Vincolo unità esterna"
    if current not in ("off","auto",season):
        return "off","Cambio stagione"
    delta=(goal-temp)*(1 if season=="heat" else -1)
    if current=="auto" and delta<0.5:
        return "off","Auto • richiesta soddisfatta"
    if current=="off" and delta<0.5:
        return None,"In fascia"
    if delta<=-0.5:
        return "off","Obiettivo raggiunto"
    return season,"Regolazione"

def shed(zones):
    cut=set()
    for meter in {z["meter"] for z in zones if z.get("limit")}:
        rows=[z for z in zones if z.get("meter")==meter and z["limit"]]
        excess=rows[0]["power"]
        if excess is None:
            continue
        excess-=min(z["limit"] for z in rows)
        for z in sorted(rows,key=lambda x:(x["owner"]!="Clima Smart", -x["priority"])):
            if excess<=0:
                break
            if z["current"] in ("heat","cool","auto") and (z["auto"] or z["owner"]=="VMC Smart"):
                cut.add(z["split"])
                excess-=z["watts"]
    return cut
