import base64
import re

def decode(raw):
    if not isinstance(raw, str) or not raw or len(raw)>1024:
        return None
    try:
        msg = base64.b64decode(raw.strip(), validate=True).decode("utf-16-be")
    except (ValueError, UnicodeError):
        if not re.search(r"(?i)allarme|sistema|zona|system|alarm", raw):
            return None
        msg = raw
    msg = " ".join(msg.strip("\ufeff\x00").split())
    if not msg or not msg.isprintable() or len(msg)>250:
        return None
    return msg

def zone(msg):
    found = re.findall(r"(?i)\b(\d{1,3})\s*zon[ae]\b|\bzon[ae]\s*[:#-]?\s*(\d{1,3})\b", msg or "")
    codes = {int(a or b) for a,b in found}
    if len(codes)==1:
        return f"{codes.pop():02d}"
    return None

class Changes:
    def __init__(self):
        self.last = None

    def observe(self, value):
        changed = bool(value and self.last and value != self.last)
        self.last = value
        return changed
