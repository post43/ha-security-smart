from datetime import datetime
import sys
from pathlib import Path
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).parent / "custom_components"))
import types
package=types.ModuleType("security_smart")
package.__path__=[str(Path(__file__).parent / "custom_components/security_smart")]
sys.modules["security_smart"]=package
from security_smart.profiles import validate,checks,due,plan
from security_smart.guard import check
cfg=dict(zone_names="01=Test",devices=["binary_sensor.test","camera.test"],commands=True,pin_hash="test",check_home=["binary_sensor.other"])
assert not plan(cfg)["profiles"]
p=dict(name="Sera",mode="home",days=[0,2],time="20:10",enabled=True,zones=["01"])
data=dict(profiles=[p],links=[dict(zone="01",sensors=["binary_sensor.test"],camera="camera.test")],target="",images=False)
validate(cfg,data,[],11)
assert checks(dict(cfg,plan=data),"home",p)==["binary_sensor.other","binary_sensor.test"]
assert check('home','disarmed',11,['off','unknown'])=='blocked'
assert due(p,datetime(2026,12,30,20,10))
assert not due(p,datetime(2026,12,30,20,11))
assert not due(p,datetime(2026,12,29,20,10))
assert not due(p,datetime(2026,12,30,20,10,fold=1))
for bad in (dict(mode="disarm"),dict(mode="night"),dict(days=[]),dict(days=[7]),dict(time="24:00"),dict(zones=["02"])):
    try:validate(cfg,dict(data,profiles=[dict(p,**bad)]),[],11)
    except ValueError:continue
    raise AssertionError(bad)
for bad in (dict(profiles=[p,dict(p,name="Altro")]),dict(images=True),dict(target="other"),dict(links=[dict(data['links'][0],camera="camera.other")])):
    try:validate(cfg,dict(data,**bad),[],11)
    except ValueError:continue
    raise AssertionError(bad)
