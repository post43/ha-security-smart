"""Reconcile a confirmed detector list with the local inventory only."""
from uuid import uuid4


def preview(book, seen, count, user, now):
    if (not count or count[0] != user or not 0 <= now-count[1] <= 120
            or count[2] != book.get("count") or len(seen) != count[2]
            or not seen or not seen.issubset(book["items"])):
        return None
    gone = sorted(set(book["items"]) - seen)
    if not gone:
        return None
    return dict(token=uuid4().hex, ids=gone, user=user, expires=now+120,
                present=sorted(seen), revision=book.get("revision", 0))


def archive(book, proposal, token, user, now, stamp):
    if (not proposal or proposal["token"] != token or proposal["user"] != user
            or now > proposal["expires"] or proposal["revision"] != book.get("revision", 0)
            or sorted(set(book["items"]) - set(proposal["present"])) != proposal["ids"]
            or book.get("count") != len(proposal["present"])):
        raise ValueError
    for serial in proposal["ids"]:
        row = book["items"].pop(serial)
        book.setdefault("archive", []).append(dict(id=uuid4().hex, time=stamp, item=row))
    book["revision"] = book.get("revision", 0)+1


def restore(book, identifier):
    saved = next((x for x in book.get("archive", []) if x["id"] == identifier), None)
    if not saved or saved["item"]["serial"] in book["items"]:
        raise ValueError
    row = saved["item"]
    book["items"][row["serial"]] = row
    book["archive"].remove(saved)
    book["revision"] = book.get("revision", 0)+1
