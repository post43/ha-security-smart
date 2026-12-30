"""Transient, passive G30 observations. No device I/O."""
from datetime import datetime, timezone
from uuid import uuid4
import hashlib
import json
import re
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
        self.raw=None
        self.reports=0
        self.changes=0
        self.repeats=0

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

    def capture(self, now, status, reported=None):
        """Compare every cached DP without keeping credentials or raw payloads."""
        if not self.running(now):
            return
        if reported is not None:
            self.reports+=1
        if status is None:
            self.raw=None
            if reported is not None:
                self.add(now,"Tuya","Aggiornamento senza cache")
            return
        current={}
        for key,value in status.items():
            name=str(key)
            raw=json.dumps(value,default=str,sort_keys=False,ensure_ascii=True).encode()
            current[name]=hashlib.blake2s(raw,key=self.session.encode(),digest_size=16).digest()
        previous=self.raw
        self.raw=current
        if previous is None:
            return
        def display(key):
            return key if re.fullmatch(r"[a-zA-Z0-9_]{1,70}",key) else "altro"
        changed={k for k in current.keys()|previous.keys() if previous.get(k)!=current.get(k)}
        for k in sorted(changed):
            self.changes+=1
            label="DP comparso" if k not in previous else "DP assente" if k not in current else "Dato grezzo variato"
            self.add(now,"DP · "+display(k),label)
        if reported is not None:
            names={str(k) for k in reported}
            for k in sorted(names-changed):
                self.repeats+=1
                self.add(now,"Tuya · "+display(k),"Segnalato senza variazione osservata" if k in current else "Segnalato senza valore")
            if not names and not changed:
                self.add(now,"Tuya","Aggiornamento senza dettaglio DP")

    def contact(self, now, entity, before, after):
        if self.running(now) and (before,after) in (("off","on"),("on","off")):
            self.add(now,entity,after,before=before)

    def snapshot(self, now):
        active=self.running(now)
        rows=[]
        for event in self.events:
            row={k:v for k,v in event.items() if k!="at"}
            if not event["key"].startswith("binary_sensor."):
                nearby=[x for x in self.events if abs(x["at"]-event["at"])<=WINDOW]
                row["matches"]=sorted({x["key"] for x in nearby
                    if x["key"].startswith("binary_sensor.") and x["value"]=="on"})
                row["ambiguous"]=len(row["matches"])>1 or len({x["zone"] for x in nearby if x["zone"]})>1
                row["pending"]=active and now-event["at"]<WINDOW
                row["partial"]=not active and self.end is not None and self.end-event["at"]<WINDOW
            rows.append(row)
        return dict(dps=sorted(k for k in (self.raw or {}) if re.fullmatch(r"[a-zA-Z0-9_]{1,70}",k)),cache=self.raw is not None,reports=self.reports,changes=self.changes,repeats=self.repeats,status=self.status,session=self.session,seconds=max(0,int((self.until or now)-now)),rows=rows)
