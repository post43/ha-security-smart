"""Frame comparisons for anonymized simulated LAN replies."""
import asyncio
import base64
import json
from pathlib import Path
import sys
import types

mod = types.ModuleType("frame_test")
mod.__path__ = [str(Path(__file__).parent / "custom_components/security_smart")]
sys.modules[mod.__name__] = mod
from frame_test.frame_report import collect, snapshot, report
from frame_test.lan_probe import probe

def reply(name, status=255):
    label = name.encode("utf-16-be")
    return base64.b64encode(bytes([3,0,2,1,2,255,status,255,len(label)])+label).decode()

raw = reply("Demo")
a = snapshot({32:"normal",33:"",39:0},raw)
b = snapshot({32:"alarm",33:"sensitive",39:1},reply("Dema",1))
rows = {r["dp"]:r for r in report(b,a)}
assert rows[38]["offsets"] == [6,16]
assert rows[38]["name_bytes"] == 8
assert rows[33]["previous"]["state"] == "empty" and rows[33]["result"] == "presence"
assert rows[32]["value"] == "alarm" and rows[39]["value"] == "1"
assert rows[23]["result"] == "unknown"
assert not any(v in json.dumps(rows) for v in ("Demo","sensitive",raw))
assert all(r["result"] == "baseline" for r in report(a))
assert report(a,a)[2]["result"] == "same"
assert report(snapshot({33:None},raw))[1]["state"]=="null"
assert report(snapshot({33:3},raw))[1]["state"]=="invalid"
delta=report(snapshot({33:"z"*31},raw),snapshot({33:"a"*30},raw))[1]
assert delta["count"]==30 and len(delta["offsets"])==24 and delta["length_delta"]==1
bucket={}
collect(bucket,{"32":"normal","38":"old",33:"private"})
collect(bucket,{"39":0})
assert bucket=={32:"normal",33:"private",39:0}

class Fake:
    def set_socketPersistent(self,value):
        assert value
    def status(self):
        return {"dps":{"32":"normal","38":"ignored","33":"private"}}
    def set_value(self,dp,value,nowait):
        assert dp==38 and value=="AwAC" and nowait
    def receive(self):
        return {"dps":{"38":raw,"39":"0"}}
    def close(self):
        pass

async def job(f,*args):
    return f(*args)
frame={}
data=asyncio.run(probe(job,lambda:True,"unit","192.168.1.5","mock",2,1,
                       factory=lambda *args:Fake(),capture=frame))
assert data["outcome"]=="received"
assert frame[38][0]["size"]==17 and frame[39][0]["value"]=="0"
assert frame[32][0]["value"]=="normal" and frame[33][0]["size"]==7
assert "private" not in repr(frame)
