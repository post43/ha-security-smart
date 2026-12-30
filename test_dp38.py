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
assert query('list',0,1)=='AgE=' and query('count',0,1)=='AQE='
assert query('detail',2,1)=='AwEC'
remotes={'items':{}}
packet=parse(raw('020102010c00ffffffff020c00ffffffff'))
assert packet['category']==1
merge(remotes,packet,'t','test')
assert list(remotes['items'])==[1,2]
remotes['items'][1]['local']={'label':'A'}
merge(remotes,packet,'t','test')
assert remotes['items'][1]['local']=={'label':'A'} and not book['items'][1]['local']
for cat in [-1,2,True,255]:
    try: query('count',0,cat)
    except ValueError: continue
    raise AssertionError
assert parse('AgECAQwA/////wIMAP//////')==packet
assert query('count',0,3)=='AQM=' and query('list',0,3)=='AgM='
assert query('detail',1,3)=='AwMB'
tags={'items':{}}
for status in (255,0,0,1):
    pkt=parse(raw('020301010effff%02xffff'%status))
    assert pkt['category']==3
    merge(tags,pkt,'now','test')
assert tags['items'][1]['changes']==[dict(time='now',key='status',before=0,after=1)]
assert remotes['items'][1]['local']=={'label':'A'}
