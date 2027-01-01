"""Private per-position fingerprints. Only redacted differences reach clients."""
from base64 import b64decode
from hashlib import blake2s
from secrets import token_bytes

_KEY = token_bytes(32)
_CODES = {23: ("1", "2", "3", "4"), 32: ("normal", "alarm"), 39: ("0", "1", "2", "3")}


def collect(target, dps):
    """Preserve partial status frames, excluding stale DP38 snapshots."""
    for dp in (23, 32, 33, 39):
        if str(dp) in dps or dp in dps:
            target[dp] = dps.get(str(dp), dps.get(dp))


def _position(index, value):
    return blake2s(index.to_bytes(2, "big") + bytes([value]), key=_KEY, digest_size=16).digest()


def snapshot(dps, raw):
    """Called only after validating the reply with the DP38 decoder."""
    current = {}
    for dp in (32, 33, 38, 39, 23):
        value = dps.get(dp)
        meta = {"dp": dp, "state": "absent"}
        buf = b""
        if dp == 38:
            buf = b64decode(raw, validate=True)
            meta.update(state="present", scope="detail" if buf[0] == 3 else "list")
            if buf[0] == 3:
                meta["name_bytes"] = 0 if buf[8] == 255 else buf[8]
        elif dp in dps:
            if value is None:
                meta["state"] = "null"
            elif value == "":
                meta["state"] = "empty"
            elif dp == 33 and isinstance(value, str) and len(value) <= 512:
                buf = value.encode("utf-8", errors="surrogatepass")
                meta["state"] = "present"
            elif dp in _CODES and str(value) in _CODES[dp]:
                meta.update(state="present", value=str(value))
                buf = str(value).encode("ascii")
            else:
                meta["state"] = "invalid"
        if meta["state"] in ("present", "empty"):
            meta["size"] = len(buf)
        current[dp] = (meta, tuple(_position(i, b) for i, b in enumerate(buf)))
    return current


def report(current, baseline=None):
    rows = []
    for dp, (meta, values) in current.items():
        row = dict(meta, result="baseline")
        if baseline is not None:
            old, before = baseline[dp]
            row["previous"] = dict(old)
            if meta["state"] != old["state"]:
                row["result"] = "presence"
            elif meta["state"] != "present" or meta.get("scope") != old.get("scope"):
                row["result"] = "unknown"
            else:
                indices = [i for i, (a, b) in enumerate(zip(before, values)) if a != b]
                row.update(result="same" if values == before else "changed",
                           count=len(indices), offsets=indices[:24],
                           length_delta=len(values) - len(before))
        rows.append(row)
    return rows
