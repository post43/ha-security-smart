"""Transient, passive G30 observations. No device I/O."""
from datetime import datetime, timezone
from uuid import uuid4
from .decoder import zone

KEYS=("sub_state","sub_class","sub_type","zone_attribute","alarm_msg","notification_msg")
CONTACT={"door","window","opening","garage_door"}
WINDOW=10


class Observations:
    def __init__(self):
        self.events=[]
        self.until=None
        self.end=None
        self.status="idle"
        self.session=uuid4().hex
        self.values={}
        self.sequence=0

    def start(self, now, values):
        self.__init__()
        self.values=dict(values)
        self.until=now+600
        self.status="running"

    def stop(self, now, reason="stopped"):
        if self.until is not None:
            self.until=None
            self.end=now
            self.status=reason

    def running(self, now):
        if self.until is not None and now>=self.until:
            self.stop(self.until,"expired")
        if self.end is not None and now-self.end>=1800:
            self.__init__()
        return self.until is not None

    def add(self, now, key, value, code=None, before=None):
        self.sequence+=1
        self.events.insert(0,dict(seq=self.sequence,at=now,key=key,value=value,
            before=before,zone=code,time=datetime.now(timezone.utc).isoformat()))
        del self.events[200:]

    def sample(self, now, values):
        if not self.running(now):
            return
        for key in KEYS:
            value=values.get(key)
            old=self.values.get(key)
            if value is not None and old is not None and old!=value:
                code=zone(value) if key in KEYS[-2:] else None
                self.add(now,key,value,code,old)
        self.values=dict(values)

    def contact(self, now, entity, before, after):
        if self.running(now) and (before,after) in (("off","on"),("on","off")):
            self.add(now,entity,after,before=before)

    def snapshot(self, now):
        active=self.running(now)
        rows=[]
        for event in self.events:
            row={k:v for k,v in event.items() if k!="at"}
            if event["zone"]:
                nearby=[x for x in self.events if abs(x["at"]-event["at"])<=WINDOW]
                row["matches"]=sorted({x["key"] for x in nearby
                    if x["key"].startswith("binary_sensor.") and x["value"]=="on"})
                row["ambiguous"]=len(row["matches"])>1 or len({x["zone"] for x in nearby if x["zone"]})>1
                row["pending"]=active and now-event["at"]<WINDOW
                row["partial"]=not active and self.end is not None and self.end-event["at"]<WINDOW
            rows.append(row)
        return dict(status=self.status,session=self.session,seconds=max(0,int((self.until or now)-now)),rows=rows)
