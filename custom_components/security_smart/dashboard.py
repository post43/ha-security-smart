"""Admin dashboard data and persistent history."""
from time import monotonic, time
from datetime import timedelta
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from .commands import KEY
from .discovery import zones
from .journal import Journal, BAD
from .fire import classify, telemetry, transition

DASH = "security_smart_dashboard"


async def start(hass, entry, cfg):
    store = Store(hass, 1, "security_smart.history."+entry.entry_id, private=True)
    data = await store.async_load() or {}
    panel = cfg["panel"]
    log = Journal(data.get("rows",[]) if data.get("panel")==panel else [])
    hass.data[DASH]=(entry, log, store)
    def save():
        store.async_delay_save(lambda: {"panel":panel,"rows":log.rows}, 1)

    from .automation import install
    notify=install(hass,entry,log,save)
    from .companion import install as setup_alerts
    emit=setup_alerts(hass,entry,log,save)
    from .hybrid import evaluate, Engine
    engine=Engine()
    hass.data[DASH+"_engine"]=engine
    entry.async_on_unload(lambda:hass.data.pop(DASH+"_engine",None))
    from .profiles import plan

    async def push(target, name):
        try:
            await hass.services.async_call("notify",target,{
                "title":"Security Smart · Allarme locale","message":name},blocking=True)
        except Exception:
            log.append("push","Notifica allarme locale non inviata")
            save()

    from .hybrid import commands
    owned={}

    def report(text):
        log.append("output",text)
        save()

    from .video import Timers, photo
    from homeassistant.const import EVENT_HOMEASSISTANT_STOP
    timers=Timers(Store(hass,1,"security_smart.timers."+entry.entry_id,private=True),
                  hass.services.async_call,report)
    await timers.restore()
    hass.data[DASH+"_timers"]=timers
    entry.async_on_unload(lambda:hass.data.pop(DASH+"_timers",None))

    async def shutdown(_):
        timers.closed=True
        await timers.stop(True)

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP,shutdown))

    async def stop_siren(eid,token):
        if owned.get(eid)!=token:
            return
        owned.pop(eid,None)
        try:
            await hass.services.async_call("siren","turn_off",{"entity_id":eid},blocking=True)
            report("Richiesta di arresto · "+eid)
        except Exception:
            report("Arresto non confermato · "+eid)

    async def run_output(current,mode,domain,service,data):
        state=hass.states.get(panel)
        eid=data.get("entity_id",service)
        if not state or state.state!=mode or hass.data.get(KEY) is not current or not hass.is_running:
            return report("Azione annullata · "+eid)
        key="timed" if domain=="siren" and "timer" in data else domain
        if eid not in output_choices(hass,current)[key]:
            return report("Destinazione non disponibile · "+eid)
        device=hass.states.get(eid) if domain!="notify" else None
        if domain!="notify" and (not device or device.state in BAD):
            return report("Entità senza dati · "+eid)
        if "timer" in data:
            def valid():
                control=hass.states.get(panel)
                device=hass.states.get(eid)
                return (hass.is_running and current is hass.data.get(KEY) and control and control.state==mode
                        and device and device.state=="off")
            await timers.start(eid,data["timer"],valid)
            return
        if domain=="siren":
            if device.state!="off" or owned.get(eid,0)>monotonic():
                return report("Sirena occupata · "+eid)
            token=monotonic()+data["duration"]
            owned[eid]=token
        try:
            await hass.services.async_call(domain,service,data,blocking=True)
            report("Richiesta eseguita · "+eid)
        except Exception:
            report("Richiesta non confermata · "+eid)

    def queue_photo(current,mode,rule,name,row,event,recipients):
        out=rule.get("outputs",{})
        camera=out.get("camera")
        if not camera or camera not in current["devices"] or rule["action"]!="alarm":
            return
        def valid():
            central=hass.states.get(panel)
            return (hass.is_running and current is hass.data.get(KEY) and central and central.state==mode)
        target=out.get("notify") or (plan(current)["target"] if rule["push"] else "")
        async def capture():
            await photo(hass,entry.entry_id,camera,target,name,valid,report,row,save)
            if valid() and row.get("snapshot"):
                emit(event,row["entity"],name+" · Foto",image=row["snapshot"],only=recipients)
        hass.async_create_task(capture())

    def process(source=None):
        current=hass.data.get(KEY)
        if not current or not hass.is_running:
            return
        central=hass.states.get(panel)
        mode=central.state if central else None
        now=monotonic()
        engine.transition(mode,now,False)
        rules=current.get("hybrid",{})
        for action,ids in engine.advance(rules,now,time(),source):
            names=[]
            for eid in ids:
                state=hass.states.get(eid)
                names.append(current.get("catalog",{}).get(eid,{}).get("name") or (state.name if state else eid))
            name=" + ".join(names)
            row=log.append("hybrid",action,entity=ids[0],sources=ids,name=name,mode=mode,
                           simulation=rules[ids[0]]["action"]=="test")
            save()
            for domain,service,data in commands(rules[ids[0]],action,name):
                hass.async_create_task(run_output(current,mode,domain,service,data))
            if action=="alarm":
                hass.bus.async_fire("security_smart_intrusion",dict(row))
                rule=rules[ids[0]]
                source_state=hass.states.get(ids[0])
                kind="motion" if source_state and source_state.attributes.get("device_class") in ("motion","occupancy","presence") else "intrusion"
                skip={rule.get("outputs",{}).get("notify"),plan(current)["target"] if rule["push"] else None}
                recipients=emit(kind,ids[0],"Allarme locale · "+name,skip)
                queue_photo(current,mode,rule,name,row,kind,recipients)
                target=plan(current)["target"]
                if rules[ids[0]]["push"] and target.startswith("mobile_app_"):
                    hass.async_create_task(push(target,name))

    @callback
    def tick(_):
        if timers.due() and not timers.lock.locked():
            hass.async_create_task(timers.stop())
        for eid,deadline in list(owned.items()):
            if monotonic()>=deadline:
                owned.pop(eid,None)
        if engine.pending:
            process()

    entry.async_on_unload(async_track_time_interval(hass,tick,timedelta(seconds=1)))

    @callback
    def changed(event):
        old, new = event.data.get("old_state"), event.data.get("new_state")
        before, after = old.state if old else None, new.state if new else None
        if event.data["entity_id"] == panel:
            if after=="disarmed":
                hass.async_create_task(timers.stop(True))
                for eid,deadline in list(owned.items()):
                    if deadline>monotonic():
                        hass.async_create_task(stop_siren(eid,deadline))
            engine.transition(after,monotonic(),before not in BAD)
            if log.transition(before,after,monotonic()):
                save()
                if after=="triggered" and KEY in hass.data:
                    hass.async_create_task(notify(hass.data[KEY],log.rows[0]))
                elif after=="disarmed" or after.startswith("armed_"):
                    labels={"disarmed":"Disinserito","armed_away":"Totale","armed_home":"Parziale","armed_night":"Notte"}
                    emit("mode",panel,"G30 · "+labels.get(after,after))
        elif classify(event.data["entity_id"], new, None) or classify(event.data["entity_id"], old, None):
            change = transition(before, after)
            if change:
                log.append("fire", change, entity=event.data["entity_id"])
                if change == "on" and KEY in hass.data:
                    hass.async_create_task(notify(hass.data[KEY], None, new))
                save()

        elif new and hass.is_running and KEY in hass.data:
            current=hass.data[KEY]
            central=hass.states.get(panel)
            mode=central.state if central else None
            eid=new.entity_id
            action=evaluate(current,eid,new.attributes.get("device_class"),before,after,mode)
            if not action:
                return
            process(eid)

    from .sensor import tuya_device

    @callback
    def passive(_):
        state = hass.states.get(panel)
        found = tuya_device(hass, panel)
        if log.passive(state.state if state else None,
                       dict(found[2].status) if found else {}, monotonic()):
            save()

    entry.async_on_unload(async_track_time_interval(hass, passive, timedelta(seconds=2)))

    @callback
    def message(event):
        d = event.data
        if d.get("centrale")!=panel or d.get("dp") not in (26,101):
            return
        state=hass.states.get(panel)
        code=d.get("zona")
        mapped=zones(hass.data.get(KEY,{}).get("zone_names",""))
        mode = state.state if state else None
        if d["dp"] == 101:
            log.append("notice", "DP 101", **log.context(mode, monotonic()))
            save()
        elif log.message(code,mapped.get(code),monotonic(),mode=="triggered",mode):
            save()

    track_selection(hass,entry,cfg,changed)
    entry.async_on_unload(hass.bus.async_listen("security_smart_message_changed",message))


def groups(hass, devices):
    reg=er.async_get(hass)
    result={}
    for eid in devices:
        e=reg.async_get(eid)
        state=hass.states.get(eid)
        dc=state.attributes.get("device_class") if state else None
        if not e or not e.device_id or e.device_id in result:
            continue
        if eid.startswith("camera.") or dc in ("smoke","carbon_monoxide","gas","heat") or e.platform in ("xsense","x_sense","imou_life","imou_life_official"):
            ids=[]
            for item in er.async_entries_for_device(reg,e.device_id):
                key=item.entity_id
                if key not in devices or item.disabled_by or item.hidden_by:
                    continue
                if key.startswith(("binary_sensor.","camera.","siren.","image.")) or (key.startswith("sensor.") and any(k in key for k in ("batter","signal","segnale","stato_del_dispositivo","test_del_dispositivo"))):
                    ids.append(key)
            if not ids:
                continue
            result[e.device_id]={"kind":"video" if any(k.startswith("camera.") for k in ids) or "imou" in e.platform else "fire","ids":sorted(ids)}
    return list(result.values())


def detector_data(hass, devices):
    reg = er.async_get(hass)
    result = {}
    for eid in devices:
        entry = reg.async_get(eid)
        kind = classify(eid, hass.states.get(eid), entry)
        if kind:
            items = er.async_entries_for_device(reg, entry.device_id) if entry and entry.device_id else []
            result[eid] = {"kind": kind, "health": telemetry(items, hass.states.get)}
    return result


@ws.websocket_command({vol.Required("type"):"security_smart/dashboard"})
@ws.require_admin
@ws.async_response
async def dashboard(hass,connection,msg):
    cfg=hass.data.get(KEY)
    if not cfg or DASH not in hass.data:
        return connection.send_error(msg["id"],"inactive","Integrazione non disponibile")
    from .profiles import plan
    from .automation import targets
    from .discovery import references
    from .radio import inventory
    _, log,_=hass.data[DASH]
    connection.send_result(msg["id"],dict(rows=log.rows,routes=cfg.get("routes",[]),issues=hass.data.get(DASH+"_issues"),detectors=detector_data(hass,cfg["devices"]),sectors=cfg.get("sectors",[]),outputs=output_choices(hass,cfg),hybrid=cfg.get("hybrid",{}),devices=cfg["devices"],catalog=cfg.get("catalog",{}),dependencies=references(cfg,inventory(hass)),plan=plan(cfg),revision=cfg.get("revision",""),targets=targets(hass),groups=groups(hass,cfg["devices"]),
        zone_names=cfg.get("zone_names",""),panel=cfg["panel"]))


@ws.websocket_command({vol.Required("type"):"security_smart/zones",
    vol.Required("panel"):str,vol.Required("previous"):str,
    vol.Required("text"):vol.All(str,vol.Length(max=8192))})
@ws.require_admin
@ws.async_response
async def save_zones(hass,connection,msg):
    cfg=hass.data.get(KEY)
    if not cfg or DASH not in hass.data or cfg["panel"]!=msg["panel"] or cfg.get("zone_names","")!=msg["previous"]:
        return connection.send_error(msg["id"],"conflict","Ricarica prima di modificare")
    try:
        values=zones(msg["text"])
        if any(len(v)>60 for v in values.values()):
            raise ValueError
    except ValueError:
        return connection.send_error(msg["id"],"invalid","Controlla numeri e nomi")
    entry,_,_=hass.data[DASH]
    text="\n".join(f"{k}={v}" for k,v in sorted(values.items()))
    from .profiles import plan
    if any(link["zone"] not in values for link in plan(cfg)["links"]):
        return connection.send_error(msg["id"],"linked","Rimuovi prima le associazioni")
    if text!=cfg.get("zone_names",""):
        hass.config_entries.async_update_entry(entry,options={**cfg,"zone_names":text})
        hass.data[KEY]=entry.options
    connection.send_result(msg["id"],{"zone_names":text})


def track_selection(hass, entry, cfg, handler, binary_only=False):
    """Rebind listeners in the same event-loop turn as a selection change."""
    from homeassistant.helpers.dispatcher import async_dispatcher_connect
    unsubscribe = None

    @callback
    def bind(devices):
        nonlocal unsubscribe
        ids = [cfg["panel"], *(d for d in devices if not binary_only or d.startswith("binary_sensor."))]
        previous = unsubscribe
        unsubscribe = async_track_state_change_event(hass, ids, handler)
        if previous:
            previous()

    bind(cfg["devices"])
    entry.async_on_unload(async_dispatcher_connect(hass, "security_smart_selection", bind))
    entry.async_on_unload(lambda: unsubscribe())


@ws.websocket_command({vol.Required("type"):"security_smart/catalog",
    vol.Required("panel"):str, vol.Required("revision"):str,
    vol.Required("entity"):str, vol.Required("values"):vol.Any(None,dict)})
@ws.require_admin
@ws.async_response
async def catalog(hass,connection,msg):
    from uuid import uuid4
    from homeassistant.helpers.dispatcher import async_dispatcher_send
    from .discovery import revise
    from .radio import inventory
    cfg=hass.data.get(KEY)
    if not cfg or DASH not in hass.data or cfg["panel"]!=msg["panel"] or cfg.get("revision","")!=msg["revision"]:
        return connection.send_error(msg["id"],"conflict","Ricarica la selezione")
    entry,_,_=hass.data[DASH]
    if (entry.options or entry.data) != cfg:
        return connection.send_error(msg["id"],"conflict","Configurazione cambiata")
    eid=msg["entity"]
    try:
        updated=revise(cfg,inventory(hass),eid,msg["values"],hass.states.get(eid) is not None)
    except ValueError as exc:
        return connection.send_error(msg["id"],str(exc),"Verifica la selezione")
    updated["revision"]=uuid4().hex
    hass.config_entries.async_update_entry(entry,options=updated)
    hass.data[KEY]=entry.options
    if updated["devices"]!=cfg["devices"]:
        async_dispatcher_send(hass,"security_smart_selection",updated["devices"])
    connection.send_result(msg["id"],{"revision":updated["revision"]})


@ws.websocket_command({vol.Required("type"):"security_smart/hybrid",
    vol.Required("panel"):str,vol.Required("revision"):str,vol.Required("rules"):dict,vol.Optional("format"):int})
@ws.require_admin
@ws.async_response
async def save_hybrid(hass,connection,msg):
    from uuid import uuid4
    from .hybrid import validate
    from .profiles import plan
    cfg=hass.data.get(KEY)
    if not cfg or DASH not in hass.data or cfg["panel"]!=msg["panel"] or cfg.get("revision","")!=msg["revision"]:
        return connection.send_error(msg["id"],"conflict","Ricarica le regole")
    entry,_,_=hass.data[DASH]
    if (entry.options or entry.data)!=cfg:
        return connection.send_error(msg["id"],"conflict","Configurazione cambiata")
    classes={eid:s.attributes.get("device_class") for eid in cfg["devices"] if (s:=hass.states.get(eid))}
    try:
        validate(msg["rules"],cfg["devices"],classes,plan(cfg)["target"],cfg.get("hybrid",{}),output_choices(hass,cfg))
    except ValueError:
        return connection.send_error(msg["id"],"invalid","Verifica sensori e destinatario")
    previous=cfg.get("hybrid",{})
    if msg.get("format")!=23 and any(set(r)-{"modes","action","push"} for r in previous.values()):
        return connection.send_error(msg["id"],"conflict","Aggiorna la plancia")
    engine=hass.data[DASH+"_engine"]
    for eid in set(previous)|set(msg["rules"]):
        if previous.get(eid)!=msg["rules"].get(eid):
            for rule in (previous.get(eid,{}),msg["rules"].get(eid,{})):
                key=("group",rule["group"]) if rule.get("group") else ("entity",eid)
                engine.pending.pop(key,None)
                engine.blocked.pop(key,None)
    updated={**cfg,"hybrid":msg["rules"],"revision":uuid4().hex}
    hass.config_entries.async_update_entry(entry,options=updated)
    hass.data[KEY]=entry.options
    connection.send_result(msg["id"],{"revision":updated["revision"]})


def output_choices(hass,cfg):
    from homeassistant.components.siren import SirenEntityFeature
    from .automation import targets
    required=int(SirenEntityFeature.TURN_ON | SirenEntityFeature.TURN_OFF | SirenEntityFeature.DURATION)
    sirens=[]
    timed=[]
    registry=er.async_get(hass)
    basic=int(SirenEntityFeature.TURN_ON | SirenEntityFeature.TURN_OFF)
    for eid in cfg["devices"]:
        if not eid.startswith("siren."):
            continue
        state=hass.states.get(eid)
        if state and (state.attributes.get("supported_features",0) or 0)&required==required:
            sirens.append(eid)
        elif state and (state.attributes.get("supported_features",0) or 0)&basic==basic:
            record=registry.async_get(eid)
            if record and record.platform in ("imou_life","imou_life_official","imou"):
                timed.append(eid)
    return {"siren":sirens,"timed":timed,"camera":[d for d in cfg["devices"] if d.startswith("camera.")],"light":sorted(hass.states.async_entity_ids("light")),
            "script":sorted(hass.states.async_entity_ids("script")),"notify":targets(hass)}


@ws.websocket_command({vol.Required("type"): "security_smart/sectors",
                       vol.Required("panel"): str, vol.Required("revision"): str,
                       vol.Required("sectors"): list})
@ws.require_admin
@ws.async_response
async def save_sectors(hass, connection, msg):
    from uuid import uuid4
    from .discovery import validate_sectors
    cfg = hass.data.get(KEY)
    if (not cfg or DASH not in hass.data or cfg["panel"] != msg["panel"]
            or cfg.get("revision", "") != msg["revision"]):
        return connection.send_error(msg["id"], "conflict", "Ricarica la plancia")
    entry, _, _ = hass.data[DASH]
    if (entry.options or entry.data) != cfg:
        return connection.send_error(msg["id"], "conflict", "Configurazione cambiata")
    try:
        validate_sectors(msg["sectors"], cfg["devices"])
    except ValueError:
        return connection.send_error(msg["id"], "invalid", "Verifica le zone")
    updated = {**cfg, "sectors": msg["sectors"], "revision": uuid4().hex}
    hass.config_entries.async_update_entry(entry, options=updated)
    hass.data[KEY] = entry.options
    connection.send_result(msg["id"], {"revision": updated["revision"]})
