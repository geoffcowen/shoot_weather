# Shoot Weather

Shooting-day forecast for six grounds, rated green/amber/red, with rota days greyed out.

- `index.html` – the page (served by GitHub Pages).
- `forecast.json` – refreshed by the GitHub Action at 07:00 and 18:00 UK time, with retries if Open-Meteo refuses (daily limit).
- `rota.json` – rota dates only, updated once a day by a Claude scheduled task reading the diary.
- `scripts/update_forecast.py` – the forecast fetch.

Rating thresholds are changed on the page's Setup screen and are saved per device (browser).
