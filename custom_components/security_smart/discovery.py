"""Candidate list. Only selected entities are persisted."""
CLASSES = {"door","window","opening","garage_door","motion","occupancy",
           "smoke","gas","carbon_monoxide","moisture","tamper","safety","vibration"}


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
