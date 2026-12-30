from datetime import timedelta
import logging
import voluptuous as vol
from homeassistant.components.sensor import PLATFORM_SCHEMA, SensorEntity
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.core import callback
from .decoder import decode, zone, Changes

SCAN_INTERVAL = timedelta(seconds=10)
LOG = logging.getLogger(__name__)
PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required("panel"): cv.entity_id,
    vol.Optional("zones", default={}): {str: str},
    vol.Optional("alarm_source"): cv.entity_id,
    vol.Optional("notification_source"): cv.entity_id,
})

async def async_setup_entry(hass, entry, async_add_entities):
    from .discovery import zones
    cfg = entry.options or entry.data
    await async_setup_platform(hass, {**cfg, "zones": zones(cfg.get("zone_names",""))}, async_add_entities)


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Message(config,k,n) for k,n in [
        ("alarm_msg","G30 messaggio allarme"),
        ("notification_msg","G30 notifica")]])

def tuya_device(hass,panel):
    item = er.async_get(hass).async_get(panel)
    if not item or not item.device_id or not item.config_entry_id:
        return None
    dev = dr.async_get(hass).async_get(item.device_id)
    entry = hass.config_entries.async_get_entry(item.config_entry_id)
    if not dev or not entry or entry.domain != "tuya":
        return None
    runtime = getattr(entry,"runtime_data",None)
    for manager in (getattr(runtime,"manager",None),getattr(runtime,"device_manager",None),runtime):
        devices = getattr(manager,"device_map",None)
        if not hasattr(devices,"get"):
            continue
        for domain,uid in dev.identifiers:
            if domain != "tuya":
                continue
            obj = devices.get(uid)
            if obj is None or getattr(obj,"online",True) is False:
                continue
            status = getattr(obj,"status",None)
            if isinstance(status,dict):
                return manager,uid,obj
    return None

def cached(hass,panel,key):
    found=tuya_device(hass,panel)
    return found[2].status.get(key) if found else None


class Message(SensorEntity):
    _attr_icon = "mdi:message-alert-outline"
    def __init__(self,cfg,key,name):
        self.panel = cfg["panel"]
        self.key = key
        self.source = cfg.get(key.split("_")[0]+"_source")
        self.zones = cfg["zones"]
        self._attr_name = name
        self._attr_unique_id = f"security_smart_{self.panel}_{key}"
        self.track = Changes()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_state_change_event(
            self.hass,[self.panel]+([self.source] if self.source else []),self.refresh))

    @callback
    def refresh(self,event):
        self.read()
        self.async_write_ha_state()

    async def async_update(self):
        self.read()

    @callback
    def read(self):
        panel = self.hass.states.get(self.panel)
        attrs = {"dp":26 if self.key=="alarm_msg" else 101,
                 "origine":self.source or "cache Tuya", "centrale":self.panel}
        msg = None
        if not panel or panel.state in ("unknown","unavailable"):
            attrs["diagnosi"]="Centrale non disponibile"
        else:
            try:
                if self.source:
                    src = self.hass.states.get(self.source)
                    raw = src.state if src else None
                else:
                    raw = panel.attributes.get(self.key) or cached(self.hass,self.panel,self.key)
                msg = decode(raw)
                attrs["diagnosi"]="Messaggio memorizzato" if msg else "DP assente o non decodificabile"
            except (AttributeError,KeyError,TypeError,RuntimeError):
                attrs["diagnosi"]="Cache non compatibile"
        code = zone(msg) if self.key=="alarm_msg" else None
        from .discovery import zones
        cfg = self.hass.data.get("security_smart_active")
        mapping = zones(cfg.get("zone_names","")) if cfg and cfg["panel"] == self.panel else self.zones
        attrs.update(zona=code,nome_zona=mapping.get(code))
        self._attr_extra_state_attributes=attrs
        self._attr_native_value=msg
        if self.track.observe(msg):
            self.hass.bus.async_fire("security_smart_message_changed",dict(attrs,messaggio=msg))
