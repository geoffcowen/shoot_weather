# Shoot Weather

Shooting-day forecast for six grounds, rated green/amber/red, with rota days greyed out. Llandudno (home) is shown alongside for reference; it is rated on the whole 24 hours rather than the shooting hours, and is not ranked against the grounds.

- `index.html` – the page (served by GitHub Pages).
- `forecast.json` – refreshed by the GitHub Action at 07:00, 12:00 and 18:00 UK time. A Cloudflare Worker cron starts each run, checks it worked, retries once and sends a phone alert (ntfy) if it still failed: `cloudflare/shoot-weather-cron.js`. GitHub's own timer is kept in `forecast.yml`, commented out.
- `rota.json` – rota dates only, updated once a day by a Claude scheduled task reading the diary.
- `scripts/update_forecast.py` – the forecast fetch.

- `settings.json` – the standard rating thresholds for everyone (copied from the Claude page's saved settings). Edit this file to change them for all devices.

The Setup screen can still change thresholds on one device (saved in that browser only); "Reset to standard" goes back to `settings.json`.
