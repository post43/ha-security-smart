"""One diagnostic DP38 request. Never accept a command from the UI."""
from contextlib import suppress
from datetime import datetime, timezone
from time import monotonic

from .dp38 import parse, query
from .lan import connect, host
from .frame_report import collect, snapshot

FIELDS = ("attribute", "link", "status", "battery")


def decode(raw, serial, kind):
    try:
        packet = parse(raw)
    except ValueError:
        return None
    if packet["category"] != 0 or packet["op"] != ("detail" if serial else "list"):
        return None
    for item in packet["items"]:
        if item["serial"] == serial and item["kind"] == kind:
            return {k: item[k] for k in FIELDS}
    return None


def compare(before, after):
    return [{"field": k, "before": before[k], "after": after[k],
             "result": "unknown" if 255 in (before[k], after[k]) else
                       "same" if before[k] == after[k] else "changed"}
            for k in FIELDS]


async def probe(job, ready, uid, address, key, serial, kind, factory=connect, clock=monotonic, *, capture=None):
    # Serial zero is not a valid detail request in our existing codec.
    if type(serial) is not int or not 0 <= serial <= 255:
        raise ValueError
    payload = query("detail", serial, 0) if serial else query("list", 0, 0)
    device = None
    try:
        if not ready():
            return {"outcome": "state"}
        device = await job(factory, uid, host(address), key, "3.5")
        device.set_socketPersistent(True)
        initial = await job(device.status)
        if not ready():
            return {"outcome": "state"}
        if (not isinstance(initial, dict) or initial.get("Err")
                or initial.get("devId", uid) != uid or not initial.get("dps")
                or not isinstance(initial["dps"], dict)):
            return {"outcome": "network"}
        fields = {}
        collect(fields, initial["dps"])
        # A status snapshot can contain stale sub_admin. Only inspect new frames.
        ack = await job(device.set_value, 38, payload, True)
        if isinstance(ack, dict) and ack.get("Err"):
            return {"outcome": "rejected"}
        deadline = clock() + 10
        unmatched = False
        for _ in range(48):
            if not ready():
                return {"outcome": "state"}
            if clock() >= deadline:
                break
            reply = await job(device.receive)
            if not ready():
                return {"outcome": "state"}
            if reply is None:
                continue
            if not isinstance(reply, dict) or reply.get("Err") or reply.get("devId", uid) != uid:
                return {"outcome": "network"}
            dps = reply.get("dps")
            if not isinstance(dps, dict):
                continue
            collect(fields, dps)
            raw = dps.get("38", dps.get(38))
            if not raw or raw == payload:
                continue
            item = decode(raw, serial, kind)
            if item is not None:
                if capture is not None:
                    capture.update(snapshot(fields, raw))
                return dict(outcome="received", values=item, serial=serial, kind=kind,
                            time=datetime.now(timezone.utc).isoformat())
            unmatched = True
        return {"outcome": "unmatched" if unmatched else "timeout"}
    finally:
        if device is not None:
            with suppress(Exception):
                await job(device.close)
