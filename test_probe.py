"""Simulate local DP38 frames. No socket or HA instance used."""
import asyncio
import base64
from pathlib import Path
import sys
import types

mod = types.ModuleType("probe_test")
mod.__path__ = [str(Path(__file__).parent / "custom_components/security_smart")]
sys.modules[mod.__name__] = mod
from probe_test.lan_probe import compare, decode, probe
from probe_test.lan_watch import History


def raw(hexdata):
    return base64.b64encode(bytes.fromhex(hexdata)).decode()


detail = raw("03000101020001ff00")
zero = raw("0200010001020001ff00")
assert decode(zero, 0, 1)["status"] == 1
assert decode(detail, 1, 1)["battery"] == 255
assert not decode(detail, 0, 1)
assert not decode(detail, 1, 0)
assert not decode(detail, 2, 1)
assert not decode(raw("03010101020001ff00"), 1, 1)
assert not decode("AwAB", 1, 1)
assert not decode("bad", 1, 1)
item = decode(detail, 1, 1)
assert [c["result"] for c in compare(item, dict(item, status=0))] == [
    "same", "same", "changed", "unknown"]
history = History()
for x in ["sensitive", "different", "different"]:
    history.record({"dps":{"23": x}}, "unit", {}, "rx")
assert "sensitive" not in repr(history.events) and "different" not in repr(history.events)
assert history.events[1]["rows"][0]["format"] == "testo · 9 byte"
assert history.events[1]["rows"][0]["result"] == "changed"


async def trial(mode):
    active = mode != "armed"
    sent = []
    serial = 0 if mode == "list" else 1

    class Device:
        closed = False
        ticks = 0
        def set_socketPersistent(self, on):
            assert on
        def status(self):
            nonlocal active
            if mode == "transition":
                active = False
            return {"dps":{"38":detail}}
        def set_value(self, dp, data, nowait):
            assert dp == 38 and nowait
            sent.append(data)
            if mode == "reject":
                return {"Err":"error"}
        def receive(self):
            self.ticks += 1
            if mode == "timeout":
                return None
            if mode == "wrong":
                return {"dps":{"38":zero}}
            if mode == "identity":
                return {"devId":"other", "dps":{"38":detail}}
            if mode == "echo" or self.ticks == 1:
                return {"dps":{"38":sent[0]}}
            return {"dps":{"38":zero if serial == 0 else detail}}
        def close(self):
            self.closed = True

    async def job(fn,*args):
        return fn(*args)

    device = Device()
    result = await probe(job, lambda:active, "unit", "192.168.1.5", "mock", serial, 1,
                         lambda *args:device, lambda:device.ticks)
    assert device.closed == (mode != "armed")
    assert sent == ([] if not active else ["AgA=" if serial == 0 else "AwAB"])
    assert result["outcome"] == {"armed":"state", "transition":"state", "reject":"rejected",
        "identity":"network", "echo":"timeout", "wrong":"unmatched",
        "timeout":"timeout"}.get(mode, "received")
    assert device.ticks <= 10

for case in ("armed","transition","reject","timeout","wrong","echo","identity","match","list"):
    asyncio.run(trial(case))
