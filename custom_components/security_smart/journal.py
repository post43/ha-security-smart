"""Conservative association of changed messages with observed alarm edges."""
from datetime import datetime, timezone

BAD = {None, "unknown", "unavailable"}


class Journal:
    def __init__(self, rows):
        self.rows = rows[:200]
        self.live = None
        self.armed_at = None
        self.last_codes = {}

    def context(self, mode, now):
        result = {"mode": mode}
        if self.armed_at is not None and 0 <= now-self.armed_at <= 60:
            result["since_arm"] = int(now-self.armed_at)
        return result

    def passive(self, mode, codes, now):
        """Observe changes only. Initial values and reconnects are baselines."""
        if mode in BAD:
            self.last_codes.clear()
            return False
        changed = False
        for key, valid in (("sub_state", ("0","1","2","3")),
                           ("master_state", ("normal","alarm"))):
            value = str(codes.get(key))
            if value not in valid:
                self.last_codes.pop(key, None)
                continue
            before = self.last_codes.get(key)
            self.last_codes[key] = value
            if before is not None and value != before:
                self.append("passive", value, dp=39 if key=="sub_state" else 32,
                            before=before, **self.context(mode, now))
                changed = True
        return changed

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
            self.armed_at = None
            self.last_codes.clear()
            return False
        if new == "arming" or new.startswith("armed_"):
            self.armed_at = now
        elif new == "disarmed":
            self.armed_at = None
        row = self.append("panel",new)
        if new == "triggered":
            self.live = (now,row)
        return True

    def message(self, code, name, now, triggered, mode=None):
        if not code:
            self.live = None
            return False
        row = self.append("rf","DP 26",zone=code,name=name,**self.context(mode,now))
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
