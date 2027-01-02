"""Admin-only G30 read requests. No user-provided Tuya payload."""
import asyncio
import inspect
from time import monotonic
from datetime import datetime,timezone
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from .commands import KEY
from .dp38 import parse,query,merge,complete,CATEGORIES
from .discovery import zones

RADIO="security_smart_radio"

async def setup_radio(hass,entry,cfg):
    from homeassistant.helpers.storage import Store
    store=Store(hass,1,"security_smart.radio."+entry.entry_id,private=True)
    data=await store.async_load() or {}
    groups=[dict(items={},events=[]) for _ in range(max(CATEGORIES)+1)]
    if data.get("panel")==cfg["panel"]:
        for group,saved in zip(groups,data["groups"]):
            group.update(saved)
            group["items"]={int(k):v for k,v in saved["items"].items()}
    root=hass.data[RADIO]=dict(groups=groups,store=store,panel=cfg["panel"],busy=False,next=0)


    from datetime import timedelta
    from homeassistant.core import callback
    from homeassistant.helpers.event import async_track_time_interval
    from .sensor import cached

    @callback
    def observe(_):
        if root["busy"] or root is not hass.data.get(RADIO):
            return
        raw=cached(hass,root["panel"],"sub_admin")
        if raw and raw!=root.get("last"):
            root["last"]=raw
            record(root,raw,"cache")

    entry.async_on_unload(async_track_time_interval(hass,observe,timedelta(seconds=2)))


def snapshot(root):
    return {"panel":root["panel"],"groups":root["groups"]}


def inventory(hass):
    return [dict(group=i,**group["items"][key])
            for i,group in enumerate(hass.data.get(RADIO,{}).get("groups",[]))
            for key in sorted(group["items"])]


@ws.websocket_command({vol.Required("type"):"security_smart/radio_edit",
    vol.Required("panel"):str,vol.Required("group"):vol.In(CATEGORIES),
    vol.Required("serial"):vol.All(int,vol.Range(min=0,max=255)),
    vol.Optional("identity"):vol.In(["","remote","rfid"]),
    vol.Required("label"):vol.All(str,vol.Length(max=60)),
    vol.Required("area"):vol.All(str,vol.Length(max=60)),vol.Required("contact"):str})
@ws.require_admin
@ws.async_response
async def edit_radio(hass,connection,msg):
    cfg=hass.data.get(KEY)
    root=hass.data.get(RADIO)
    contact=msg["contact"]
    state=hass.states.get(contact) if contact and cfg and contact in cfg["devices"] else None
    if (not cfg or not root or msg["panel"]!=cfg["panel"] or type(msg["group"]) is not int
            or type(msg["serial"]) is not int):
        return connection.send_error(msg["id"],"invalid","Centrale non valida")
    if root["busy"]:
        return connection.send_error(msg["id"], "busy", "Operazione in corso")
    group=root["groups"][msg["group"]]
    group["revision"]=group.get("revision",0)+1
    row=group["items"].get(msg["serial"])
    if not row or (contact and (msg["group"] or row["kind"]!=1 or not state
            or not contact.startswith("binary_sensor.") or state.attributes.get("device_class") not in
            ("door","window","opening","garage_door"))):
        return connection.send_error(msg["id"],"invalid","Contatto non valido")
    identity=msg.get("identity",row.get("local",{}).get("identity",""))
    if identity and msg["group"]!=1:
        return connection.send_error(msg["id"],"invalid","Categoria non valida")
    row["local"]={k:msg[k].strip() for k in ("label","area","contact")}
    row["local"]["identity"]=identity
    await root["store"].async_save(snapshot(root))
    connection.send_result(msg["id"],True)


def record(root,raw,origin):
    try:
        packet=parse(raw)
    except ValueError:
        return None
    stamp=datetime.now(timezone.utc).isoformat()
    book=root["groups"][packet["category"]]
    book["revision"]=book.get("revision",0)+1
    merge(book,packet,stamp,origin)
    book["events"].insert(0,dict(time=stamp,op=packet["op"],source=origin,
        count=packet["count"],ids=[x["serial"] for x in packet["items"]]))
    del book["events"][20:]
    root["store"].async_delay_save(lambda:snapshot(root),1)
    return packet


@ws.websocket_command({vol.Required("type"):"security_smart/radio",vol.Required("panel"):str,
    vol.Optional("group",default=0):vol.In(CATEGORIES),
    vol.Required("op"):vol.In(["view","count","list","detail"]),
    vol.Optional("serial",default=0):vol.All(int,vol.Range(min=0,max=255))})
@ws.require_admin
@ws.async_response
async def radio(hass,connection,msg):
    from .sensor import tuya_device
    cfg=hass.data.get(KEY)
    def fail(code):
        connection.send_error(msg["id"],code,"Richiesta radio non eseguita")
    if not cfg or cfg["panel"]!=msg["panel"]:
        return fail("inactive")
    root=hass.data.get(RADIO)
    if not root or type(msg["group"]) is not int:
        return fail("inactive")
    book=root["groups"][msg["group"]]
    found=tuya_device(hass,cfg["panel"])
    manager,uid,device=found or (None,None,None)
    status=device.status if device else {}
    category=getattr(device,"category",None)
    send=getattr(manager,"send_commands",None)
    supported=category=="mal" and "sub_admin" in status and callable(send)
    raw=status.get("sub_admin")
    if raw!=root.get("last") and not root["busy"]:
        record(root,raw,"cache")
        root["last"]=raw
    def result(outcome):
        proposal = root.get("proposal") if msg["group"] == 0 else None
        pending = None
        if (proposal and proposal["user"] == connection.user.id
                and proposal["expires"] >= monotonic()
                and proposal["revision"] == book.get("revision",0)):
            pending = dict(ids=proposal["ids"], token=proposal["token"])
        connection.send_result(msg["id"],dict(outcome=outcome,count=book.get("count"),
            archive=book.get("archive",[]), pending=pending,
            items=[book["items"][k] for k in sorted(book["items"])],events=book["events"],supported=supported,
            present="sub_admin" in status,known=zones(cfg.get("zone_names",""))))
    op=msg["op"]
    if op=="view":
        return result("view")
    if not supported:
        return fail("unsupported")
    try:
        payload=query(op,msg["serial"],msg["group"])
    except ValueError:
        return fail("invalid")
    if root["busy"] or monotonic()<root["next"]:
        return fail("busy")
    def ready():
        state=hass.states.get(cfg["panel"])
        return cfg is hass.data.get(KEY) and state and state.state=="disarmed" and getattr(device,"online",False)
    if not ready():
        return fail("state")
    root["busy"]=True
    root["next"]=monotonic()+3
    if msg["group"] == 0:
        root.pop("proposal", None)
        if op != "list":
            root.pop("count_check", None)
    async def dispatch():
        args=(uid,[{"code":"sub_admin","value":payload}])
        if inspect.iscoroutinefunction(send):
            return await send(*args)
        reply=await hass.async_add_executor_job(send,*args)
        return await reply if inspect.isawaitable(reply) else reply
    try:
        task=hass.async_create_task(dispatch())
        end=monotonic()+12
        matched=False
        invalid=False
        seen=set()
        while monotonic()<end:
            await asyncio.sleep(.05)
            if task.done():
                if task.cancelled() or task.exception() is not None or task.result() is False:
                    return result("rejected")
            if not ready():
                return fail("state")
            current=getattr(manager,"device_map",{}).get(uid)
            value=current.status.get("sub_admin") if current else None
            if value and value!=root.get("last"):
                root["last"]=value
                packet=record(root,value,"variazione")
                if not packet:
                    invalid=True
                elif packet["category"]==msg["group"] and packet["op"]==op and (op!="detail" or packet["items"][0]["serial"]==msg["serial"]):
                    seen.update(item["serial"] for item in packet["items"])
                    matched=True
            if matched and task.done() and complete(op,seen,book.get("count")):
                if msg["group"] == 0 and not invalid:
                    if op == "count":
                        root["count_check"] = (connection.user.id, monotonic(), book["count"])
                    if op == "list":
                        from .reconcile import preview
                        root["proposal"] = preview(book, seen, root.pop("count_check", None),
                                                   connection.user.id, monotonic())
                return result("received")
        return result("partial" if matched else "unknown" if invalid else "unchanged")
    finally:
        root["busy"]=False


@ws.websocket_command({vol.Required("type"): "security_smart/archive",
                       vol.Required("panel"): str,
                       vol.Required("action"): vol.In(("archive", "restore")),
                       vol.Required("token"): str})
@ws.require_admin
@ws.async_response
async def local_archive(hass, connection, msg):
    from copy import deepcopy
    from .reconcile import archive, restore
    root = hass.data.get(RADIO)
    if not root or root["panel"] != msg["panel"] or root["busy"]:
        return connection.send_error(msg["id"], "busy", "Inventario non disponibile")
    book = root["groups"][0]
    updated = deepcopy(book)
    root["busy"] = True
    try:
        if msg["action"] == "archive":
            archive(updated, root.get("proposal"), msg["token"], connection.user.id,
                    monotonic(), datetime.now(timezone.utc).isoformat())
        else:
            restore(updated, msg["token"])
        groups = [updated, *root["groups"][1:]]
        await root["store"].async_save(dict(panel=root["panel"], groups=groups))
        root["groups"] = groups
        root.pop("proposal", None)
        root.pop("probe_baseline", None)
        connection.send_result(msg["id"], True)
    except ValueError:
        connection.send_error(msg["id"], "stale", "Elenco scaduto o numero già presente")
    finally:
        root["busy"] = False
