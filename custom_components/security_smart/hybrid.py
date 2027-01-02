"""Opt-in intrusion rules. No device I/O."""
from time import time

CLASSES = {"door", "garage_door", "window", "opening", "motion", "occupancy", "presence"}
MODES = {"armed_away", "armed_home", "armed_night"}


def validate(rules, devices, classes, target, previous):
    if not isinstance(rules, dict) or len(rules)>256:
        raise ValueError
    for eid, rule in rules.items():
        if not (eid in devices and eid.startswith("binary_sensor.") and isinstance(rule, dict)
                and {"modes","action","push"} <= set(rule) <= {"modes","action","push","entry","exit","cooldown","group","window","until","pre"}):
            raise ValueError
        for key,limit in (("entry",300),("exit",300),("cooldown",3600),("window",300)):
            n=rule.get(key,0)
            if type(n) is not int or not 0<=n<=limit:
                raise ValueError
        group=rule.get("group","")
        if not isinstance(group,str) or len(group)>40 or not group.isprintable() or group.strip()!=group:
            raise ValueError
        if bool(group)!=bool(rule.get("window")) or type(rule.get("pre",False)) is not bool:
            raise ValueError
        until=rule.get("until",0)
        if type(until) is not int or until<0 or until>time()+86405:
            raise ValueError
        modes=rule["modes"]
        if not isinstance(modes,list) or not modes or not all(isinstance(m,str) and m in MODES for m in modes):
            raise ValueError
        if rule["action"] not in ("test","alarm") or type(rule["push"]) is not bool:
            raise ValueError
        if rule["push"] and rule["action"]!="alarm":
            raise ValueError
        if previous.get(eid)!=rule and (classes.get(eid) not in CLASSES or (rule["push"] and not target)):
            raise ValueError

    for eid,r in rules.items():
        if not r.get("group"):
            continue
        peers=[v for v in rules.values() if v.get("group")==r["group"]]
        if len(peers)<2 or any(any(v.get(k,0)!=r.get(k,0) for k in
            ("action","push","window","entry","exit","cooldown","pre")) or set(v["modes"])!=set(r["modes"]) for v in peers):
            raise ValueError


def evaluate(cfg, eid, device_class, before, after, mode):
    if before!="off" or after!="on" or device_class not in CLASSES or mode not in MODES:
        return None
    rule=cfg.get("hybrid",{}).get(eid)
    if not rule or eid not in cfg["devices"] or mode not in rule["modes"]:
        return None
    return rule["action"]


class Engine:
    """One pending event per sensor or group. Monotonic delays, UTC pauses."""
    def __init__(self):
        self.mode=None
        self.armed=None
        self.clear()

    def clear(self):
        self.pending={}
        self.blocked={}

    def transition(self, mode, now, observed=True):
        if mode!=self.mode:
            self.clear()
            self.mode=mode
            self.armed=now if observed and mode in MODES else None

    def advance(self, rules, now, wall, source=None):
        rows=[]
        for key, item in list(self.pending.items()):
            if any(e not in rules or rules[e].get("until",0)>wall for e in item["ids"]):
                del self.pending[key]
                continue
            if now<item["due"]:
                continue
            del self.pending[key]
            if item["waiting"]:
                rows.append(("expired",item["ids"]))
            else:
                rows.append((rules[item["ids"][0]]["action"],item["ids"]))
                self.blocked[key]=now+rules[item["ids"][0]].get("cooldown",0)
        if not source:
            return rows
        rule=rules[source]
        if rule.get("until",0)>wall or (self.armed is not None and now-self.armed<rule.get("exit",0)):
            return rows
        key=("group",rule["group"]) if rule.get("group") else ("entity",source)
        if now<self.blocked.get(key,0):
            return rows
        item=self.pending.get(key)
        if item:
            if not item["waiting"] or source in item["ids"]:
                return rows
            ids=item["ids"]+[source]
            del self.pending[key]
        else:
            ids=[source]
            if rule.get("pre"):
                rows.append(("pre",ids))
            if rule.get("group"):
                self.pending[key]=dict(ids=ids,waiting=True,due=now+rule["window"])
                return rows
        if rule.get("entry"):
            self.pending[key]=dict(ids=ids,waiting=False,due=now+rule["entry"])
        else:
            rows.append((rule["action"],ids))
            self.blocked[key]=now+rule.get("cooldown",0)
        return rows
