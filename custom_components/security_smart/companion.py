"""Opt-in Companion routing for the admin dashboard."""
import asyncio
from time import monotonic
from datetime import timedelta
from uuid import uuid4
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt
from .alerts import Monitor, eligible, payload, validate
from .commands import KEY
from .dashboard import DASH, detector_data
from .automation import targets
from .journal import BAD


@ws.websocket_command({vol.Required("type"):"security_smart/alerts",vol.Required("panel"):str,
                       vol.Required("revision"):str,vol.Required("routes"):list})
@ws.require_admin
@ws.async_response
async def configure(hass,connection,msg):
    cfg=hass.data.get(KEY)
    if not cfg or DASH not in hass.data or cfg["panel"]!=msg["panel"] or cfg.get("revision","")!=msg["revision"]:
        return connection.send_error(msg["id"],"conflict","Ricarica la plancia")
    entry,_,_=hass.data[DASH]
    if (entry.options or entry.data)!=cfg:
        return connection.send_error(msg["id"],"conflict","Configurazione cambiata")
    try:
        validate(msg["routes"],targets(hass))
    except ValueError:
        return connection.send_error(msg["id"],"invalid","Controlla destinatari, duplicati e orari")
    updated={**cfg,"routes":msg["routes"],"revision":uuid4().hex}
    hass.config_entries.async_update_entry(entry,options=updated)
    hass.data[KEY]=entry.options
    connection.send_result(msg["id"],{"revision":updated["revision"]})


@ws.websocket_command({vol.Required("type"):"security_smart/test_notification",
                       vol.Required("panel"):str,vol.Required("target"):str})
@ws.require_admin
@ws.async_response
async def test_notification(hass,connection,msg):
    cfg=hass.data.get(KEY)
    if not cfg or cfg["panel"]!=msg["panel"] or msg["target"] not in targets(hass) or DASH+"_send" not in hass.data:
        return connection.send_error(msg["id"],"invalid","Destinatario non disponibile")
    ok=await hass.data[DASH+"_send"](cfg,{"target":msg["target"],"sound":"default","image":False},
                                     "test","Prova di notifica · nessun allarme")
    connection.send_result(msg["id"],{"ok":ok})


def install(hass,entry,log,save):
    monitor=Monitor()
    last={}
    def current():
        return DASH in hass.data and hass.data[DASH][1] is log

    async def send(cfg,rule,event,message,image=None):
        target=rule["target"]
        if not current() or cfg is not hass.data.get(KEY) or not hass.is_running:
            return False
        try:
            async with asyncio.timeout(15):
                await hass.services.async_call("notify",target,payload(rule,message,image),blocking=True)
            result="Richiesta accettata"
        except Exception:
            result="Invio fallito"
        if current():
            log.append("push",result+" · "+target+" · "+message,event=event)
            save()
        return result=="Richiesta accettata"

    def emit(event,source,message,skip=(),image=None,only=None):
        cfg=hass.data.get(KEY)
        accepted=set()
        if not cfg or not current() or not hass.is_running:
            return accepted
        for rule in cfg.get("routes",[]):
            target=rule["target"]
            if rule["event"]!=event or target in skip:
                continue
            key=(target,event,source)
            if image:
                if not rule["image"] or target not in (only or ()):
                    continue
            else:
                now=monotonic()
                if not eligible(rule,dt.now().strftime("%H:%M"),now-last.get(key,float("-inf"))):
                    continue
                last[key]=now
            accepted.add(target)
            hass.async_create_task(send(cfg,rule,event,message,image))
        return accepted

    def scan(_):
        cfg=hass.data.get(KEY)
        if not current() or not cfg or not hass.is_running:
            return
        problems={}
        for eid in [cfg["panel"],*cfg["devices"]]:
            state=hass.states.get(eid)
            if not state or state.state in BAD:
                problems["offline",eid]="Senza dati · "+(state.name if state else eid)
        for info in detector_data(hass,cfg["devices"]).values():
            for diagnostic in info["health"]:
                sensor=hass.states.get(diagnostic["id"])
                if not sensor or sensor.state in BAD:
                    continue
                kind=diagnostic["kind"]
                if kind=="battery" and (sensor.state=="on" or
                    (sensor.attributes.get("unit_of_measurement")=="%" and low(sensor.state))):
                    problems["battery",sensor.entity_id]="Batteria bassa · "+sensor.name
                if (kind in ("problem","tamper") and sensor.state=="on") or (kind=="connectivity" and sensor.state=="off"):
                    problems["fault",sensor.entity_id]="Anomalia · "+sensor.name
        hass.data[DASH+"_issues"]=list(problems.values())
        for key in monitor.update(problems,monotonic()):
            log.append("supervision",problems[key])
            save()
            emit(*key,problems[key])

    hass.data[DASH+"_send"]=send
    hass.data[DASH+"_emit"]=emit
    for suffix in ("_send","_emit","_issues"):
        entry.async_on_unload(lambda key=DASH+suffix:hass.data.pop(key,None))
    entry.async_on_unload(async_track_time_interval(hass,scan,timedelta(seconds=30)))
    return emit


def low(value):
    try:
        return 0<=float(value)<=20
    except (TypeError,ValueError):
        return False
