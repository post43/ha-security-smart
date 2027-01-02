"""Offline regression tests for detector supervision."""
from pathlib import Path
import sys
from types import SimpleNamespace as Record
sys.path.insert(0, str(Path(__file__).parent / "custom_components/security_smart"))
from fire import classify, telemetry, transition

assert transition("off","on") == "on"
assert transition("on","off") == "off"
assert transition(None,"on") is None
for gap in ("unknown","unavailable"):
    assert transition("on",gap) == "lost"
    assert transition(gap,"on") == "restored_on"
    assert transition(gap,"off") == "restored_off"
    assert transition(gap,gap) is None
for dc in ("smoke","gas","carbon_monoxide","heat"):
    assert classify("binary_sensor.a",None,Record(original_device_class=dc)) == dc
    assert classify("sensor.a",Record(attributes={"device_class":dc}),None) is None
assert classify("binary_sensor.a",Record(attributes={"device_class":"door"}),None) is None
def item(key,dc,disabled=False,hidden=False):
    return Record(entity_id=key,original_device_class=dc,disabled_by=disabled,hidden_by=hidden)
items=[item("sensor.level","battery"),item("binary_sensor.error","problem"),
       item("binary_sensor.hidden","battery",hidden=True),item("sensor.disabled","battery",True),
       item("button.test","problem"),item("sensor.private","temperature")]
assert telemetry(items,lambda _:None)==[{"id":"sensor.level","kind":"battery"},
                                         {"id":"binary_sensor.error","kind":"problem"}]
