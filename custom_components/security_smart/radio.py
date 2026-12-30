"""Admin-only G30 read requests. No user-provided Tuya payload."""
import asyncio
import inspect
from time import monotonic
from datetime import datetime,timezone
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from .commands import KEY
from .dp38 import parse,query
from .discovery import zones

RADIO="security_smart_radio"

def record(book,raw,origin):
    try:
        packet=parse(raw)
    except ValueError:
        return None
    stamp=datetime.now(timezone.utc).isoformat()
    if packet["count"] is not None:
        book["count"]=packet["count"]
    for row in packet["items"]:
        book["items"][row["serial"]]=dict(row,time=stamp,source=origin)
    book["events"].insert(0,dict(time=stamp,op=packet["op"],source=origin,
        count=packet["count"],ids=[x["serial"] for x in packet["items"]]))
    del book["events"][20:]
    return packet


@ws.websocket_command({vol.Required("type"):"security_smart/radio",vol.Required("panel"):str,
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
    book=hass.data.get(RADIO)
    if not book:
        return fail("inactive")
    found=tuya_device(hass,cfg["panel"])
    if not found:
        return fail("offline")
    manager,uid,device=found
    status=device.status
    category=getattr(device,"category",None)
    send=getattr(manager,"send_commands",None)
    supported=category=="mal" and "sub_admin" in status and callable(send)
    raw=status.get("sub_admin")
    if raw!=book.get("last") and not book["busy"]:
        record(book,raw,"cache")
        book["last"]=raw
    def result(outcome):
        connection.send_result(msg["id"],dict(outcome=outcome,count=book.get("count"),
            items=list(book["items"].values()),events=book["events"],supported=supported,
            present="sub_admin" in status,known=zones(cfg.get("zone_names",""))))
    op=msg["op"]
    if op=="view":
        return result("view")
    if not supported:
        return fail("unsupported")
    try:
        payload=query(op,msg["serial"])
    except ValueError:
        return fail("invalid")
    if book["busy"] or monotonic()<book["next"]:
        return fail("busy")
    def ready():
        state=hass.states.get(cfg["panel"])
        return cfg is hass.data.get(KEY) and state and state.state=="disarmed" and getattr(device,"online",False)
    if not ready():
        return fail("state")
    book["busy"]=True
    book["next"]=monotonic()+3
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
            await asyncio.sleep(.2)
            if task.done():
                if task.cancelled() or task.exception() is not None or task.result() is False:
                    return result("rejected")
            if not ready():
                return fail("state")
            current=getattr(manager,"device_map",{}).get(uid)
            value=current.status.get("sub_admin") if current else None
            if value and value!=book.get("last"):
                book["last"]=value
                packet=record(book,value,"variazione")
                if not packet:
                    invalid=True
                elif packet["op"]==op and (op!="detail" or packet["items"][0]["serial"]==msg["serial"]):
                    seen.update(item["serial"] for item in packet["items"])
                    matched=True
            if matched and (op!="list" or len(seen)>=book.get("count",0)):
                return result("received")
        return result("partial" if matched else "unknown" if invalid else "unchanged")
    finally:
        book["busy"]=False
