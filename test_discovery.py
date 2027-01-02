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

from discovery import references, revise
door="binary_sensor.door"
camera="camera.a"
cfg={"devices":[door,camera],"check_away":[door],"plan":{"links":[{"sensors":[door],"zone":"01","camera":camera}]},"pin_hash":"demo"}
meta={"name":"Test","room":"Studio","role":"motion"}
radio=[{"serial":2,"local":{"contact":door}}]
assert len(references(cfg,radio)[door])==3
new=revise(cfg,radio,"binary_sensor.motion",meta,True)
assert new["pin_hash"]=="demo" and len(cfg["devices"])==2 and len(new["devices"])==3
assert revise(new,radio,"binary_sensor.motion",None,False)["devices"]==cfg["devices"]
assert revise(new,radio,"binary_sensor.motion",meta,False)["devices"]==new["devices"]
for eid,values,exists in [(door,None,True),(camera,None,False),("switch.x",meta,True),("sensor.missing",meta,False),(door,{**meta,"role":"invalid"},True),(door,{**meta,"name":"x"*61},True)]:
    try: revise(cfg,radio,eid,values,exists)
    except ValueError: pass
    else: raise AssertionError(eid)
assert candidates([entity("binary_sensor.heat","heat")])==["binary_sensor.heat"]

from discovery import validate_sectors
members = ["binary_sensor.door", "camera.front"]
sector = dict(name="Ingresso", radio=["01","10"], members=members)
validate_sectors([sector], members)
validate_sectors([{**sector,"radio":[]}], members)
validate_sectors([{**sector,"members":[]}], [])
validate_sectors([], [])
assert set(references(dict(devices=members,sectors=[sector]), [])) == set(members)
for invalid in [dict(name="ingresso",radio=["03"],members=[]),
                dict(name="Altra",radio=["01"],members=[]),
                dict(name="Altra",radio=[],members=[]),
                dict(name="Altra",radio=["001"],members=[]),
                dict(name="Altra",radio=[],members=["camera.unknown"]),
                dict(name="Altra",radio=[],members=["siren.demo"])]:
    try:
        validate_sectors([sector,invalid], members+["siren.demo"])
    except ValueError:
        continue
    raise AssertionError(invalid)
