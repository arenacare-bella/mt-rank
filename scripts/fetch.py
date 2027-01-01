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
    m = re.search(r"Merge Tactics Season (\d+)", h)
    if m:
        d["season"] = int(m.group(1))

    if d.get("topPercent") is not None and d.get("trackedPlayers"):
        pct, n = d["topPercent"], d["trackedPlayers"]
        d["rankEstimate"] = max(1, round(pct / 100 * n))
        lo = max(1, round((pct - 0.005) / 100 * n))
        hi = max(1, round((pct + 0.005) / 100 * n))
        d["rankRange"] = [min(lo, hi), max(lo, hi)]
    d["toDiamond"] = max(0, DIAMOND - d["trophies"])
    d["fetchedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    return d


def main():
    try:
        data = parse(fetch())
    except Exception as e:  # keep the last good file
        print(f"fetch failed: {e}", file=sys.stderr)
        sys.exit(1)
    old = None
    try:
        with open(OUT) as f:
            old = json.load(f)
    except Exception:
        pass
    if old and all(old.get(k) == data.get(k) for k in ("trophies", "topPercent", "trackedPlayers", "todayChange")):
        data["fetchedAt"] = old.get("fetchedAt", data["fetchedAt"])
    with open(OUT, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
