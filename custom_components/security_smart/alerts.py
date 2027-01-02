"""Recipient policies and read-only supervision. No implicit subscriptions."""
import re

EVENTS = {"fire", "panel", "motion", "intrusion", "mode", "blocked", "offline", "battery", "fault"}
URGENT = {"fire", "panel", "motion", "intrusion"}


def validate(routes, available):
    if not isinstance(routes, list) or len(routes) > 80:
        raise ValueError
    seen = set()
    for r in routes:
        if not isinstance(r, dict) or set(r) != {"target","event","start","end","cooldown","sound","image"}:
            raise ValueError
        target, event = r["target"], r["event"]
        if not (isinstance(target,str) and target.startswith("mobile_app_") and target in available
                and isinstance(event,str) and event in EVENTS and (target,event) not in seen):
            raise ValueError
        seen.add((target,event))
        if not all(isinstance(r[k],str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",r[k]) for k in ("start","end")):
            raise ValueError
        if type(r["cooldown"]) is not int or not 0 <= r["cooldown"] <= 1440:
            raise ValueError
        if r["sound"] not in ("default","quiet","critical") or (r["sound"]=="critical" and event not in URGENT):
            raise ValueError
        if type(r["image"]) is not bool or (r["image"] and event not in ("motion","intrusion")):
            raise ValueError
        if event=="fire" and (r["start"]!=r["end"] or r["cooldown"] or r["sound"]=="quiet"):
            raise ValueError


def eligible(rule, clock, elapsed):
    a,b = rule["start"],rule["end"]
    return (a==b or (a<=clock<b if a<b else clock>=a or clock<b)) and elapsed >= rule["cooldown"]*60


def payload(rule, message, image=None):
    data = {}
    if rule["sound"]=="critical":
        data["push"]={"sound":{"name":"default","critical":1,"volume":1.0}}
    elif rule["sound"]=="quiet":
        data["push"]={"interruption-level":"passive"}
    if image and rule["image"]:
        data["image"]=image
    return {"title":"Security Smart","message":message,"data":data}


class Monitor:
    def __init__(self):
        self.since = {}
        self.reported = set()

    def update(self, problems, now):
        for key in list(self.since):
            if key not in problems:
                del self.since[key]
                self.reported.discard(key)
        for key in problems:
            delay = 300 if key[0]=="offline" else 0
            if now-self.since.setdefault(key,now)>=delay and key not in self.reported:
                self.reported.add(key)
                yield key
