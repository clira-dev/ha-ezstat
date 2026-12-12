"""Config and options flow for EzStat."""
from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_API_KEY
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EzStatAuthError, EzStatClient
from .const import CONF_ENTITIES, CONF_PREFIX, DEFAULT_PREFIX, DOMAIN


class EzStatConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await EzStatClient(async_get_clientsession(self.hass), user_input[CONF_API_KEY]).validate()
            except EzStatAuthError:
                errors["base"] = "invalid_auth"
            except (aiohttp.ClientError, TimeoutError):
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(user_input[CONF_API_KEY][-8:])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="EzStat", data=user_input)
        schema = vol.Schema(
            {
                vol.Required(CONF_API_KEY): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
                vol.Optional(CONF_PREFIX, default=DEFAULT_PREFIX): str,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={"signup_url": "https://ezstat.dev"},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EzStatOptionsFlow()


class EzStatOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        opts = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(CONF_ENTITIES, default=opts.get(CONF_ENTITIES, [])): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor", multiple=True)
                ),
                vol.Optional(CONF_PREFIX, default=opts.get(CONF_PREFIX, self.config_entry.data.get(CONF_PREFIX, DEFAULT_PREFIX))): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
