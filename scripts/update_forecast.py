#!/usr/bin/env python3
"""Fetch the 7-day forecast for the six grounds and Llandudno (home) from Open-Meteo and write forecast.json.

Usage:
  update_forecast.py --force                 always fetch
  update_forecast.py --uk-hours 7,18         only fetch if the current UK hour is one of these
  update_forecast.py --if-stale 13           only fetch if forecast.json is older than 13 hours (retry run)
  update_forecast.py --due 7,18              only fetch if forecast.json is older than the latest of these UK
                                             times that has passed (copes with GitHub starting runs late)
Exit code 1 if a fetch was needed but failed (the old forecast.json is kept untouched).
"""
import argparse, json, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# Ask for GMT and work out UK time here. Asked for UK time, Open-Meteo uses today's clock for the whole week, so in the
# week before the clocks change the days after the change come back an hour out. Yesterday plus eight GMT days
# always cover seven whole UK days (in summer, UK midnight falls in the GMT day before).
UK = ZoneInfo("Europe/London")
DAYS = 7
URL = ("https://api.open-meteo.com/v1/forecast?latitude=53.205,53.067,53.295,52.855,53.500,52.905,53.324"
       "&longitude=-3.015,-2.520,-2.725,-2.580,-2.385,-1.805,-3.827"
       "&hourly=temperature_2m,apparent_temperature,precipitation,precipitation_probability,wind_speed_10m,wind_gusts_10m"
       "&wind_speed_unit=mph&timezone=GMT&past_days=1&forecast_days=8")
LOCATION_COUNT = 7  # same order as LOCATIONS in index.html
WHOLE_DAY = {6}     # Llandudno: keep all 24 hours; the grounds only need 06:00 to 21:00
KEYS = ["temperature_2m", "apparent_temperature", "precipitation", "precipitation_probability", "wind_speed_10m", "wind_gusts_10m"]
OUT = "forecast.json"

ap = argparse.ArgumentParser()
ap.add_argument("--force", action="store_true")
ap.add_argument("--uk-hours")
ap.add_argument("--if-stale", type=float)
ap.add_argument("--due")
a = ap.parse_args()

now = datetime.now(timezone.utc)
if not a.force:
    if a.uk_hours:
        hrs = {int(x) for x in a.uk_hours.split(",")}
        if now.astimezone(UK).hour not in hrs:
            print("Not a scheduled UK hour; nothing to do."); sys.exit(0)
    if a.if_stale is not None:
        try:
            old = datetime.fromisoformat(json.load(open(OUT))["updated"].replace("Z", "+00:00"))
            age = (now - old).total_seconds() / 3600
            if age < a.if_stale:
                print(f"Forecast is only {age:.1f} h old; nothing to do."); sys.exit(0)
        except Exception:
            pass  # missing or unreadable: fetch
    if a.due:
        local = now.astimezone(UK)
        hrs = sorted({int(x) for x in a.due.split(",")})
        slots = [local.replace(hour=h, minute=0, second=0, microsecond=0) - timedelta(days=d) for d in (0, 1) for h in hrs]
        last_slot = max(t for t in slots if t <= local)
        try:
            old = datetime.fromisoformat(json.load(open(OUT))["updated"].replace("Z", "+00:00"))
            if old >= last_slot:
                print(f"Forecast already updated since {last_slot:%a %H:%M} UK; nothing to do."); sys.exit(0)
        except (OSError, ValueError, KeyError):
            pass  # missing or unreadable: fetch

def fetch():
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(URL, headers={"User-Agent": "shoot-weather-page/1.0 (github.com/geoffcowen/shoot_weather)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            if not (isinstance(data, list) and len(data) == LOCATION_COUNT):
                raise ValueError(f"unexpected reply (not {LOCATION_COUNT} locations)")
            return data
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 429:
                break   # daily limit: retrying now will not help; a later run will retry
        except Exception as e:
            last = str(e)
        time.sleep(20)
    raise SystemExit(f"Forecast fetch failed: {last}")

data = fetch()
r1 = lambda v: None if v is None else round(v, 1)
first = now.astimezone(UK).date()
last = first + timedelta(days=DAYS - 1)
locs = []
for n_loc, loc in enumerate(data):
    h = loc["hourly"]
    times = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc).astimezone(UK) for t in h["time"]]
    idx = [i for i, t in enumerate(times) if (n_loc in WHOLE_DAY or 6 <= t.hour <= 21) and first <= t.date() <= last]
    locs.append({"hourly": {"time": [times[i].strftime("%Y-%m-%dT%H:%M") for i in idx], **{k: [r1(h[k][i]) for i in idx] for k in KEYS}}})
n = [len(l["hourly"]["time"]) for l in locs]
want = [DAYS * 24 if i in WHOLE_DAY else DAYS * 16 for i in range(LOCATION_COUNT)]
if any(abs(got - w) > (i in WHOLE_DAY) for i, (got, w) in enumerate(zip(n, want))):   # a clock change moves a whole day by an hour
    print(f"warning: expected {want} hours per location, got {n}", file=sys.stderr)
out = {"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "locations": locs}
with open(OUT, "w") as f:
    json.dump(out, f, separators=(",", ":"))
print("Wrote", OUT, "hours per location:", n)
