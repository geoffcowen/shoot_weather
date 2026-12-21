# Shoot Weather

Shooting-day forecast for six grounds, rated green/amber/red, with rota days greyed out.

- `index.html` – the page (served by GitHub Pages).
- `forecast.json` – refreshed by the GitHub Action after 07:00 and 18:00 UK time (each run checks whether a refresh is due, so late-starting GitHub runs and Open-Meteo refusals are retried).
- `rota.json` – rota dates only, updated once a day by a Claude scheduled task reading the diary.
- `scripts/update_forecast.py` – the forecast fetch.

- `settings.json` – the standard rating thresholds for everyone (copied from the Claude page's saved settings). Edit this file to change them for all devices.

The Setup screen can still change thresholds on one device (saved in that browser only); "Reset to standard" goes back to `settings.json`.
