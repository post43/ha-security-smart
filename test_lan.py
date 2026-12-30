from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from lan import host,status,summarize
for bad in ("127.0.0.1","169.254.1.1","::1","localhost","8.8.8.8","192.168.1.2:80","10.0.0.0"):
    try:host(bad)
    except ValueError:continue
    raise AssertionError
calls=[]
class Fake:
    def __init__(self,*args):calls.append("connect")
    def status(self):
        calls.append("status")
        return {"dps":{"39":0,"26":"private-message","500":"invalid","a":1}}
    def close(self):calls.append("close")
args=("demo","192.168.1.2","0123456789abcdef")
assert status(*args,"3.1",Fake) is None and not calls
values=status(*args,"3.3",Fake)
assert calls==["connect","status","close"]
assert set(values)=={26,39}
rows,prior=summarize(values,{"sub_state":"0"},None)
assert "private-message" not in repr((rows,prior))
assert next(r for r in rows if r["dp"]==39)["equal"]
rows,_=summarize({39:1,37:0},{},prior)
assert {x["dp"]:x["result"] for x in rows if x["result"]!="absent"}=={26:"missing",37:"new",39:"changed"}
class Wrong(Fake):
    def status(self):return {"devId":"other","dps":{"39":1}}
assert status(*args,"3.4",Wrong) is None
