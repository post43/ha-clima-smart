"""Local, advisory-only heat and occupancy indicators."""
from datetime import timedelta
from math import exp


def perceived(t, rh):
    if t is None or not -50 <= t <= 60:
        return "Temperatura non disponibile"
    if rh is None or not 0 < rh <= 100:
        return "Umidità non disponibile"
    if t < 20:
        return "Humidex non calcolato sotto 20 °C"
    vapor = rh / 100 * 6.112 * exp(17.67 * t / (243.5 + t))
    hx = t + (vapor - 10) * 5 / 9
    if hx <= t:
        return "Nessun aumento stimato per umidità"
    hint = " · Valuta la deumidificazione" if rh >= 65 and hx >= 30 else ""
    return f"Humidex {hx:.1f} · effetto umidità +{hx-t:.1f} °C".replace(".", ",") + hint


def routine(model, now, source, reading):
    """Count half-hours with >= 15 min covered and >= 5 min presence."""
    data = model.data
    if not source or source != data.get("presence_source"):
        model.interval = None
        if data.pop("presence_days", None) is not None:
            model.dirty = True
        if not source:
            data.pop("presence_source", None)
            return "Apprendimento presenze disattivato"
        data["presence_source"] = source
        model.dirty = True
    if reading not in ("on", "off"):
        model.interval = None
        return "Sensore presenza non disponibile"
    day = now.date()
    key = day.isoformat()
    days = data.setdefault("presence_days", {})
    slot = now.hour * 2 + now.minute // 30
    stamp = now.timestamp()
    prev = getattr(model, "interval", None)
    if not prev or prev[:2] != (key, slot) or not 0 <= stamp-prev[2] <= 90:
        prev = (key, slot, stamp, reading, 0, 0)
    seconds = prev[4] + (stamp-prev[2] if prev[3]=="on" else 0)
    elapsed = prev[5] + (stamp-prev[2])
    model.interval = (key, slot, stamp, reading, seconds, elapsed)
    if elapsed >= 900:
        row = days.get(key, "-" * 48)
        mark = "1" if seconds >= 300 else "0"
        if row[slot] < mark:
            days[key] = row[:slot] + mark + row[slot+1:]
            model.dirty = True
    cutoff = (day-timedelta(days=56)).isoformat()
    for date in list(days):
        if date < cutoff or date > key:
            del days[date]
            model.dirty = True
    summary = "Presenze in apprendimento · servono 3 settimane osservate"
    for offset in range(5):
        start = now.replace(minute=30*(now.minute//30), second=0, microsecond=0) + timedelta(minutes=30*offset)
        idx = (slot+offset)%48
        marks = [days.get((start.date()-timedelta(weeks=w)).isoformat(), "-"*48)[idx] for w in range(1,9)]
        count = 8-marks.count("-")
        hits = marks.count("1")
        if offset == 0 and count:
            summary = f"Fascia attuale · presenza {hits}/{count} settimane" + (" · in apprendimento" if count<3 else "")
        if count >= 3 and hits*4 >= count*3:
            return f"Presenza abituale dalle {start:%H:%M} · {hits}/{count} settimane"
    return summary
