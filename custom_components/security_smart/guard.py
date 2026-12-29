"""PIN verification and profile preconditions, independent of HA."""
import hashlib
import hmac
import re
import secrets

MODES = {"home": (1, "alarm_arm_home"), "away": (2, "alarm_arm_away"),
         "night": (4, "alarm_arm_night"), "disarm": (0, "alarm_disarm")}


def valid(pin):
    return bool(re.fullmatch(r"[0-9]{6,12}", pin))


def derive(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 600000).hex()


def create(pin):
    if not valid(pin):
        raise ValueError
    salt = secrets.token_hex(16)
    return salt + "." + derive(pin, salt)


def verify(pin, stored):
    if not valid(pin) or not stored:
        return False
    salt, digest = stored.split(".")
    return hmac.compare_digest(derive(pin, salt), digest)


def check(mode, state, flags, readings):
    if mode not in MODES or state in ("unknown","unavailable",None):
        return "unavailable"
    if mode == "disarm":
        return None if state in {"armed_home","armed_away","armed_night","armed_custom_bypass","armed_vacation","triggered","pending","arming"} else "state"
    if state != "disarmed" or not flags & MODES[mode][0]:
        return "state"
    return "blocked" if any(v != "off" for v in readings) else None
