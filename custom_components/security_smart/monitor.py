"""Admin-only diagnostic sampling and explicit local association."""
from datetime import timedelta
from time import monotonic
from uuid import uuid4
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval,async_track_state_change_event
from .commands import KEY
from .dashboard import DASH
from .decoder import decode
from .discovery import zones
from .learning import KEYS,CONTACT,Observations
from .profiles import plan

MON="security_smart_observations"


def read(hass,cfg):
    from .sensor import cached
    panel=hass.states.get(cfg["panel"])
    if not panel or panel.state in ("unknown","unavailable"):
        return {}
    values={}
    for key in KEYS:
        source=cfg.get(key.split("_")[0]+"_source") if key in KEYS[-2:] else None
        try:
            if source:
                state=hass.states.get(source)
                raw=state.state if state else None
            else:
                raw=panel.attributes.get(key)
                if raw is None:
                    raw=cached(hass,cfg["panel"],key)
            if key in KEYS[-2:]:
                values[key]=decode(raw)
            elif isinstance(raw,(str,int,float)) and len(str(raw))<=64 and raw not in ("","unknown","unavailable"):
                values[key]=str(raw)
        except (AttributeError,RuntimeError,KeyError,TypeError):
            continue
    return values


def install(hass,entry,cfg):
    obs=Observations()
    hass.data[MON]=obs
    from .sensor import tuya_device
    from homeassistant.helpers.dispatcher import async_dispatcher_connect
    try:
        from homeassistant.components.tuya.const import TUYA_HA_SIGNAL_UPDATE_ENTITY as signal
    except ImportError:
        signal=None
    binding=[None,None]

    @callback
    def detach():
        if binding[1]:
            binding[1]()
        binding[:]=[None,None]
        obs.listening=False

    @callback
    def pushed(properties=None,timestamps=None,*args):
        keys=list(properties) if isinstance(properties,(list,tuple,set,dict)) else []
        if isinstance(timestamps,dict):
            keys.extend(timestamps)
        collect(keys)

    @callback
    def collect(reported=None):
        now=monotonic()
        if not obs.running(now):
            detach()
            return
        panel=hass.states.get(cfg["panel"])
        if not panel or panel.state!="disarmed":
            obs.stop(now,"interrupted")
            detach()
            return
        found=tuya_device(hass,cfg["panel"])
        if found and signal and binding[0]!=found[1]:
            detach()
            binding[:]=[found[1],async_dispatcher_connect(hass,f"{signal}_{found[1]}",pushed)]
            obs.listening=True
        obs.capture(now,dict(found[2].status) if found else None,reported)
        obs.sample(now,read(hass,cfg))

    obs.collect=collect
    obs.detach=detach
    obs.listening=False
    entry.async_on_unload(detach)

    @callback
    def tick(_):
        now=monotonic()
        if obs.running(now) or binding[1]:
            collect()

    @callback
    def changed(event):
        now=monotonic()
        eid=event.data["entity_id"]
        old,new=event.data.get("old_state"),event.data.get("new_state")
        if eid==cfg["panel"]:
            if not new or new.state!="disarmed":
                obs.stop(now,"interrupted")
                detach()
            else:
                collect()
            return
        if new and old and new.attributes.get("device_class") in CONTACT:
            obs.contact(now,eid,old.state,new.state)

    ids=[cfg["panel"]]+[d for d in cfg["devices"] if d.startswith("binary_sensor.")]
    entry.async_on_unload(async_track_state_change_event(hass,ids,changed))
    entry.async_on_unload(async_track_time_interval(hass,tick,timedelta(seconds=1)))
    entry.async_on_unload(lambda:hass.data.pop(MON,None))


@ws.websocket_command({vol.Required("type"):"security_smart/monitor",
    vol.Required("panel"):str,vol.Required("op"):vol.In(["view","start","stop","clear","associate"]),
    vol.Optional("session"):str,vol.Optional("seq"):int,vol.Optional("name"):str,
    vol.Optional("area"):str,vol.Optional("sensor"):str,vol.Optional("camera"):str})
@ws.require_admin
@ws.async_response
async def monitor(hass,connection,msg):
    def fail(code):
        connection.send_error(msg["id"],code,"Richiesta non valida")
    cfg=hass.data.get(KEY)
    obs=hass.data.get(MON)
    if not cfg or not obs or cfg["panel"]!=msg["panel"] or DASH not in hass.data:
        return fail("inactive")
    now=monotonic()
    active=obs.running(now)
    op=msg["op"]
    panel=hass.states.get(cfg["panel"])
    if op!="view" and msg.get("session")!=obs.session:
        return fail("stale")
    if op=="start":
        if active or not panel or panel.state!="disarmed":
            return fail("unsafe")
        obs.start(now,read(hass,cfg))
        obs.collect()
    elif op=="stop":
        obs.stop(now)
        obs.detach()
    elif op=="clear":
        obs.detach()
        obs.__init__()
    elif op=="associate":
        row=next((x for x in obs.events if x["seq"]==msg.get("seq")),None)
        if not row or not row["zone"]:
            return fail("stale")
        z=row["zone"]
        known=zones(cfg.get("zone_names",""))
        if z in known or any(l["zone"]==z for l in plan(cfg)["links"]):
            return fail("exists")
        name=msg.get("name","").strip()
        area=msg.get("area","").strip()
        label=f"{area} · {name}" if area else name
        if not name or not label.isprintable() or len(label)>60:
            return fail("invalid")
        sensor=msg.get("sensor","")
        camera=msg.get("camera","")
        for eid,prefix in ((sensor,"binary_sensor."),(camera,"camera.")):
            if eid and (eid not in cfg["devices"] or not eid.startswith(prefix)):
                return fail("invalid")
        known[z]=label
        text="\n".join(f"{k}={v}" for k,v in sorted(known.items()))
        updated={**cfg,"zone_names":text,"revision":uuid4().hex}
        if sensor or camera:
            links=[*plan(cfg)["links"],dict(zone=z,sensors=[sensor] if sensor else [],camera=camera)]
            if len(links)>200:
                return fail("invalid")
            updated["plan"]={**plan(cfg),"links":links}
        entry,_,_=hass.data[DASH]
        hass.config_entries.async_update_entry(entry,options=updated)
        hass.data[KEY]=entry.options
        cfg=entry.options
    payload=obs.snapshot(now)
    payload["listening"]=obs.listening
    values=obs.values if obs.until else read(hass,cfg)
    payload["values"]={key:values.get(key) for key in KEYS}
    payload["known"]=zones(cfg.get("zone_names",""))
    payload["contacts"]=[eid for eid in cfg["devices"] if eid.startswith("binary_sensor.")
        and (state:=hass.states.get(eid)) and state.attributes.get("device_class") in CONTACT]
    connection.send_result(msg["id"],payload)
