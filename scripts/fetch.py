#!/usr/bin/env python3
"""Fetch Tony's Merge Tactics standing from MergeLadder and write data.json."""
import json, re, sys, urllib.request, datetime

TAG = "9PJG8P9Y2"
SRC = f"https://mergeladder.com/player/{TAG}"
OUT = "data.json"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
DIAMOND = 3000


def fetch():
    req = urllib.request.Request(SRC, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def parse(html):
    h = html.replace('\\"', '"')
    d = {"tag": TAG}
    m = re.search(r'"viewed":\{"tag":"[^"]*","name":"([^"]*)","trophies":(\d+),"rank":(null|\d+),"todayChange":(-?\d+)\}', h)
    if not m:
        raise SystemExit("could not find the player block")
    d["name"] = m.group(1)
    d["trophies"] = int(m.group(2))
    d["officialRank"] = None if m.group(3) == "null" else int(m.group(3))
    d["todayChange"] = int(m.group(4))

    m = re.search(r'"children":\["Top ","([\d.]+)","%"\]', h)
    if m:
        d["topPercent"] = float(m.group(1))
    m = re.search(r'"([\d,]+)"," tracked players', h)
    if m:
        d["trackedPlayers"] = int(m.group(1).replace(",", ""))
    m = re.search(r"leagues/([a-z0-9-]+)\.webp", h)
    if m:
        d["leagueSlug"] = m.group(1)
    m = re.search(r'"Updated ",(\d+)," min ago"', h)
    if m:
        d["sourceUpdatedMinAgo"] = int(m.group(1))
    m = re.search(r"Season (\d+):", h)
    if m:
        d["season"] = int(m.group(1))

    if d.get("topPercent") is not None and d.get("trackedPlayers"):
        pct, n = d["topPercent"], d["trackedPlayers"]
        txt = ("%f" % pct).rstrip("0")
        decimals = len(txt.split(".")[1]) if "." in txt else 0
        step = 0.5 * (10 ** -decimals)
        d["rankEstimate"] = max(1, round(pct / 100 * n))
        lo = max(1, round((pct - step) / 100 * n))
        hi = max(1, round((pct + step) / 100 * n))
        d["rankRange"] = [min(lo, hi), max(lo, hi)]
    d["toDiamond"] = max(0, DIAMOND - d["trophies"])
    return d


HEARTBEAT_MIN = 90
MIN_GAP_MIN = 8
KEYS = ("trophies", "topPercent", "trackedPlayers", "todayChange", "leagueSlug")


def main():
    try:
        data = parse(fetch())
    except Exception as e:  # keep the last good file
        print(f"fetch failed: {e}", file=sys.stderr)
        sys.exit(1)

    now = datetime.datetime.now(datetime.timezone.utc)
    old = None
    try:
        with open(OUT) as f:
            old = json.load(f)
    except Exception:
        pass

    if old and old.get("checkedAt"):
        try:
            age = now - datetime.datetime.fromisoformat(old["checkedAt"])
            if age < datetime.timedelta(minutes=MIN_GAP_MIN):
                print("checked recently, skipping")
                return
        except Exception:
            pass

    changed = old is None or any(old.get(k) != data.get(k) for k in KEYS)
    data["checkedAt"] = now.isoformat(timespec="seconds")
    data["changedAt"] = now.isoformat(timespec="seconds") if changed else old.get("changedAt", now.isoformat(timespec="seconds"))

    fresh_enough = False
    if old and not changed:
        try:
            age = now - datetime.datetime.fromisoformat(old["checkedAt"])
            fresh_enough = age < datetime.timedelta(minutes=HEARTBEAT_MIN)
        except Exception:
            fresh_enough = False

    if fresh_enough:
        print("no change, nothing to write")
        return

    with open(OUT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
