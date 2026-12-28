"""Opt-in volatile diagnostic log. No services, storage or outbound polling."""
from collections import deque
from time import time

KEY = "clima_smart_trace"
FIELDS = ("temperature", "current_temperature", "hvac_action")
AUX = {"power_switch": "Power Switch", "today_work_time": "Lavoro oggi",
       "today_energy_consumption": "Energia oggi", "is_online": "Online"}


def sample(state):
    if state is None:
        return ("assente", None, None, None)
    return (state.state, *(state.attributes.get(k) for k in FIELDS))


class History:
    def __init__(self):
        self.events = deque(maxlen=200)
        self.starts = {}
        self.status = {}
        self.names = {}
        self.aux = {}
        self.groups = {}

    def record(self, eid, source, detail, now=None):
        if eid not in self.names:
            return
        stamp = time() if now is None else now
        self.events.append([int(stamp), self.names[eid], source, str(detail)[:220]])

    def change(self, eid, old, new, now=None):
        stamp = time() if now is None else now
        a, b = sample(old), sample(new)
        if eid in self.aux:
            zone, label = self.aux[eid]
            if a[0] != b[0]:
                unit = new.attributes.get("unit_of_measurement","") if new else ""
                self.record(zone, label, f"{a[0]} → {b[0]} {unit}", stamp)
            return
        if eid not in self.names or a == b:
            return
        text = " · ".join(f"{key} {x} → {y}" for key,x,y in
                          zip(("Modo","Obiettivo","Ambiente","Attività"),a,b) if x != y)
        self.record(eid, "Stato split", text, stamp)
        if a[0] != "off" or b[0] not in ("heat","cool","auto","dry","fan_only","heat_cool"):
            return
        group = self.groups.get(eid)
        for peer, times in self.starts.items():
            if (group and peer != eid and self.groups.get(peer)==group and times
                    and 0 <= stamp-times[-1] <= 5):
                self.record(eid,"Anomalia",f"Avvio entro 5 s da {self.names[peer]} · {group}",stamp)
        times = self.starts.setdefault(eid,deque(maxlen=3))
        times.append(stamp)
        if len(times)==3:
            d1,d2 = times[1]-times[0], times[2]-times[1]
            if 300 <= d1 <= 7200 and abs(d1-d2) <= 60:
                self.record(eid,"Anomalia",f"Tre avvii a intervalli di circa {round((d1+d2)/120)} min",stamp)


class Monitor:
    def __init__(self,hass):
        self.hass = hass
        self.log = None
        self.stop = self.pending = None
        self.clients = {}

    def snapshot(self):
        return {"enabled":self.log is not None,
                "events":list(reversed(self.log.events)) if self.log else []}

    def publish(self):
        self.pending = None
        if self.clients:
            payload = self.snapshot()
            for key,send in list(self.clients.items()):
                try:
                    send(payload)
                except Exception:
                    self.clients.pop(key,None)

    def notify(self):
        if self.clients and self.pending is None:
            self.pending = self.hass.loop.call_later(1,self.publish)

    def set_enabled(self,enabled):
        if self.stop:
            self.stop()
            self.stop = None
        if self.pending:
            self.pending.cancel()
            self.pending = None
        self.hass.data.pop(KEY,None)
        self.log = None
        if enabled:
            self.log = History()
            try:
                self.bind()
            except Exception:
                self.log = None
                raise
            self.hass.data[KEY] = self
        self.publish()

    def bind(self):
        from homeassistant.core import callback
        from homeassistant.helpers import entity_registry as er
        from homeassistant.helpers.event import async_track_state_change_event
        if self.stop:
            self.stop()
            self.stop = None
        registry = er.async_get(self.hass)
        zones = self.hass.data["clima_smart"]["zones"]
        log = self.log
        log.names = {z.d["split"]:z.d["name"][:64] for z in zones}
        log.groups = {z.d["split"]:z.d.get("group") for z in zones}
        log.aux.clear()
        for z in zones:
            eid = z.d["split"]
            item = registry.async_get(eid)
            if item and item.device_id:
                for entry in er.async_entries_for_device(registry,item.device_id):
                    for suffix,label in AUX.items():
                        if entry.entity_id.endswith("_"+suffix):
                            log.aux[entry.entity_id] = (eid,label)
            for k,label in (("split_meter","Potenza"),("energy","Energia"),("compressor","Compressore")):
                if z.d.get(k):
                    log.aux[z.d[k]] = (eid,label)

        @callback
        def changed(event):
            if self.log is not log:
                return
            data = event.data
            before = log.events[-1] if log.events else None
            log.change(data["entity_id"],data.get("old_state"),data.get("new_state"))
            if log.events and before is not log.events[-1]:
                self.notify()
        self.stop = async_track_state_change_event(self.hass,list(log.names)+list(log.aux),changed)

    def command(self,eid,source,service,args):
        if self.log:
            val = args.get("hvac_mode",args.get("temperature",""))
            self.log.record(eid,source,f"{service} · {val}")
            self.notify()

    def decision(self,z):
        eid = z.d["split"]
        status = z.status.split(" · ")[0].split(" • ")[0]
        if self.log and self.log.status.get(eid)!=status:
            self.log.status[eid]=status
            reason = z.info.get("owner","")
            if status=="Pausa manuale" and z.hub():
                reason = z.hub().p.get("ac_pause_reason") or reason
            self.log.record(eid,"Regolazione",f"{reason} · {status}")
            self.notify()


def setup(hass):
    from homeassistant.components.websocket_api import decorators
    vol = getattr(decorators, "probatio", None)
    if vol is None:
        import voluptuous as vol
    from homeassistant.components import websocket_api as ws
    from homeassistant.core import callback
    monitor = Monitor(hass)

    @ws.websocket_command({vol.Required("type"):"clima_smart/trace"})
    @ws.require_admin
    @callback
    def subscribe(hass,connection,msg):
        mid = msg["id"]
        key = (id(connection),mid)
        def send(payload):
            connection.send_event(mid,payload)
        monitor.clients[key]=send
        connection.subscriptions[mid]=lambda: monitor.clients.pop(key,None)
        connection.send_result(mid)
        send(monitor.snapshot())

    @ws.websocket_command({vol.Required("type"):"clima_smart/trace_set",vol.Required("enabled"):bool})
    @ws.require_admin
    @callback
    def toggle(hass,connection,msg):
        if msg["enabled"] and not hass.data.get("clima_smart",{}).get("zones"):
            connection.send_error(msg["id"],"no_zones","Nessuna zona caricata")
            return
        if msg["enabled"] != (monitor.log is not None):
            monitor.set_enabled(msg["enabled"])
        connection.send_result(msg["id"],monitor.snapshot())
    ws.async_register_command(hass,subscribe)
    ws.async_register_command(hass,toggle)
