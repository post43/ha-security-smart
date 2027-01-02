"""Admin-only, single-panel commands. No PIN stored in frontend config."""
import asyncio
from collections import deque
from time import monotonic
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from .profiles import plan,checks as required
from .guard import MODES, check, verify

KEY = "security_smart_active"


@ws.websocket_command({vol.Required("type"): "security_smart/info"})
@ws.require_admin
@ws.async_response
async def info(hass, connection, msg):
    cfg = hass.data.get(KEY)
    if not cfg:
        connection.send_error(msg["id"], "inactive", "Configurazione grafica assente")
        return
    from .radio import inventory, RADIO
    from .dashboard import DASH
    dashboard = hass.data.get(DASH)
    last_rf = next((r for r in dashboard[1].rows if r["kind"]=="rf"), None) if dashboard else None
    from .discovery import zones
    connection.send_result(msg["id"], {
        "last_rf":last_rf,
        "lan_probe":hass.data.get(RADIO, {}).get("probe_result"),
        "lan_watch":hass.data.get(RADIO, {}).get("watch", {}),
        "inventory":inventory(hass), "panel": cfg["panel"], "devices":cfg["devices"],
        "zones":zones(cfg.get("zone_names","")),
        "revision":cfg.get("revision",""),
        "profiles":[dict(p,checks=required(cfg,p["mode"],p)) for p in plan(cfg)["profiles"]],
        "checks":{m:cfg.get("check_"+m,[]) for m in MODES if m!="disarm"},
        "enabled":bool(cfg.get("commands") and cfg.get("pin_hash")),
    })


@ws.websocket_command({
    vol.Required("type"):"security_smart/command",
    vol.Required("panel"):str, vol.Required("mode"):vol.In(list(MODES)),
    vol.Required("pin"):vol.All(str,vol.Length(max=12)),
    vol.Required("expected"):str,vol.Optional("profile"):str,vol.Optional("revision"):str,
})
@ws.require_admin
@ws.async_response
async def command(hass, connection, msg):
    def fail(reason):
        connection.send_error(msg["id"], reason, "Comando non eseguito")

    cfg = hass.data.get(KEY)
    if not cfg or not cfg.get("commands") or cfg["panel"] != msg["panel"]:
        return fail("disabled")
    lock = hass.data.setdefault(KEY+"_lock", asyncio.Lock())
    if lock.locked():
        return fail("busy")
    async with lock:
        now = monotonic()
        failures = hass.data.setdefault(KEY+"_fail",deque())
        while failures and now-failures[0] >= 300:
            failures.popleft()
        if len(failures)>=5:
            return fail("limited")
        if not await hass.async_add_executor_job(verify,msg["pin"],cfg.get("pin_hash")):
            failures.append(now)
            return fail("invalid_pin")
        if cfg is not hass.data.get(KEY):
            return fail("disabled")
        panel = hass.states.get(cfg["panel"])
        if not panel or panel.state != msg["expected"]:
            return fail("state")
        mode = msg["mode"]
        if panel.attributes.get("code_format") or (mode!="disarm" and panel.attributes.get("code_arm_required")):
            return fail("native_code")
        profile=None
        if "profile" in msg:
            profile=next((p for p in plan(cfg)["profiles"] if p["name"]==msg["profile"]),None)
            if not profile or profile["mode"]!=mode or msg.get("revision")!=cfg.get("revision"):
                return fail("state")
        checks = [hass.states.get(e) for e in required(cfg,mode,profile)]
        reason = check(mode,panel.state,panel.attributes.get("supported_features",0),
                       [s.state if s else None for s in checks])
        if reason:
            from .dashboard import DASH
            if reason=="blocked" and DASH+"_emit" in hass.data:
                hass.data[DASH+"_emit"]("blocked",cfg["panel"],"Inserimento bloccato · sensori non pronti")
            return fail(reason)
        if mode!="disarm" and now < hass.data.get(KEY+"_next",0):
            return fail("busy")
        if not connection.user.is_admin:
            return fail("disabled")
        try:
            await hass.services.async_call("alarm_control_panel",MODES[mode][1],
                {"entity_id":cfg["panel"]},blocking=True,context=connection.context(msg))
        except Exception:
            return fail("service")
        failures.clear()
        hass.data[KEY+"_next"]=monotonic()+10
        connection.send_result(msg["id"],{"sent":True})
