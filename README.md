# EzStat for Home Assistant

Send Home Assistant sensor values to [EzStat](https://ezstat.dev/?ref=home-assistant), a simple hosted metrics service that is drop-in StatHat compatible. EzStat is a hosted service, so there is no database or server to run: you get charts and threshold alerts to Slack or a webhook (Indie plan and up). Start on the hosted free tier ($0, no card, limited free spots) and set up in minutes.

## Install (HACS)
HACS → ⋮ → Custom repositories → `https://github.com/clira-dev/ha-ezstat` (type: Integration) → install **EzStat** → restart Home Assistant.
Manual: copy `custom_components/ezstat` into your `config/custom_components/`.

## Set up
1. Settings → Devices & services → Add integration → **EzStat**. Paste your API key (Free plan: 10 stats, 300k datapoints a month, 30-day retention, no card).
2. Open the integration's **Configure** and pick the sensors to send. Each numeric state change is recorded as a value on `ha.<entity_id>`; change the prefix if you like.
3. Optional action `ezstat.send` (`stat`, then `value` or `count`) for automations, e.g. count every time the garage door opens.

Uses the documented v1 API (`POST https://api.ezstat.dev/api/v1/stats/<name>/value|count`, Bearer key). Non-numeric, `unknown` and `unavailable` states are skipped.
**Budget tip:** a sensor that updates every 10 seconds produces about 260k datapoints a month. Pick slow-changing sensors, or a throttled template sensor, on the Free plan.
