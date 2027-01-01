"""Simulated G30, without HA, network access or credentials."""
import asyncio
import sys
import types
from pathlib import Path
pkg = types.ModuleType("watch_test")
pkg.__path__ = [str(Path(__file__).parent / "custom_components/security_smart")]
sys.modules[pkg.__name__] = pkg
from watch_test.lan_watch import History, listen

h = History()
def sample(data, source="rx"):
    h.record({"dps":data}, "mock", {"sub_state":0}, source)
sample({"39":0, "38":"private"}, "poll")
sample({"24":"Normal"})
sample({"39":1})
assert h.events[0]["rows"][0]["result"] == "changed"
assert h.events[0]["rows"][0]["equal"] is False
sample({"39":1})
assert h.events[0]["rows"][0]["result"] == "same"
assert "private" not in repr(h.events)
for _ in range(90):
    sample({"38":"private"})
assert len(h.events) == 80
try:
    h.record({"devId":"other","dps":{"39":1}}, "mock", {}, "rx")
    raise AssertionError
except ValueError:
    pass

async def run(mode):
    session = {"active":True}
    class Fake:
        ticks = polls = beats = 0
        closed = False
        def set_socketPersistent(self, value):
            assert value
        def status(self):
            self.polls += 1
            return {"dps":{"39":0}}
        def receive(self):
            self.ticks += 1
            if mode == "fail":
                raise OSError("private")
            if mode == "stop":
                session["active"] = False
            if self.ticks == 1:
                return {"dps":{"39":1}}
        def heartbeat(self):
            self.beats += 1
        def close(self):
            self.closed = True
    fake = Fake()
    async def job(fn,*args):
        return fn(*args)
    await listen(job, lambda:mode!="arm" or fake.ticks==0, dict, session,
                 "mock", "host", "fake", "3.5", lambda *args:fake, lambda:fake.ticks)
    assert fake.closed and not session["active"] and "private" not in repr(session)
    if mode == "normal":
        assert fake.polls == 20 and fake.beats and fake.ticks == 600
        assert session["events"][1]["source"] == "rx"
    else:
        assert session["samples"] == 1
        assert bool(session.get("error")) == (mode=="fail")
for mode in ("normal","arm","stop","fail"):
    asyncio.run(run(mode))
