"""Opt-in arm schedules and Companion notifications."""
import asyncio
from datetime import timedelta
from pathlib import Path
from time import monotonic,time
from uuid import uuid4
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.helpers.event import async_track_time_change,async_track_time_interval
from homeassistant.util import dt
from .guard import MODES,check
from .profiles import plan,validate,checks,due
from .commands import KEY
from .dashboard import DASH

def targets(hass):
    return sorted(n for n in hass.services.async_services().get("notify",{}) if n.startswith("mobile_app_"))


@ws.websocket_command({vol.Required("type"):"security_smart/plan",
    vol.Required("panel"):str,vol.Required("revision"):str,vol.Required("plan"):dict})
@ws.require_admin
@ws.async_response
async def save_plan(hass,connection,msg):
    cfg=hass.data.get(KEY)
    if not cfg or cfg["panel"]!=msg["panel"] or cfg.get("revision","")!=msg["revision"]:
        return connection.send_error(msg["id"],"conflict","Ricarica la configurazione")
    panel=hass.states.get(cfg["panel"])
    try:
        validate(cfg,msg["plan"],targets(hass),panel.attributes.get("supported_features",0) if panel else 0)
    except (ValueError,TypeError,KeyError,AttributeError):
        return connection.send_error(msg["id"],"invalid","Controlla profili, orari e dispositivi")
    entry,_,_=hass.data[DASH]
    rev=uuid4().hex
    hass.config_entries.async_update_entry(entry,options={**cfg,"plan":msg["plan"],"revision":rev})
    hass.data[KEY]=entry.options
    connection.send_result(msg["id"],{"revision":rev})


def purge(root, prefix):
    for path in root.glob(prefix+"*.jpg"):
        try:
            if len(path.stem)==len(prefix)+32 and all(c in "0123456789abcdef" for c in path.stem[len(prefix):]) and not path.is_symlink() and path.stat().st_mtime < time()-86400:
                path.unlink()
        except OSError:
            continue


def install(hass,entry,log,save):
    def record(kind,value):
        if DASH in hass.data and hass.data[DASH][1] is log:
            log.append(kind,value)
            save()

    async def tick(now):
        local=dt.as_local(now)
        cfg=hass.data.get(KEY)
        if not cfg or not cfg.get("commands") or not cfg.get("pin_hash") or not hass.is_running:
            return
        for p in plan(cfg)["profiles"]:
            if not due(p,local):
                continue
            lock=hass.data.setdefault(KEY+"_lock",asyncio.Lock())
            if lock.locked() or monotonic()<hass.data.get(KEY+"_next",0):
                return record("schedule",p["name"]+" · centrale occupata")
            async with lock:
                panel=hass.states.get(cfg["panel"])
                mode=p["mode"]
                if not panel or mode not in ("home","away","night") or panel.attributes.get("code_format") or panel.attributes.get("code_arm_required"):
                    return record("schedule",p["name"]+" · modalità indisponibile")
                readings=[hass.states.get(k) for k in checks(cfg,mode,p)]
                reason=check(mode,panel.state,panel.attributes.get("supported_features",0),
                             [s.state if s else None for s in readings])
                if reason:
                    if reason=="blocked" and DASH+"_emit" in hass.data:
                        hass.data[DASH+"_emit"]("blocked",p["name"],"Inserimento bloccato · "+p["name"]+" · sensori non pronti")
                    return record("schedule",p["name"]+" · "+("sensori non pronti" if reason=="blocked" else "stato incompatibile"))
                try:
                    await hass.services.async_call("alarm_control_panel",MODES[mode][1],
                        {"entity_id":cfg["panel"]},blocking=True)
                    hass.data[KEY+"_next"]=monotonic()+10
                    record("schedule",p["name"]+" · richiesta inviata")
                except Exception:
                    record("schedule",p["name"]+" · invio fallito")
            return

    root=hass.config.media_dirs.get("local")
    prefix="security_smart_"+entry.entry_id+"_"
    async def cleanup(_=None):
        if root:
            await hass.async_add_executor_job(purge,Path(root),prefix)

    async def notify(cfg,alarm,entity=None):
        target=plan(cfg)["target"]
        if cfg is not hass.data.get(KEY):
            return
        emit=hass.data.get(DASH+"_emit")
        recipients=set()
        if emit:
            if entity:
                recipients=emit("fire",entity.entity_id,"Rilevazione di sicurezza · "+entity.name)
            else:
                recipients=emit("panel",cfg["panel"],"Centrale in allarme · verifica Security Smart")
        if not target:
            return
        title="Security Smart"
        async def send(body,extra=None):
            if cfg is not hass.data.get(KEY):
                return False
            try:
                await hass.services.async_call("notify",target,{"title":title,"message":body,"data":extra or {}},blocking=True)
                return True
            except Exception:
                record("push","Notifica non inviata")
                return False
        if entity:
            if target not in recipients:
                await send("Rilevazione di sicurezza · "+entity.name)
            return
        if target not in recipients:
            await send("Centrale in allarme · verifica Security Smart")
        if not plan(cfg)["images"]:
            return
        await asyncio.sleep(26)
        if cfg is not hass.data.get(KEY) or not alarm.get("zone") or alarm.get("ambiguous"):
            return
        panel=hass.states.get(cfg["panel"])
        if not panel or panel.state!="triggered" or not log.live or log.live[1] is not alarm:
            return
        camera=next((x["camera"] for x in plan(cfg)["links"] if x["zone"]==alarm["zone"]),None)
        if not camera or not root:
            return record("push","Immagine assente · verifica camera e media locali")
        name=prefix+uuid4().hex+".jpg"
        path=Path(root)/name
        try:
            async with asyncio.timeout(12):
                await hass.services.async_call("camera","snapshot",{"entity_id":camera,"filename":str(path)},blocking=True)
            if not await hass.async_add_executor_job(path.is_file):
                raise OSError
        except Exception:
            return record("push","Acquisizione immagine fallita")
        current=hass.states.get(cfg["panel"])
        if current and current.state=="triggered" and log.live and log.live[1] is alarm:
            await send("Possibile zona "+alarm["zone"]+" · immagine successiva all’allarme",{"image":"/media/local/"+name})

    entry.async_on_unload(async_track_time_change(hass,tick,second=0))
    entry.async_on_unload(async_track_time_interval(hass,cleanup,timedelta(hours=1)))
    hass.async_create_task(cleanup())
    return notify
