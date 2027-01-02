"""Offline tests. No HA connection, mobile service or real devices."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/"custom_components/security_smart"))
from alerts import Monitor,eligible,payload,validate

phone="mobile_app_demo"
r=dict(target=phone,event="panel",start="22:00",end="06:00",cooldown=10,sound="default",image=False)
validate([r],[phone])
validate([],[])
for clock in ["22:00","23:59","00:00","05:59"]:
    assert eligible(r,clock,600)
for clock in ["06:00","10:00","21:59"]:
    assert not eligible(r,clock,600)
assert not eligible(r,"23:00",599)
fire={**r,"event":"fire","cooldown":0,"start":"06:00","sound":"critical"}
validate([r,fire],[phone])
assert eligible(fire,"06:00",0)
assert payload(fire,"X","private")["data"]=={"push":{"sound":{"critical":1,"name":"default","volume":1.0}}}
assert "image" not in payload(r,"A","private")["data"]
motion={**r,"image":True,"event":"motion"}
validate([motion],[phone])
assert payload(motion,"X","pic")["data"]["image"]=="pic"
for rows in [[r,r],[{**r,"target":"notify"}],[{**r,"image":True}],[{**r,"start":"24:00"}],
             [{**fire,"end":"12:30"}],[{**fire,"cooldown":1}],[{**fire,"sound":"quiet"}],
             [{**r,"event":"fault","sound":"critical"}],[{**r,"cooldown":True}]]:
    try: validate(rows,[phone])
    except ValueError: continue
    raise AssertionError(rows)
m=Monitor()
offline=("offline","camera.demo")
battery=("battery","sensor.level")
assert list(m.update([offline,battery],0))==[battery]
assert not list(m.update([offline,battery],299))
assert list(m.update([offline,battery],300))==[offline]
assert not list(m.update([offline,battery],301))
assert not list(m.update([],302))
assert list(m.update([offline,battery],303))==[battery]
assert not list(m.update([],599))
assert not list(m.update([offline],600))
