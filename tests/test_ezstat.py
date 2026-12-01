"""Smoke tests: config flow validates the key, sensor changes are forwarded, the send service works. HTTP is mocked."""
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ezstat.const import API_BASE, DOMAIN


async def test_config_flow_ok(hass, aioclient_mock):
    aioclient_mock.get(f"{API_BASE}/api/v1/stats", json={"stats": []})
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.FORM
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_API_KEY: "k" * 32, "prefix": "ha"})
    assert r["type"] is FlowResultType.CREATE_ENTRY


async def test_config_flow_bad_key(hass, aioclient_mock):
    aioclient_mock.get(f"{API_BASE}/api/v1/stats", status=401)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_API_KEY: "bad", "prefix": "ha"})
    assert r["errors"] == {"base": "invalid_auth"}


async def test_forward_and_service(hass, aioclient_mock):
    aioclient_mock.post(f"{API_BASE}/api/v1/stats/ha.sensor.temp/value", json={"status": "ok"})
    aioclient_mock.post(f"{API_BASE}/api/v1/stats/door.opened/count", json={"status": "ok"})
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_API_KEY: "k", "prefix": "ha"}, options={"entities": ["sensor.temp"], "prefix": "ha"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    hass.states.async_set("sensor.temp", "21.5")
    hass.states.async_set("sensor.temp", "unavailable")
    await hass.async_block_till_done()
    await hass.services.async_call(DOMAIN, "send", {"stat": "door.opened", "count": 1}, blocking=True)
    calls = [(str(c[1]), c[2]) for c in aioclient_mock.mock_calls]
    assert (f"{API_BASE}/api/v1/stats/ha.sensor.temp/value", {"value": 21.5}) in calls
    assert (f"{API_BASE}/api/v1/stats/door.opened/count", {"count": 1}) in calls
    assert len(calls) == 2  # "unavailable" is not forwarded
    assert await hass.config_entries.async_unload(entry.entry_id)
