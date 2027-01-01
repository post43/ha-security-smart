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
from unittest.mock import patch
from lan import network_check
class ErrorResponse(Fake):
    def status(self):return {"Err":"914","Payload":"private"}
errors={}
assert status(*args,"3.3",ErrorResponse,errors) is None and errors=={"3.3":"key_version"}
for error,expected in [(TimeoutError(),"timeout"),(ConnectionRefusedError(),"refused"),(OSError(),"network"),(None,"open")]:
    with patch("icmplib.ping") as ping,patch("socket.socket") as sock:
        ping.return_value.is_alive=False
        instance=sock.return_value.__enter__.return_value
        instance.getsockname.return_value=("10.0.0.5",0)
        instance.connect.side_effect=[None,None,error]
        result=network_check("192.168.1.1","192.168.1.2")
        assert result["tcp"]==expected and ping.call_count==2
        assert result["checks"][1]["source"]=="10.0.0.5"
        assert result["checks"][0]["icmp"]=="silent"
rows,_=summarize({23:2,32:"normal",33:"private"}, {}, None)
display={r["dp"]:r["value"] for r in rows}
assert display[32]=="normal" and display[23]=="2" and display[33]=="7 byte UTF-8"
assert "private" not in repr(rows)
