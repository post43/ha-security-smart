import asyncio
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).parent/"custom_components/security_smart"))
from video import Timers,photo
from hybrid import commands,validate_outputs
from discovery import references

class Store:
    data={}
    async def async_save(self,values):self.data=values
    async def async_load(self):return self.data

async def test():
    calls=[]
    async def call(domain,service,data,blocking):
        calls.append((domain,service,data))
        if service=="snapshot": Path(data["filename"]).write_bytes(b"mock")
    logs=[]
    store=Store()
    timer=Timers(store,call,logs.append)
    await timer.start("siren.demo",10,lambda:False)
    assert not calls
    await timer.start("siren.demo",10,lambda:True)
    await timer.start("siren.demo",10,lambda:True)
    assert len(calls)==1 and store.data and not timer.due()
    restored=Timers(store,call,logs.append)
    await restored.restore()
    assert restored.due()==["siren.demo"]
    await restored.stop()
    assert calls[-1][:2]==("siren","turn_off") and not store.data
    await restored.start("light.demo",20,lambda:True)
    await restored.stop(True)
    assert calls[-1][:2]==("light","turn_off")
    async def fail(*args,**kwargs):raise OSError
    restored.call=fail
    await restored.start("siren.demo",20,lambda:True)
    await restored.stop()
    assert restored.active and not restored.due()
    restored.call=call
    await restored.stop(True)
    assert not restored.active
    store.async_save=fail
    calls.clear()
    await restored.start("siren.demo",10,lambda:True)
    assert not calls
    with TemporaryDirectory() as root:
        async def executor(fn):return fn()
        h=SimpleNamespace(config=SimpleNamespace(media_dirs={"local":root}),services=SimpleNamespace(async_call=call),async_add_executor_job=executor)
        row={}
        async def snap(valid):
            await photo(h,"demo","camera.demo","mobile_app_demo","Demo",valid,logs.append,row,lambda:None)
        await snap(lambda:False)
        assert not calls
        await snap(iter([True,False]).__next__)
        assert len(calls)==1 and not list(Path(root).iterdir())
        await snap(lambda:True)
        assert calls[-1][:2]==("notify","mobile_app_demo")
        assert calls[-1][2]["data"]["image"]==row["snapshot"]
        assert row["snapshot"].startswith("/media/local/security_smart_demo_")
asyncio.run(test())
choices={"camera":["camera.demo"],"timed":["siren.demo"],"light":["light.demo"]}
out=dict(camera="camera.demo",timed="siren.demo",seconds=10,light="light.demo",light_seconds=20)
validate_outputs(out,choices,{})
for invalid in [dict(out,light_seconds=301),dict(out,light_seconds=True),dict(out,timed="siren.other"),dict(out,camera="camera.other"),dict(out,siren="siren.demo")]:
    try:validate_outputs(invalid,{**choices,"siren":["siren.demo"]},{})
    except ValueError:pass
    else:raise AssertionError
assert commands(dict(outputs=out,action="test"),"alarm","demo")==[]
assert commands(dict(outputs=out,action="alarm"),"alarm","demo")==[("light","turn_on",{"entity_id":"light.demo","timer":20}),("siren","turn_on",{"entity_id":"siren.demo","timer":10})]
assert "camera.demo" in references({"devices":["camera.demo"],"hybrid":{"a":{"outputs":out}}},[])
