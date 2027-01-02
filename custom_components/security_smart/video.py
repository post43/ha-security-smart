"""Optional camera actions. No access to alarm-panel services."""
import asyncio
from pathlib import Path
from time import monotonic, time
from uuid import uuid4


class Timers:
    """Persist ownership before activation. Recover interrupted stop requests."""
    def __init__(self, store, call, report):
        self.store, self.call, self.report = store, call, report
        self.active = {}
        self.lock = asyncio.Lock()
        self.closed = False
        self.next_retry = {}

    async def restore(self):
        for eid, value in (await self.store.async_load() or {}).items():
            if eid.startswith(("light.","siren.")) and isinstance(value,(float,int)) and 0<=time()-value<900:
                self.active[eid] = (value,0)

    async def persist(self):
        await self.store.async_save({k:v[0] for k,v in self.active.items()})

    async def start(self, eid, seconds, valid):
        async with self.lock:
            if self.closed or eid in self.active or not valid():
                return self.report("Azione temporizzata ignorata · "+eid)
            self.active[eid] = (time(),monotonic()+seconds)
            try:
                await self.persist()
            except Exception:
                self.active.pop(eid,None)
                return self.report("Timer non salvato, attivazione annullata · "+eid)
            if self.closed or not valid():
                self.active.pop(eid,None)
                await self.persist()
                return
            try:
                async with asyncio.timeout(min(seconds,8)):
                    await self.call(eid.split(".")[0],"turn_on",{"entity_id":eid},blocking=True)
                self.report("Accensione richiesta · "+eid)
            except Exception:
                self.report("Accensione non confermata · "+eid)
                self.active[eid]=(time(),0)

    def due(self, force=False):
        now=monotonic()
        return [k for k,(_,end) in self.active.items()
                if force or (now>=end and now>=self.next_retry.get(k,0))]

    async def stop(self, force=False):
        async with self.lock:
            for eid in self.due(force):
                try:
                    async with asyncio.timeout(5):
                        await self.call(eid.split(".")[0],"turn_off",{"entity_id":eid},blocking=True)
                except Exception:
                    if eid not in self.next_retry:
                        self.report("Spegnimento fallito, nuovo tentativo · "+eid)
                    self.next_retry[eid]=monotonic()+10
                    if time()-self.active[eid][0]<900:
                        continue
                    self.report("Verifica manualmente lo spegnimento · "+eid)
                else:
                    self.report("Spegnimento richiesto · "+eid)
                self.active.pop(eid,None)
                self.next_retry.pop(eid,None)
                await self.persist()


async def photo(hass, entry_id, camera, target, title, valid, report, row, save):
    root=hass.config.media_dirs.get("local")
    if not root or not valid():
        return report("Foto non disponibile · "+camera)
    filename="security_smart_"+entry_id+"_"+uuid4().hex+".jpg"
    path=Path(root)/filename
    try:
        async with asyncio.timeout(12):
            await hass.services.async_call("camera","snapshot",{"entity_id":camera,"filename":str(path)},blocking=True)
        if not await hass.async_add_executor_job(lambda:path.is_file() and path.stat().st_size>0):
            raise OSError
    except Exception:
        return report("Acquisizione foto fallita · "+camera)
    if not valid():
        await hass.async_add_executor_job(lambda:path.unlink(missing_ok=True))
        return
    row.update(snapshot="/media/local/"+filename,camera=camera)
    save()
    if target and target.startswith("mobile_app_"):
        try:
            await hass.services.async_call("notify",target,{"title":"Security Smart · Foto",
                "message":title+" · Scatto successivo alla rilevazione","data":{"image":row["snapshot"]}},blocking=True)
        except Exception:
            report("Invio foto fallito · "+camera)
