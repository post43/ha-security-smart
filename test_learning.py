from pathlib import Path
import sys, types
pkg=types.ModuleType("security_smart")
pkg.__path__=[str(Path(__file__).parent / "custom_components/security_smart")]
sys.modules["security_smart"]=pkg
from security_smart.learning import Observations
a=Observations()
base={"alarm_msg":"Porta (01 Zona)","sub_state":"0"}
a.start(0,base)
a.sample(2,base)
a.sample(3,{})
a.sample(4,base)
assert not a.events
a.contact(5,"binary_sensor.a","unknown","on")
assert not a.events
a.contact(6,"binary_sensor.a","off","on")
a.sample(10,dict(base,alarm_msg="Porta (02 Zona)",sub_state="1"))
r=a.snapshot(11)["rows"][0]
assert r["zone"]=="02" and r["pending"] and r["matches"]==["binary_sensor.a"]
assert a.snapshot(11)["rows"][1]["before"]=="0"
a.contact(12,"binary_sensor.b","off","on")
r=a.snapshot(21)["rows"][1]
assert r["ambiguous"] and not r["pending"]
a.sample(40,dict(base,alarm_msg="(03 Zona)"))
assert a.snapshot(55)["rows"][0]["matches"]==[]
a.sample(601,base)
assert a.snapshot(601)["status"]=="expired"
assert not a.snapshot(2401)["rows"]
a.start(3000,base)
a.sample(3002,dict(base,notification_msg="Sistema disattivato"))
assert not a.events
a.sample(3003,dict(base,notification_msg="Zona 4"))
a.stop(3005,"interrupted")
assert a.snapshot(3006)["rows"][0]["partial"]
a.start(4000,base)
for n in range(230):
    a.sample(4001+n,dict(base,sub_state=str(n)))
assert len(a.events)==200
a.start(0,base)
raw={"other_dp":"private-content","sub_admin":"abc"}
a.capture(0,raw)
assert not a.events
a.capture(1,raw,["other_dp"])
a.contact(2,"binary_sensor.door","off","on")
a.capture(4,dict(raw,sub_admin="def"),["sub_admin"])
d=a.snapshot(5)
assert d["reports"]==2 and d["changes"]==1 and d["repeats"]==1
assert d["rows"][0]["matches"]==["binary_sensor.door"]
assert all(not x["zone"] for x in d["rows"])
assert "private-content" not in str(d)
a.capture(6,None)
a.capture(7,raw)
assert a.changes==1
a.capture(601,raw,["other_dp"])
assert a.reports==2 and a.status=="expired"
