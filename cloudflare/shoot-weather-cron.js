// Shoot Weather refresh, run from a Cloudflare Worker Cron Trigger instead of GitHub's own timer.
//
// Updates are due at 07:00, 12:00 and 18:00 UK time. At each one:
//   +0 min   start the GitHub "Refresh forecast" workflow (forecast.yml, workflow_dispatch)
//   +10 min  check it succeeded and forecast.json was committed; if not, and nothing is still running, start it again
//   +25 min  check again; if there is still no good run, send a phone alert through ntfy
//
// Cron Trigger (UTC; one expression covers both GMT and BST, the code works out UK time):
//   0,10,25 6,7,11,12,17,18 * * *
//
// Worker secrets:
//   SHOOT_GH_TOKEN    GitHub fine-grained token: only geoffcowen/shoot_weather, Actions read and write
//   SHOOT_NTFY_TOPIC  the ntfy topic name the phone app is subscribed to (a long random name)
//
// To add this to an existing Worker, call it from the scheduled handler for this cron only:
//   async scheduled(controller, env, ctx) {
//     if (controller.cron === SHOOT_WEATHER_CRON) { ctx.waitUntil(shootWeatherScheduled(controller, env)); return; }
//     ... existing code ...
//   }

export const SHOOT_WEATHER_CRON = "0,10,25 6,7,11,12,17,18 * * *";

const REPO = "geoffcowen/shoot_weather";
const WORKFLOW = "forecast.yml";
const UK_HOURS = [7, 12, 18];
const PAGE = "https://geoffcowen.github.io/shoot_weather/";

export async function shootWeatherScheduled(controller, env) {
  const now = new Date(controller.scheduledTime);
  const { hour, minute } = ukTime(now);
  if (!UK_HOURS.includes(hour)) return; // the other UTC hour of each pair, for when the clocks change
  const slotStart = new Date(now.getTime() - minute * 60000);
  slotStart.setUTCSeconds(0, 0);
  const label = String(hour).padStart(2, "0") + ":00";

  if (minute < 5) {
    await dispatch(env);
    console.log(`Shoot Weather ${label}: started forecast refresh`);
    return;
  }

  const state = await checkSlot(env, slotStart);
  console.log(`Shoot Weather ${label} check at +${minute} min: ${state}`);
  if (state === "ok") return;

  if (minute < 20) {
    if (state !== "running") await dispatch(env); // retry once
    return;
  }
  await alert(env, `Shoot Weather ${label} update failed`,
    `The forecast refresh did not succeed (${state}), even after a retry. ` +
    `The page still shows the previous forecast. Check the Actions tab: https://github.com/${REPO}/actions`);
}

// "ok" | "running" | "failed" | "not started" | "no new forecast"
async function checkSlot(env, slotStart) {
  const since = new Date(slotStart.getTime() - 60000).toISOString().replace(/\.\d+Z$/, "Z");
  const runs = (await gh(env, `/repos/${REPO}/actions/workflows/${WORKFLOW}/runs?per_page=20&created=${encodeURIComponent(">=" + since)}`)).workflow_runs || [];
  if (!runs.length) return "not started";
  if (runs.some(r => r.status === "completed" && r.conclusion === "success")) {
    const commits = await gh(env, `/repos/${REPO}/commits?path=forecast.json&per_page=1`);
    const last = commits[0] && new Date(commits[0].commit.committer.date);
    return last && last >= slotStart ? "ok" : "no new forecast";
  }
  if (runs.some(r => r.status !== "completed")) return "running";
  return "failed";
}

async function dispatch(env) {
  const res = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST", headers: ghHeaders(env), body: JSON.stringify({ ref: "main" }),
  });
  if (res.status !== 204) console.log(`Shoot Weather: dispatch refused, HTTP ${res.status}: ${await res.text()}`);
}

async function gh(env, path) {
  const res = await fetch("https://api.github.com" + path, { headers: ghHeaders(env) });
  if (!res.ok) throw new Error(`GitHub ${path}: HTTP ${res.status}`);
  return res.json();
}

function ghHeaders(env) {
  return {
    Authorization: `Bearer ${env.SHOOT_GH_TOKEN}`,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "shoot-weather-cron",
    "Content-Type": "application/json",
  };
}

async function alert(env, title, message) {
  if (!env.SHOOT_NTFY_TOPIC) { console.log("Shoot Weather: no SHOOT_NTFY_TOPIC set; alert not sent: " + message); return; }
  await fetch(`https://ntfy.sh/${env.SHOOT_NTFY_TOPIC}`, {
    method: "POST", body: message,
    headers: { Title: title, Priority: "high", Tags: "warning", Click: PAGE },
  });
}

function ukTime(d) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/London", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(d).map(p => [p.type, p.value]));
  return { hour: +parts.hour, minute: +parts.minute };
}
