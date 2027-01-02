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
