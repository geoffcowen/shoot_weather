"""Checks the hours in forecast.json stay in UK time when the clocks change. Run: python3 tests/test_clock_change.py

Runs update_forecast.py with a pretend date and a pretend Open-Meteo that behaves like the real one: every time in a
reply uses the UTC offset in force at the moment of asking, even for days after a clock change.
Each hour's "temperature" is a code for its true UTC hour, so a mislabelled hour shows up.
"""
import contextlib, datetime as dt, io, json, os, runpy, sys, tempfile, unittest, urllib.parse
from unittest import mock
from zoneinfo import ZoneInfo

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "update_forecast.py")
UK, UTC = ZoneInfo("Europe/London"), dt.timezone.utc
KEYS = ["temperature_2m", "apparent_temperature", "precipitation", "precipitation_probability", "wind_speed_10m", "wind_gusts_10m"]
code = lambda t: int(t.timestamp() // 3600)


def run_at(now):
    class FakeDatetime(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    def open_meteo(req, timeout=None):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(req.full_url).query)
        zone = ZoneInfo(q["timezone"][0])
        fixed = dt.timezone(now.astimezone(zone).utcoffset())
        start = now.astimezone(fixed).replace(hour=0, minute=0, second=0, microsecond=0)
        past = int(q.get("past_days", ["0"])[0])
        hours = [start + dt.timedelta(hours=i) for i in range(-24 * past, 24 * int(q["forecast_days"][0]))]
        loc = {"hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in hours], **{k: [code(t) for t in hours] for k in KEYS}}}
        return io.BytesIO(json.dumps([loc] * 7).encode())

    old = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            with mock.patch("datetime.datetime", FakeDatetime), mock.patch("urllib.request.urlopen", open_meteo), \
                    mock.patch.object(sys, "argv", ["update_forecast.py", "--force"]), contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(SCRIPT)
            with open("forecast.json") as f:
                return json.load(f)
        finally:
            os.chdir(old)


class ClockChange(unittest.TestCase):
    def check(self, first_day, days):
        for d in range(days):
            for hour, minute in [(0, 30), (7, 0), (12, 0), (18, 0), (23, 30)]:
                now = dt.datetime.combine(first_day + dt.timedelta(days=d), dt.time(hour, minute), UK).astimezone(UTC)
                with self.subTest(update=now.astimezone(UK).isoformat()):
                    locations = run_at(now)["locations"]
                    got = locations[0]["hourly"]
                    today = now.astimezone(UK).date()
                    want = [dt.datetime.combine(today + dt.timedelta(days=i), dt.time(h), UK) for i in range(7) for h in range(6, 22)]
                    self.assertEqual(got["time"], [t.strftime("%Y-%m-%dT%H:%M") for t in want])
                    self.assertEqual(got["temperature_2m"], [code(t.astimezone(UTC)) for t in want])
                    # Llandudno: every hour from midnight today to midnight a week on (23 or 25 hours on a change day)
                    got = locations[6]["hourly"]
                    start, end = (dt.datetime.combine(today + dt.timedelta(days=n), dt.time(0), UK).astimezone(UTC) for n in (0, 7))
                    want = [start + dt.timedelta(hours=i) for i in range((end - start) // dt.timedelta(hours=1))]
                    self.assertEqual(got["time"], [t.astimezone(UK).strftime("%Y-%m-%dT%H:%M") for t in want])
                    self.assertEqual(got["temperature_2m"], [code(t) for t in want])

    def test_spring_forward(self):  # Sunday 28 March 2027
        self.check(dt.date(2027, 3, 20), 11)

    def test_autumn_back(self):  # Sunday 31 October 2027
        self.check(dt.date(2027, 10, 23), 11)


if __name__ == "__main__":
    unittest.main()
