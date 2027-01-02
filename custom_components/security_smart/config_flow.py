import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from . import DOMAIN
from .discovery import candidates, zones


async def form(flow, step, old, submitted):
    from .guard import valid, create
    errors = {}
    previous=old
    saved = old.get("pin_hash")
    if submitted is not None:
        submitted = dict(submitted)
        pin = submitted.pop("new_pin","")
        repeat = submitted.pop("repeat_pin","")
        if pin != repeat or (pin and not valid(pin)) or (submitted.get("commands") and not (pin or saved)):
            errors["base"]="pin"
            old,submitted = submitted,None
        elif pin:
            saved = await flow.hass.async_add_executor_job(create,pin)
    if submitted is not None:
        try:
            zones(submitted.get("zone_names",""))
        except ValueError:
            errors["base"] = "invalid_zones"
        else:
            data = {"devices": [], **submitted}
            if step == "init" and previous.get("panel")==data["panel"]:
                from uuid import uuid4
                from .radio import inventory
                from .discovery import references
                if (flow.config_entry.options or flow.config_entry.data) != flow.original:
                    return flow.async_abort(reason="linked")
                data["sectors"]=previous.get("sectors",[])
                data["routes"]=previous.get("routes",[])
                data["hybrid"]=previous.get("hybrid",{})
                data["catalog"]={k:v for k,v in previous.get("catalog",{}).items() if k in data["devices"]}
                data["revision"]=uuid4().hex
                links=references({**previous, **{k:data.get(k,[]) for k in ("check_home","check_away","check_night")},
                    **{k:data.get(k) for k in ("alarm_source","notification_source")}},inventory(flow.hass))
                if set(links).difference(data["devices"]):
                    return flow.async_abort(reason="linked")
            if previous.get("plan") and previous.get("panel")==data["panel"]:
                from uuid import uuid4
                data["revision"]=uuid4().hex
                data["plan"]=previous["plan"]
                from .discovery import zones as parse_zones
                names=parse_zones(data.get("zone_names",""))
                if any(link["zone"] not in names or any(k and k not in data["devices"] for k in [*link["sensors"],link["camera"]]) for link in previous["plan"]["links"]):
                    return flow.async_abort(reason="linked")
                if not data.get("commands"):
                    data["plan"]={**previous["plan"],"profiles":[{**p,"enabled":False} for p in previous["plan"]["profiles"]]}
            if saved:
                data["pin_hash"]=saved
            title = "Security Smart G30" if step == "user" else ""
            return flow.async_create_entry(title=title, data=data)
        old = submitted
    found = candidates(flow.hass.states.async_all())
    fields = {
        vol.Required("panel"): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="alarm_control_panel")),
        vol.Optional("devices"): selector.EntitySelector(
            selector.EntitySelectorConfig(multiple=True, domain=["binary_sensor","camera","siren","lock","sensor","image","event"])),
        vol.Optional("zone_names"): selector.TextSelector(
            selector.TextSelectorConfig(multiline=True)),
    }
    for key in ("alarm_source","notification_source"):
        fields[vol.Optional(key)] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["sensor","input_text"]))
    for mode in ("away","home","night"):
        fields[vol.Optional("check_"+mode)] = selector.EntitySelector(
            selector.EntitySelectorConfig(multiple=True, domain="binary_sensor"))
    fields[vol.Optional("commands",default=False)] = selector.BooleanSelector()
    for key in ("new_pin","repeat_pin"):
        fields[vol.Optional(key)] = selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))
    schema = flow.add_suggested_values_to_schema(vol.Schema(fields), old)
    return flow.async_show_form(step_id=step, data_schema=schema, errors=errors,
        description_placeholders={"count":str(len(found)), "preview":", ".join(found[:10]) or "—"})


class SecurityFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        found = candidates(self.hass.states.async_all())
        panels = self.hass.states.async_entity_ids("alarm_control_panel")
        defaults = {"devices": found}
        if len(panels)==1:
            defaults["panel"] = next(iter(panels))
        return await form(self, "user", defaults, user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SecurityOptions()


class SecurityOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        current = self.config_entry.options or self.config_entry.data
        if user_input is None or not hasattr(self,"original"):
            self.original=current
        return await form(self, "init", current, user_input)
