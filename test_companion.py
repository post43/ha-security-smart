"""Integration with a simulated service registry, clock and state feed only."""
import asyncio
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace as Obj
from datetime import datetime

def stub(name, **values):
    module=ModuleType(name)
    vars(module).update(values)
    sys.modules[name]=module
    return module

def passthrough(fn):
    return fn

async def run():
    clock=[]
    stub("security_smart").__path__=[str(Path(__file__).parent/"custom_components/security_smart")]
    stub("security_smart.commands",KEY="cfg")
    stub("security_smart.dashboard",DASH="dash",detector_data=lambda h,d:{})
    stub("security_smart.automation",targets=lambda h:["mobile_app_demo"])
    stub("voluptuous",Required=passthrough)
    stub("homeassistant")
    stub("homeassistant.components",websocket_api=Obj(websocket_command=lambda _:passthrough,
         require_admin=passthrough,async_response=passthrough))
    stub("homeassistant.helpers")
    stub("homeassistant.helpers.event",async_track_time_interval=lambda h,fn,t:clock.append(fn))
    stub("homeassistant.util",dt=datetime)
    from security_smart.companion import install,low
    assert low("20") and not low("21") and not low("unknown")
    sent,records,tasks=[],[],[]
    async def call(domain,target,data,blocking):
        assert domain=="notify" and blocking
        sent.append((target,data))
    cfg=dict(panel="alarm.demo",devices=[])
    log=Obj(append=lambda *a,**kw:records.append(a))
    h=Obj(data={"cfg":cfg,"dash":(None,log)},is_running=True,
          services=Obj(async_call=call),states=Obj(get=lambda _:None),
          async_create_task=lambda task:tasks.append(asyncio.create_task(task)))
    emit=install(h,Obj(async_on_unload=lambda fn:None),log,lambda:None)
    assert not emit("fire","a","test")
    target="mobile_app_demo"
    cfg["routes"]=[dict(event="motion",target=target,sound="default",image=True,
                        start="00:00",end="00:00",cooldown=10)]
    assert not emit("motion","a","message",skip={target})
    selected=emit("motion","a","message")
    assert selected=={target}
    assert not emit("motion","a","message")
    assert not emit("motion","a","photo",image="demo.jpg",only=set())
    emit("motion","a","photo",image="demo.jpg",only=selected)
    await asyncio.gather(*tasks)
    assert len(sent)==len(records)==2 and sent[1][1]["data"]["image"]=="demo.jpg"
    clock[0](None)
    assert h.data["dash_issues"] and len(records)==2
    emit("motion","b","cancelled")
    h.data["cfg"]={}
    await asyncio.gather(*tasks)
    assert len(sent)==2

if __name__=="__main__":
    asyncio.run(run())
