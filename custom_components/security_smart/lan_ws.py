"""Manual, admin-only status diagnostic on the configured panel."""
from time import monotonic
from datetime import datetime,timezone
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from .commands import KEY
from .radio import RADIO
from .lan import host,status,summarize,VERSIONS,network_check


@ws.websocket_command({vol.Required("type"):"security_smart/lan",
    vol.Required("panel"):str,vol.Required("address"):str,
    vol.Optional("router"):str,
    vol.Required("version"):vol.In(("auto",*VERSIONS))})
@ws.require_admin
@ws.async_response
async def lan_read(hass,connection,msg):
    from .sensor import tuya_device
    def fail(code):
        connection.send_error(msg["id"],code,"Lettura LAN non completata")
    cfg=hass.data.get(KEY)
    root=hass.data.get(RADIO)
    if not cfg or not root or cfg["panel"]!=msg["panel"]:
        return fail("inactive")
    try:
        address=host(msg["address"])
        if "router" in msg:
            router=host(msg["router"])
            if router==address:
                raise ValueError
    except ValueError:
        return fail("address")
    def ready():
        panel=hass.states.get(cfg["panel"])
        return cfg is hass.data.get(KEY) and root is hass.data.get(RADIO) and panel and panel.state=="disarmed"
    if not ready():
        return fail("state")
    if root["busy"] or monotonic()<root["next"]:
        return fail("busy")
    if "router" in msg:
        root["busy"]=True
        try:
            report=await hass.async_add_executor_job(network_check,router,address)
            connection.send_result(msg["id"],report)
        except Exception:
            return fail("diagnostic")
        finally:
            root["busy"]=False
            root["next"]=monotonic()+3
        return
    found=tuya_device(hass,cfg["panel"])
    if not found or getattr(found[2],"category",None)!="mal":
        return fail("offline")
    _,uid,device=found
    key=getattr(device,"local_key",None)
    if not isinstance(key,str) or len(key.encode())!=16 or len(set(key))<2:
        return fail("key_missing")
    root["busy"]=True
    try:
        errors={}
        versions=VERSIONS if msg["version"]=="auto" else (msg["version"],)
        for version in versions:
            if not ready():
                return fail("state")
            def read_once(protocol=version):
                return status(uid,address,key,protocol,errors=errors)
            values=await hass.async_add_executor_job(read_once)
            if not ready():
                return fail("state")
            errors.setdefault(version,"invalid")
            if values:
                target=(uid,address,version)
                previous=root.get("lan_data") if root.get("lan_target")==target else None
                rows,current=summarize(values,dict(device.status),previous)
                root.update(lan_target=target,lan_data=current)
                connection.send_result(msg["id"],dict(rows=rows,version=version,
                    time=datetime.now(timezone.utc).isoformat(),count=len(values)))
                return
        connection.send_result(msg["id"],dict(errors=errors))
    finally:
        root["busy"]=False
        root["next"]=monotonic()+3


@ws.websocket_command({vol.Required("type"): "security_smart/lan_watch",
                       vol.Required("panel"): str,
                       vol.Required("action"): vol.In(("start", "stop", "get")),
                       vol.Optional("address"): str,
                       vol.Optional("version"): vol.In(VERSIONS)})
@ws.require_admin
@ws.async_response
async def lan_watch(hass, connection, msg):
    from .lan_watch import listen, now
    from .sensor import tuya_device
    from homeassistant.helpers.event import async_track_state_change_event
    from homeassistant.core import callback

    def fail(code):
        connection.send_error(msg["id"], code, "Monitor LAN non disponibile")

    cfg = hass.data.get(KEY)
    root = hass.data.get(RADIO)
    panel = msg["panel"]
    if not cfg or not root or cfg["panel"] != panel:
        return fail("inactive")
    session = root.get("watch", {"active": False})
    if msg["action"] == "stop":
        session["active"] = False
    if msg["action"] != "start":
        connection.send_result(msg["id"], session)
        return
    if root["busy"] or monotonic() < root["next"]:
        return fail("busy")
    try:
        address = host(msg["address"])
        version = msg["version"]
    except (ValueError, KeyError):
        return fail("address")

    def ready():
        state = hass.states.get(panel)
        return (cfg is hass.data.get(KEY) and root is hass.data.get(RADIO)
                and state is not None and state.state == "disarmed")

    if not ready():
        return fail("state")
    found = tuya_device(hass, panel)
    if not found or getattr(found[2], "category", None) != "mal":
        return fail("offline")
    _, uid, device = found
    key = getattr(device, "local_key", None)
    if not isinstance(key, str) or len(key.encode()) != 16 or len(set(key)) < 2:
        return fail("key_missing")

    @callback
    def changed(event):
        state = event.data.get("new_state")
        if not state or state.state != "disarmed":
            session["active"] = False

    async def run():
        try:
            await listen(hass.async_add_executor_job, ready, lambda: dict(device.status),
                         session, uid, address, key, version)
        finally:
            unsubscribe()
            root.update(busy=False, next=monotonic()+3)

    session = dict(active=True, started=now(), samples=0, events=[])
    unsubscribe = async_track_state_change_event(hass, [panel], changed)
    root.update(busy=True, watch=session)
    hass.async_create_background_task(run(), "Security Smart LAN watch")
    connection.send_result(msg["id"], session)
