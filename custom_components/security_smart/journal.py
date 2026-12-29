"""Conservative association of changed messages with observed alarm edges."""
from datetime import datetime, timezone

BAD = {None, "unknown", "unavailable"}


class Journal:
    def __init__(self, rows):
        self.rows = rows[:200]
        self.live = None

    def append(self, kind, value, **details):
        row = dict(time=datetime.now(timezone.utc).isoformat(),kind=kind,value=value,**details)
        self.rows.insert(0,row)
        del self.rows[200:]
        return row

    def transition(self, old, new, now):
        if old == new:
            return False
        self.live = None
        if old in BAD or new in BAD:
            return False
        row = self.append("panel",new)
        if new == "triggered":
            self.live = (now,row)
        return True

    def message(self, code, name, now, triggered):
        if not code:
            self.live = None
            return False
        row = self.append("rf","DP 26",zone=code,name=name)
        if triggered and self.live and 0 <= now-self.live[0] <= 25:
            alarm = self.live[1]
            if "zone" in alarm:
                alarm.pop("zone",None)
                alarm.pop("name",None)
                alarm["ambiguous"]=True
                self.live=None
            else:
                alarm.update(zone=code,name=name)
        return True
