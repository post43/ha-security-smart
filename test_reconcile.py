from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent / "custom_components/security_smart"))
from reconcile import preview, archive, restore

def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Invalid archive action accepted")

book={"items":{i:dict(serial=i,local={"label":str(i)},changes=[1]) for i in range(12)},"count":3}
count=("admin",20,3)
for ids,check,now in [({0,1},count,25),({0,1,2},count,141),({0,1,2},("other",20,3),25),
                       ({0,1,2},None,25),({0,1,2},("admin",20,2),25),({0,1,99},count,25)]:
    assert preview(book,ids,check,"admin",now) is None
plan=preview(book,{0,1,2},count,"admin",25)
assert plan["ids"]==list(range(3,12))
for user,token,when in [("admin","bad",30),("other",plan["token"],30),("admin",plan["token"],146)]:
    reject(archive,book,plan,token,user,when,"today")
book["revision"]=1
reject(archive,book,plan,plan["token"],"admin",26,"today")
assert len(book["items"])==12
plan=preview(book,{0,1,2},count,"admin",30)
archive(book,plan,plan["token"],"admin",31,"today")
assert sorted(book["items"])==[0,1,2] and len(book["archive"])==9
assert preview(book,{0,1,2},count,"admin",33) is None
reject(archive,book,plan,plan["token"],"admin",33,"today")
item=book["archive"][0]
book["items"][3]={"serial":3}
reject(restore,book,item["id"])
del book["items"][3]
restore(book,item["id"])
assert book["items"][3]["local"]["label"]=="3" and book["items"][3]["changes"]==[1]
assert len(book["archive"])==8
