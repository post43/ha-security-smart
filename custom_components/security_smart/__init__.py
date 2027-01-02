"""Security Smart. Single dashboard."""
from pathlib import Path
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform

DOMAIN = "security_smart"
PATH = "security-smart"
URL = "/security-smart-assets/panel.js"
PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass, entry):
    from homeassistant.components import websocket_api
    from .radio import RADIO, radio, setup_radio, edit_radio, local_archive
    from .lan_ws import lan_read, lan_watch
    from .probe_ws import lan_probe
    from .monitor import install, monitor
    from .automation import save_plan
    from .commands import info, command
    from .dashboard import dashboard, save_zones, start, catalog, save_hybrid, save_sectors
    from .companion import configure, test_notification
    if not hass.data.get(DOMAIN+"_ws"):
        websocket_api.async_register_command(hass,save_hybrid)
        websocket_api.async_register_command(hass,save_sectors)
        websocket_api.async_register_command(hass,configure)
        websocket_api.async_register_command(hass,test_notification)
        websocket_api.async_register_command(hass,catalog)
        websocket_api.async_register_command(hass,radio)
        websocket_api.async_register_command(hass,local_archive)
        websocket_api.async_register_command(hass,lan_read)
        websocket_api.async_register_command(hass,lan_watch)
        websocket_api.async_register_command(hass,lan_probe)
        websocket_api.async_register_command(hass,edit_radio)
        websocket_api.async_register_command(hass,monitor)
        websocket_api.async_register_command(hass,save_plan)
        websocket_api.async_register_command(hass,info)
        websocket_api.async_register_command(hass,command)
        websocket_api.async_register_command(hass,dashboard)
        websocket_api.async_register_command(hass,save_zones)
        hass.data[DOMAIN+"_ws"]=True
    if not hass.data.get(DOMAIN + "_assets"):
        await hass.http.async_register_static_paths([
            StaticPathConfig(URL, str(Path(__file__).with_name("panel.js")), False)
        ])
        hass.data[DOMAIN + "_assets"] = True
    cfg = entry.options or entry.data
    await panel_custom.async_register_panel(
        hass, frontend_url_path=PATH, webcomponent_name="security-smart-panel",
        sidebar_title="Security Smart", sidebar_icon="mdi:shield-home-outline",
        module_url=URL + "?v=0.26.0", require_admin=True,
        config={k: cfg[k] for k in ("panel","devices")},
    )
    try:
        await start(hass,entry,cfg)
        install(hass,entry,cfg)
        await setup_radio(hass,entry,cfg)
        entry.async_on_unload(lambda:hass.data.pop(RADIO,None))
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        frontend.async_remove_panel(hass, PATH)
        raise
    hass.data[DOMAIN+"_active"]=cfg
    return True


async def async_unload_entry(hass, entry):
    active = hass.data.pop(DOMAIN+"_active",None)
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN+"_active"]=active
        return False
    from .dashboard import DASH
    from .radio import RADIO, snapshot
    timers=hass.data.get(DASH+"_timers")
    if timers:
        timers.closed=True
        await timers.stop(True)
    root=hass.data.get(RADIO)
    if root:
        await root["store"].async_save(snapshot(root))
    record=hass.data.pop(DASH,None)
    if record:
        _,log,store=record
        await store.async_save({"panel":active["panel"],"rows":log.rows})
    frontend.async_remove_panel(hass, PATH)
    return True


async def async_remove_entry(hass,entry):
    from homeassistant.helpers.storage import Store
    await Store(hass,1,"security_smart.timers."+entry.entry_id,private=True).async_remove()
    await Store(hass,1,"security_smart.radio."+entry.entry_id,private=True).async_remove()
    await Store(hass,1,"security_smart.history."+entry.entry_id,private=True).async_remove()
