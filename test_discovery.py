import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from types import SimpleNamespace
from discovery import candidates, zones

def entity(id, kind):
    return SimpleNamespace(domain=id.split('.')[0],entity_id=id,attributes={'device_class':kind})

assert candidates([entity('camera.a',None),entity('binary_sensor.b','smoke'),
                   entity('sensor.c','temperature')])==['binary_sensor.b','camera.a']
assert zones("1=Ingresso\n 02=Scala ")=={'01':'Ingresso','02':'Scala'}
for bad in ('1=a\n01=b','zona','00=','1234=test'):
    try:
        zones(bad)
    except ValueError:
        continue
    raise AssertionError(bad)
