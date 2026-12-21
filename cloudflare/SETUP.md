# Cloudflare refresh setup

Do these in order. Merge the pull request that switches off GitHub's timer only after step 4 works,
so the page is never left with no timer at all.

1. **GitHub token.** GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token.
   Name: `shoot-weather-cron`. Expiry: 1 year (put a reminder in the diary).
   Repository access: *Only select repositories* → `shoot_weather`.
   Permissions: **Actions: Read and write** (Metadata: Read is added automatically). Nothing else.
2. **Phone alerts.** Install the free ntfy app and subscribe to a new topic with a long random name
   (anyone who knows the name can read or send to it).
3. **Worker** (fancy-breeze-723f):
   - Settings → Variables and Secrets: add secret `SHOOT_GH_TOKEN` (the token) and secret `SHOOT_NTFY_TOPIC` (the topic name).
   - Add the code in `shoot-weather-cron.js` and call it from the Worker's `scheduled` handler for this cron only (see the comment at the top of the file). The tide jobs stay as they are.
   - Settings → Triggers → Cron Triggers: add `0,10,25 6,7,11,12,17,18 * * *`.
4. **Test.** Check the Worker's logs after the next 07:00, 12:00 or 18:00 UK time: you should see "started forecast refresh" and then "check at +10 min: ok". In the GitHub Actions tab the run shows as *workflow_dispatch*.
   To test the alert, send a message to the topic from the ntfy app or website.

To go back to GitHub's timer: remove the `#` from the schedule lines in `.github/workflows/forecast.yml`, and delete the Worker's cron trigger.
