"""Candidate list. Only selected entities are persisted."""
CLASSES = {"door","window","opening","garage_door","motion","occupancy","presence",
           "heat","smoke","gas","carbon_monoxide","moisture","tamper","safety","vibration"}


def candidates(states):
    return sorted(s.entity_id for s in states if
                  s.domain in {"camera","siren","lock"} or
                  (s.domain == "binary_sensor" and s.attributes.get("device_class") in CLASSES))


def zones(text):
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        num, _, name = line.partition("=")
        num = num.strip()
        if not (num.isascii() and num.isdigit() and len(num)<=3 and name.strip()):
            raise ValueError
        code = num.zfill(2)
        if code in result:
            raise ValueError
        result[code] = name.strip()
    return result


DOMAINS = ("binary_sensor", "camera", "siren", "lock", "sensor", "image", "event")
ROLES = ("automatic", "access", "motion", "fire", "video", "siren", "tamper", "technical", "other")


def references(cfg, radio):
    """Describe dependencies without sending the admin configuration to the browser."""
    result = {}
    def add(key, description):
        if key and key in cfg["devices"]:
            result.setdefault(key, []).append(description)
    for mode, name in (("home","Parziale"), ("away","Totale"), ("night","Notte")):
        for eid in cfg.get("check_"+mode, []):
            add(eid, "Controllo "+name+" · Configura")
    for key in ("alarm_source", "notification_source"):
        add(cfg.get(key), "Sorgente centrale · Configura")
    for link in cfg.get("plan", {}).get("links", []):
        for eid in [*link["sensors"], link["camera"]]:
            add(eid, "Zona "+link["zone"]+" · Profili")
    for key in cfg.get("hybrid",{}):
        add(key, "Regole di intrusione")
        for field in ("siren","timed","camera"):
            add(cfg["hybrid"][key].get("outputs",{}).get(field), "Azioni della regola "+key)
    for item in radio:
        add(item.get("local", {}).get("contact"), "Contatto RF "+str(item["serial"])+" · Radio G30")
    return result


def revise(cfg, radio, eid, values, exists):
    """Single-entity patch. A missing HA state never implicitly removes a selection."""
    devices = list(cfg["devices"])
    meta = dict(cfg.get("catalog", {}))
    if values is None:
        if eid not in devices or eid in references(cfg, radio):
            raise ValueError("linked")
        devices.remove(eid)
        meta.pop(eid, None)
    else:
        if eid not in devices:
            if not exists or eid.partition(".")[0] not in DOMAINS:
                raise ValueError("missing")
            devices.append(eid)
        if set(values) != {"name","room","role"} or values["role"] not in ROLES:
            raise ValueError("invalid")
        if any(not isinstance(v,str) or len(v)>60 or not v.isprintable() for v in values.values()):
            raise ValueError("invalid")
        meta[eid] = {k:v.strip() for k,v in values.items()}
    return {**cfg, "devices":devices, "catalog":meta}
