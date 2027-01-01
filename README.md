# mt-rank

Tony's Merge Tactics standing, as a page he can open on his phone:
https://arenacare-bella.github.io/mt-rank/

- `data.json` is refreshed every ~10 minutes by the GitHub Actions workflow in
  `.github/workflows/rank.yml`, which reads his public MergeLadder player page.
- `index.html` is a static page that renders that file (Arabic, mobile first).
- The world-rank number is an estimate: MergeLadder publishes his percentile
  ("top 0.08% of N tracked players"), not an ordinal. The in-game leaderboard
  only shows a position from Diamond (3,000 Starsteel) up.

If MergeLadder changes its markup, `scripts/fetch.py` is the one thing to fix.
