import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from . import DOMAIN
from .discovery import candidates, zones


def form(flow, step, old, submitted):
    errors = {}
    if submitted is not None:
        try:
            zones(submitted.get("zone_names",""))
        except ValueError:
            errors["base"] = "invalid_zones"
        else:
            data = {"devices": [], **submitted}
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
        return form(self, "user", defaults, user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return SecurityOptions()


class SecurityOptions(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        current = self.config_entry.options or self.config_entry.data
        return form(self, "init", current, user_input)
