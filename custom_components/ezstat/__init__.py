"""EzStat: send Home Assistant sensor values to EzStat (https://ezstat.dev)."""
from __future__ import annotations

import re

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event

from .api import EzStatClient
from .const import CONF_ENTITIES, CONF_PREFIX, DEFAULT_PREFIX, DOMAIN

_INVALID = re.compile(r"[^A-Za-z0-9 ._-]")

SEND_SCHEMA = vol.Schema(
    {
        vol.Required("stat"): vol.All(cv.string, vol.Length(min=1, max=128)),
        vol.Exclusive("value", "kind"): vol.Coerce(float),
        vol.Exclusive("count", "kind"): vol.All(vol.Coerce(int), vol.Range(min=1)),
    }
)


def stat_name(prefix: str, entity_id: str) -> str:
    """ha + sensor.living_room_temp -> ha.sensor.living_room_temp (EzStat allows letters, numbers, space . _ -)."""
    return _INVALID.sub("_", f"{prefix}.{entity_id}" if prefix else entity_id)[:128]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = EzStatClient(async_get_clientsession(hass), entry.data[CONF_API_KEY])
    prefix = entry.options.get(CONF_PREFIX, entry.data.get(CONF_PREFIX, DEFAULT_PREFIX))
    entities: list[str] = entry.options.get(CONF_ENTITIES, [])
    entry.runtime_data = client

    @callback
    def _changed(event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        if new is None or new.state in (STATE_UNKNOWN, STATE_UNAVAILABLE, ""):
            return
        try:
            value = float(new.state)
        except ValueError:
            return  # only numeric states are forwarded
        hass.async_create_task(client.send(stat_name(prefix, new.entity_id), value=value))

    if entities:
        entry.async_on_unload(async_track_state_change_event(hass, entities, _changed))

    async def _send(call: ServiceCall) -> None:
        await client.send(call.data["stat"], value=call.data.get("value"), count=call.data.get("count"))

    if not hass.services.has_service(DOMAIN, "send"):
        hass.services.async_register(DOMAIN, "send", _send, schema=SEND_SCHEMA)

    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if len(hass.config_entries.async_loaded_entries(DOMAIN)) <= 1:
        hass.services.async_remove(DOMAIN, "send")
    return True
