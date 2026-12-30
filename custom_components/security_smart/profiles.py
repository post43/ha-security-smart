"""Pure validation and selection for local profiles."""
import re
from .discovery import zones

EMPTY = {"links": [], "profiles": [], "target": "", "images": False}


def plan(cfg):
    return cfg.get("plan",EMPTY)


def validate(cfg, data, targets, flags):
    def require(ok):
        if not ok:
            raise ValueError
    require(isinstance(data,dict) and set(data)==set(EMPTY))
    require(data["target"] in ["",*targets] and isinstance(data["images"],bool))
    require(not data["images"] or data["target"])
    links,profiles=data["links"],data["profiles"]
    require(isinstance(links,list) and isinstance(profiles,list) and len(links)<=200 and len(profiles)<=24)
    known=zones(cfg.get("zone_names",""))
    nums=set()
    for link in links:
        require(set(link)=={"zone","sensors","camera"})
        z=link["zone"]
        require(z in known and z not in nums)
        nums.add(z)
        require(isinstance(link["sensors"],list))
        for sensor in link["sensors"]:
            require(sensor in cfg["devices"] and sensor.startswith("binary_sensor."))
        camera=link["camera"]
        require(camera=="" or (camera in cfg["devices"] and camera.startswith("camera.")))
    names=set()
    slots=set()
    for p in profiles:
        require(set(p)=={"name","mode","zones","days","time","enabled"})
        name=p["name"]
        require(isinstance(name,str) and 0<len(name.strip())<=40 and name.strip().casefold() not in names)
        names.add(name.strip().casefold())
        require(flags & {"home":1,"away":2,"night":4}.get(p["mode"],0))
        require(isinstance(p["zones"],list) and set(p["zones"])<=nums)
        require(isinstance(p["enabled"],bool) and isinstance(p["days"],list))
        require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",p["time"]))
        require(all(type(d) is int and 0<=d<7 for d in p["days"]))
        if p["enabled"]:
            require(p["days"] and cfg.get("commands") and cfg.get("pin_hash"))
            for day in p["days"]:
                slot=(day,p["time"])
                require(slot not in slots)
                slots.add(slot)


def checks(cfg,mode,profile=None):
    ids=set(cfg.get("check_"+mode,[]))
    if profile:
        for link in plan(cfg)["links"]:
            if link["zone"] in profile["zones"]:
                ids.update(link["sensors"])
    return sorted(ids)


def due(profile,local):
    return (profile["enabled"] and local.weekday() in profile["days"]
            and local.strftime("%H:%M")==profile["time"] and not local.fold)
