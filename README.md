# Milford Track cancellation watcher (free)

Every 15 minutes this checks DOC's public Milford Track availability. When Clinton, Mintaro
and Dumpling huts all have at least 2 bunks free on back-to-back nights, your phone gets
an alert. Tap the alert to open DOC bookings, then book it yourself.
It only reads availability. It never logs in, holds or books anything.

Set to: **2 people, start dates from tomorrow to 30 April 2027.**

## Setup (about 10 minutes, no coding)

### 1. Get the alert app on your phone
1. Install **ntfy** from the App Store or Google Play. It's free and needs no account.
2. In the app, tap **+** and subscribe to a topic. Make up a long, hard-to-guess name such as
   `milford-zeyad-7k3q9x`. Anyone who knows the name can read the alerts, so keep it private.

### 2. Put the checker on GitHub (free)
1. Create a free account at github.com, then click **New repository**.
   Name it `milford-watch`, choose **Public**, and create it. Public repositories get
   unlimited free running time. Nothing personal is in the code, because your topic
   name is stored as a hidden secret in step 3.
2. Click **uploading an existing file** and drag in everything from this zip, including the
   `.github` folder. (If your computer hides the `.github` folder, use
   **Add file → Create new file**, type `.github/workflows/watch.yml` as the name and paste
   in that file's contents.)
3. Go to **Settings → Secrets and variables → Actions → New repository secret**.
   Name: `NTFY_TOPIC`. Value: your topic name from step 1. Save.

### 3. Test it
Open the **Actions** tab, click **Milford Track watcher → Run workflow**.
After a minute or two, click the run to see the result. If it says "No new openings",
it's working. If dates are open right now, your phone will buzz.

## Changing the settings
In `.github/workflows/watch.yml`, edit `PEOPLE` or `TO_DATE`. To watch only some dates,
add a line under `env:` like `FROM_DATE: "2027-02-01"`.

## Good to know
- If you'd rather keep the repository private: free accounts get 2,000 minutes a month there,
  and checking every 15 minutes would use more than that. Change the schedule line in
  `watch.yml` to `*/30 * * * *` to stay within the free allowance.
- GitHub sometimes runs scheduled checks a few minutes late, and it pauses schedules after
  60 days with no activity in the repository. Just re-enable it in the Actions tab.
- If a run fails with an error mentioning 403 or "challenge", DOC's firewall is blocking
  GitHub's servers. You can then run it on your own computer instead:
  `NTFY_TOPIC=your-topic python3 milford_watch.py` (needs Python 3, nothing else).
- Openings usually go within minutes, so stay logged in to your DOC account on your phone.
- DOC's availability feed isn't an official API and could change without notice.
