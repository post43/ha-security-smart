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
from dp38 import merge,complete
book={"items":{}}
seen=set()
for start,n in ((0,5),(5,5),(10,2)):
    packet=parse(raw("0200%02x"%n+"".join("%02x0102ffffffff"%i for i in range(start,start+n))))
    merge(book,packet,"time","test")
    assert "count" not in book if not start else book["count"]==12
    if not start:
        merge(book,parse(raw("01000c")),"time","test")
    seen.update(book["items"])
    assert complete("list",seen,book["count"])==(start==10)
assert sorted(book["items"])==list(range(12))
assert not complete('list',seen,None)
