"""Tuya mal detectors, remotes and RFID. No management writes."""
import base64

CATEGORIES = (0, 1, 3)

def query(op, serial=0, category=0):
    if type(category) is not int or category not in CATEGORIES or type(serial) is not int:
        raise ValueError
    if op=="count" and serial==0:
        request=bytes((1,category))
    elif op=="list" and serial==0:
        request=bytes((2,category))
    elif op=="detail" and type(serial) is int and 1<=serial<=255:
        request=bytes((3,category,serial))
    else:
        raise ValueError
    return base64.b64encode(request).decode("ascii")


def parse(raw):
    if not isinstance(raw,str) or len(raw)>2048:
        raise ValueError
    b=base64.b64decode(raw,validate=True)
    if len(b)<3 or b[1] not in CATEGORIES or b[0] not in (1,2,3):
        raise ValueError
    op=b[0]
    if op==1:
        if len(b)!=3:
            raise ValueError
        return dict(category=b[1],op="count",count=b[2],items=[])
    if op==3 and len(b)==3:
        raise ValueError
    pos=3 if op==2 else 2
    items=[]
    while pos<len(b):
        # Tuya remote list example includes a single trailing FF after all rows.
        if op==2 and b[1]==1 and items and len(items)==b[2] and b[pos:]==b"\xff":
            break
        if len(b)-pos<7:
            raise ValueError
        serial,kind,attr,link,status,battery,length=b[pos:pos+7]
        pos+=7
        length=0 if length==255 else length
        if length%2 or pos+length>len(b) or any(row["serial"]==serial for row in items):
            raise ValueError
        name=b[pos:pos+length].decode("utf-16-be").strip("\ufeff\x00 ")
        pos+=length
        if (name and not name.isprintable()) or link not in (0,1,255) or status not in (0,1,2,3,255) or battery not in (0,1,255):
            raise ValueError
        items.append(dict(serial=serial,kind=kind,attribute=attr,link=link,status=status,battery=battery,name=name))
    if op==3 and len(items)!=1 or op==2 and (len(items)>min(5,b[2]) or (b[2] and not items)):
        raise ValueError
    return dict(category=b[1],op="list" if op==2 else "detail",count=b[2] if op==2 else None,items=items)


def merge(book, packet, stamp, origin):
    # G30 returns a group length, not an inventory total, in opcode 2.
    if packet["op"]=="count":
        book["count"]=packet["count"]
    for row in packet["items"]:
        previous=book["items"].get(row["serial"],{})
        history=previous.get("changes",[])
        if previous.get("kind")==row["kind"]:
            for key in ("status","battery","link"):
                before=previous.get(key,255)
                after=row[key]
                if before!=after and 255 not in (before,after):
                    history=[dict(time=stamp,key=key,before=before,after=after),*history[:4]]
        else:
            history=[]
        book["items"][row["serial"]]=dict(row,local=previous.get("local",{}),
            changes=history,time=stamp,source=origin)


def complete(op,seen,total):
    return op!="list" or (total is not None and len(seen)==total)
