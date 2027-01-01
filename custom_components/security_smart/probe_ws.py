"""Admin diagnostics, scoped to a known detector, no inventory mutations."""
from time import monotonic
import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event

from .commands import KEY
from .lan import host
from .lan_probe import compare, probe
from .radio import RADIO
from .frame_report import report


@ws.websocket_command({vol.Required("type"): "security_smart/lan_probe",
                       vol.Required("panel"): str, vol.Required("address"): str,
                       vol.Required("serial"): vol.All(int, vol.Range(min=0, max=255)),
                       vol.Required("step"): vol.In(("before", "after"))})
@ws.require_admin
@ws.async_response
async def lan_probe(hass, connection, msg):
    from .sensor import tuya_device

    def fail(code):
        connection.send_error(msg["id"], code, "Verifica DP 38 non eseguita")

    panel, serial = msg["panel"], msg["serial"]
    cfg, root = hass.data.get(KEY), hass.data.get(RADIO)
    if not cfg or cfg["panel"] != panel or not root or type(serial) is not int:
        return fail("inactive")
    row = root["groups"][0]["items"].get(serial)
    if not row or row.get("serial") != serial:
        return fail("detector")
    if root["busy"] or monotonic() < root["next"]:
        return fail("busy")
    try:
        address = host(msg["address"])
    except ValueError:
        return fail("address")
    found = tuya_device(hass, panel)
    if not found or getattr(found[2], "category", None) != "mal":
        return fail("offline")
    _, uid, device = found
    key = getattr(device, "local_key", None)
    if not isinstance(key, str) or len(key.encode()) != 16 or len(set(key)) < 2:
        return fail("key_missing")
    target = (uid, address, serial, row["kind"], connection.user.id)
    previous = root.get("probe_baseline")
    after = msg["step"] == "after"
    if after and (not previous or previous[0] != target or monotonic() - previous[1] > 600):
        return fail("baseline")
    stopped = False

    @callback
    def changed(event):
        nonlocal stopped
        state = event.data.get("new_state")
        if not state or state.state != "disarmed":
            stopped = True

    def ready():
        state = hass.states.get(panel)
        return (not stopped and cfg is hass.data.get(KEY) and root is hass.data.get(RADIO)
                and state is not None and state.state == "disarmed")

    if not ready():
        return fail("state")
    unsubscribe = async_track_state_change_event(hass, [panel], changed)
    root["busy"] = True
    try:
        if not after:
            root.pop("probe_baseline", None)
            root.pop("probe_result", None)
        frame = {}
        data = await probe(hass.async_add_executor_job, ready, uid, address, key, serial, row["kind"], capture=frame)
        if not ready():
            return fail("state")
        if data["outcome"] == "received":
            data["frames"] = report(frame, previous[3] if after else None)
            data["step"] = msg["step"]
            if after:
                data["changes"] = compare(previous[2]["values"], data["values"])
                data["before_time"] = previous[2]["time"]
            else:
                root["probe_baseline"] = (target, monotonic(), data, frame)
            root["probe_result"] = data
        connection.send_result(msg["id"], data)
    except Exception:
        return fail("network")
    finally:
        unsubscribe()
        root.update(busy=False, next=monotonic()+3)
