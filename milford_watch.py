#!/usr/bin/env python3
"""
Milford Track cancellation watcher.

Checks DOC's public Great Walk availability for the Milford Track and sends a
phone notification (via the free ntfy app) when a full 3-night trip
(Clinton -> Mintaro -> Dumpling huts on back-to-back nights) has enough bunks
for your group. Read-only: it never logs in, holds or books anything.

Settings come from environment variables (all optional):
  NTFY_TOPIC   your private ntfy topic name (required to get phone alerts)
  PEOPLE       group size, default 2
  FROM_DATE    first start date to watch, YYYY-MM-DD (default: tomorrow)
  TO_DATE      last start date to watch, YYYY-MM-DD (default: 2027-04-30)
  STATE_FILE   where to remember what was already alerted (default: state.json)
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

API = "https://prod-nz-rdr.recreation-management.tylerapp.com/nzrdr/rdr/"
BOOK_URL = "https://bookings.doc.govt.nz/Web/"
HUTS = ["clinton", "mintaro", "dumpling"]  # night 1, 2, 3
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://bookings.doc.govt.nz",
    "Referer": BOOK_URL,
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
}

NZ = dt.timezone(dt.timedelta(hours=13))
PEOPLE = int(os.environ.get("PEOPLE", "2"))
TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
STATE_FILE = os.environ.get("STATE_FILE", "state.json")
today_nz = dt.datetime.now(NZ).date()
FROM = dt.date.fromisoformat(os.environ.get("FROM_DATE") or (today_nz + dt.timedelta(days=1)).isoformat())
TO = dt.date.fromisoformat(os.environ.get("TO_DATE") or "2027-04-30")


def call(path, body=None):
    data = None
    headers = dict(HEADERS)
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, headers=headers,
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def find_milford():
    places = call("search/getgreatwalkplaces/false/isCashier").get("GWPlaceData") or []
    for p in places:
        if "milford" in str(p.get("Name", "")).lower():
            return p
    sys.exit("Couldn't find the Milford Track in DOC's Great Walk list.")


def pick(options, key, want):
    for o in options or []:
        if want in str(o.get(key, "")).lower():
            return o
    return (options or [None])[0]


def notify(title, message):
    print(f"ALERT: {title}\n{message}")
    if not TOPIC:
        return
    req = urllib.request.Request(
        "https://ntfy.sh/" + TOPIC,
        data=message.encode(),
        headers={"Title": title, "Priority": "urgent", "Tags": "mountain",
                 "Click": BOOK_URL},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=20)


def main():
    place = find_milford()
    meta = call(f"search/getgreatwalksearchdata/placeId/{place['PlaceId']}")
    accom = pick(meta.get("GWAccomodationData"), "AccomodationName", "hut")
    direction = pick(meta.get("GWPlaceDirection"), "PlaceDirectionName", "")

    # Collect bunks available per hut per night across the whole window.
    avail = {h: {} for h in HUTS}
    cursor = FROM
    last_night = TO + dt.timedelta(days=2)
    while cursor <= last_night:
        body = {
            "accomodation": (accom or {}).get("AccomodationName", "Hut"),
            "placeId": place["PlaceId"],
            "customerClassificationId": 0,
            "arrivalDate": cursor.isoformat(),
            "startDate": cursor.isoformat(),
            "nights": 3,
        }
        if direction and meta.get("IsDirectionVisible"):
            body["direction"] = direction.get("PlaceDirectionId")
        grid = call("search/greatwalkplacefacility", body)
        newest = cursor
        for fac in grid.get("GreatWalkFacilityData") or []:
            name = str(fac.get("FacilityName", "")).lower()
            hut = next((h for h in HUTS if h in name), None)
            for d in fac.get("GreatWalkFacilityDateData") or []:
                day = dt.date.fromisoformat(str(d.get("ArrivalDate"))[:10])
                newest = max(newest, day)
                if hut:
                    free = d.get("TotalAvailable") or 0
                    ok = d.get("IsAvailable") in (True, 1, "true", "True")
                    avail[hut][day] = int(free) if ok else 0
        # Move on past the last date this grid covered (at least one day).
        cursor = max(newest, cursor) + dt.timedelta(days=1)
        time.sleep(2)  # be gentle with DOC's servers

    # A start date works if all three huts have room on consecutive nights.
    found = []
    d = FROM
    while d <= TO:
        bunks = [avail[h].get(d + dt.timedelta(days=i), 0) for i, h in enumerate(HUTS)]
        if min(bunks) >= PEOPLE:
            found.append((d, min(bunks)))
        d += dt.timedelta(days=1)

    try:
        with open(STATE_FILE) as f:
            already = set(json.load(f))
    except (OSError, ValueError):
        already = set()

    current = {d.isoformat() for d, _ in found}
    new = [(d, n) for d, n in found if d.isoformat() not in already]
    if new:
        lines = [f"{d.strftime('%a %d %b %Y')}: {n} bunks free on all 3 nights" for d, n in new]
        notify(f"Milford Track: {len(new)} start date(s) open for {PEOPLE}!",
               "\n".join(lines) + "\nTap to open DOC bookings - be quick!")
    else:
        print(f"No new openings for {PEOPLE} people between {FROM} and {TO}. "
              f"({len(found)} still open from earlier alerts.)")

    # Remember what's open now, so a date that closes and reopens alerts again.
    with open(STATE_FILE, "w") as f:
        json.dump(sorted(current), f)


if __name__ == "__main__":
    main()
