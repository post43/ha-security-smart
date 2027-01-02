from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/"custom_components/security_smart"))
from hybrid import validate,evaluate
from discovery import references,revise

eid="binary_sensor.demo"
rule=dict(action="test",modes=["armed_away","armed_home"],push=False)
cfg=dict(devices=[eid],hybrid={eid:rule})
def check(r,kind="motion",target=""):
    validate({eid:r},[eid],{eid:kind},target,{})
check(rule)
assert references(cfg,[])[eid]
try: revise(cfg,[],eid,None,True)
except ValueError: pass
else: raise AssertionError
for kind in ["door","window","motion","opening","occupancy","garage_door","presence"]:
    assert evaluate(cfg,eid,kind,"off","on","armed_home")=="test"
for old in [None,"unknown","on","unavailable"]:
    assert evaluate(cfg,eid,"motion",old,"on","armed_away") is None
for mode in ["disarmed","arming","armed_night","triggered","unknown","unavailable",None]:
    assert evaluate(cfg,eid,"door","off","on",mode) is None
assert evaluate(cfg,eid,"smoke","off","on","armed_away") is None
assert evaluate(cfg,eid,"motion","on","off","armed_away") is None
assert evaluate({},eid,"door","off","on","armed_home") is None
for v in [dict(rule,push=True),dict(rule,action="alarm",push=True),dict(rule,modes=[]),dict(rule,modes=["disarmed"]),dict(rule,action="siren")]:
    try:check(v)
    except ValueError:pass
    else:raise AssertionError
rule.update(action="alarm",push=True)
check(rule,target="mobile_app_demo")
assert evaluate(cfg,eid,"door","off","on","armed_home")=="alarm"

from hybrid import Engine
other="binary_sensor.other"
pair=dict(action="test",push=False,modes=["armed_away"],pre=True,group="Front",window=10,entry=5,exit=7,cooldown=30)
rules={eid:pair,other:dict(pair)}
validate(rules,list(rules),{k:"motion" for k in rules},"",{})
for r in [dict(pair,exit=-1),dict(pair,window=0),dict(pair,entry=True),dict(pair,cooldown=3601),dict(pair,until=9999999999),dict(pair,group=""),dict(pair,action="alarm")]:
    try:validate({eid:r,other:pair},list(rules),{k:"motion" for k in rules},"",{})
    except ValueError:pass
    else:raise AssertionError(r)
engine=Engine()
engine.transition("armed_away",0)
def hit(t,source=None):
    return engine.advance(rules,t,1000+t,source)
assert hit(6,eid)==[]
assert hit(7,eid)==[("pre",[eid])]
assert hit(10,eid)==[]
assert hit(17)==[("expired",[eid])]
assert hit(18,eid)==[("pre",[eid])]
assert hit(19,other)==[]
assert hit(23)==[]
assert hit(24)==[("test",[eid,other])]
assert hit(53,other)==[]
assert hit(54,other)==[("pre",[other])]
assert hit(55,eid)==[]
engine.transition("disarmed",56)
assert hit(60)==[]
engine.transition("armed_away",62)
rules={eid:dict(action="alarm",entry=10,until=1080)}
assert hit(79,eid)==[]
assert hit(80,eid)==[]
assert hit(85,eid)==[]
assert hit(90)==[("alarm",[eid])]
assert hit(91,eid)==[]
engine.transition("unavailable",92)
assert hit(110)==[]
engine.transition("armed_away",120,False)
rules={eid:dict(action="test",exit=120)}
assert hit(121,eid)==[("test",[eid])]

from hybrid import commands,validate_outputs
choices={"siren":["siren.demo"],"script":["script.demo"],"light":["light.demo"],"notify":["mobile_app_demo"]}
out=dict(siren="siren.demo",seconds=15,light="light.demo",notify="mobile_app_demo",script="script.demo",pre_light="light.demo",pre_notify="mobile_app_demo")
validate_outputs(out,choices,{})
live=dict(action="alarm",modes=["armed_away"],push=False,pre=True,outputs=out)
validate({eid:live},[eid],{eid:"motion"},"",{},choices)
for event in ["test","pre","alarm","expired"]:
    assert commands(dict(live,action="test"),event,"Test")==[]
assert commands(live,"expired","Test")==[]
assert [k[0] for k in commands(live,"pre","Test")]==["notify","light"]
actions=commands(live,"alarm","Test")
assert [k[0] for k in actions]==["notify","light","siren","script"]
assert actions[2][2]==dict(duration=15,entity_id="siren.demo")
for bad in [dict(out,seconds=0),dict(out,seconds=121),dict(out,seconds=True),dict(out,siren="siren.missing"),dict(out,script="lock.door"),dict(out,service="stop"),{"siren":"siren.demo"}]:
    try:validate_outputs(bad,choices,{})
    except ValueError:pass
    else:raise AssertionError(bad)
