from pathlib import Path
import base64,sys
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from dp38 import parse,query
assert parse("AQAC")["count"]==2
assert query("count")=="AQA=" and query("list")=="AgA=" and query("detail",1)=="AwAB"
assert parse("AwABDAD///8MAFMAZQBuAHMAbwBy")["items"][0]["name"]=="Sensor"
def raw(hexdata):
    return base64.b64encode(bytes.fromhex(hexdata)).decode()
assert len(parse(raw("020002010100ffffffFF020100ff000000"))["items"])==2
for op,num in [('write',0),('detail',0),('detail',256),('list',3)]:
    try:query(op,num)
    except ValueError:continue
    raise AssertionError
for bad in ('',None,'AQE=','AgA=','AwAB','BAAA',raw('0200010101'),raw('0300010100ffffff0300')):
    try:parse(bad)
    except ValueError:continue
    raise AssertionError
