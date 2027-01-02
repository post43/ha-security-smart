"""Opt-in intrusion rules. No device I/O."""
CLASSES = {"door", "garage_door", "window", "opening", "motion", "occupancy", "presence"}
MODES = {"armed_away", "armed_home", "armed_night"}


def validate(rules, devices, classes, target, previous):
    if not isinstance(rules, dict) or len(rules)>256:
        raise ValueError
    for eid, rule in rules.items():
        if not (eid in devices and eid.startswith("binary_sensor.") and isinstance(rule, dict)
                and set(rule)=={"modes","action","push"}):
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


def evaluate(cfg, eid, device_class, before, after, mode):
    if before!="off" or after!="on" or device_class not in CLASSES or mode not in MODES:
        return None
    rule=cfg.get("hybrid",{}).get(eid)
    if not rule or eid not in cfg["devices"] or mode not in rule["modes"]:
        return None
    return rule["action"]
