"""One bounded read-only session. No raw radio messages leave the worker."""
from collections import deque
from contextlib import suppress
from datetime import datetime, timezone
from time import monotonic

from .lan import connect, summarize


def now():
    return datetime.now(timezone.utc).isoformat()


def describe(value):
    """Report shape only. Do not expose unclassified DP contents."""
    if isinstance(value, str):
        return f"testo · {len(value.encode('utf-8'))} byte"
    if isinstance(value, (bytes, bytearray)):
        return f"binario · {len(value)} byte"
    if isinstance(value, bool):
        return "booleano"
    if isinstance(value, (float, int)):
        return "numero"
    if isinstance(value, (list, dict)):
        return f"struttura · {len(value)} elementi"
    return "non classificato"


class History:
    def __init__(self):
        self.events = deque(maxlen=80)
        self.previous = {}
        self.samples = 0

    def record(self, reply, uid, cloud, source):
        if not isinstance(reply, dict) or reply.get("Err") or reply.get("devId", uid) != uid:
            raise ValueError
        raw = reply.get("dps")
        if not isinstance(raw, dict):
            if source == "rx":
                return  # heartbeat acknowledgement
            raise ValueError
        values = {int(k): v for k, v in raw.items()
                  if str(k).isascii() and str(k).isdigit() and 0 < int(k) <= 255}
        if not values:
            raise ValueError
        rows, hashes = summarize(values, cloud, self.previous if self.samples else None)
        # A pushed frame is often partial. Omitted fields have not disappeared.
        self.previous.update(hashes)
        self.samples += 1
        changes = [r for r in rows if r["dp"] in values and
                   (source == "rx" or r["result"] != "same" or self.samples == 1)]
        for row in changes:
            if not row["name"] or (row["dp"] == 23 and row["value"] is None):
                row["format"] = describe(values[row["dp"]])
        if changes:
            self.events.appendleft(dict(time=now(), source=source, rows=changes))


async def listen(job, ready, cloud, session, uid, address, key, version,
                 factory=connect, clock=monotonic):
    history = History()
    device = None
    deadline = clock() + 600
    try:
        if not ready() or not session["active"]:
            return
        device = await job(factory, uid, address, key, version)
        device.set_socketPersistent(True)
        refresh = beat = 0
        while ready() and session["active"] and clock() < deadline:
            if clock() >= refresh:
                source = "poll"
                reply = await job(device.status)
                refresh = clock() + 30
                beat = clock() + 8
            else:
                if clock() >= beat:
                    ack = await job(device.heartbeat)
                    if isinstance(ack, dict) and ack.get("Err"):
                        raise ValueError
                    beat = clock() + 8
                    continue
                source = "rx"
                reply = await job(device.receive)
                if reply is None:
                    continue
            if not ready() or not session["active"]:
                break
            history.record(reply, uid, cloud(), source)
            session.update(events=list(history.events), samples=history.samples)
    except Exception:
        session["error"] = True
    finally:
        session["active"] = False
        if device is not None:
            with suppress(Exception):
                await job(device.close)
