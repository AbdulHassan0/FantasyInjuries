# Fantasy Injury Report

Hosted Python application for comparing fantasy-football team injury burden using Sleeper league data and nflverse injury/player statistics.

## Deploy on Render
- Runtime: Python
- Build command: `python -m compileall .`
- Start command: `python server.py`
- Health check: `/api/health`
- No third-party Python packages required.

## Data
- Sleeper public API: users, leagues, rosters, matchups.
- nflverse injury reports and weekly player stats.
- DynastyProcess player-ID crosswalk.

## Notes
The report counts confirmed Out/IR/PUP/NFI statuses. Player matching and injury reporting are not perfect; unmatched player IDs are excluded. Points unavailable is a historical proxy and not a guaranteed counterfactual. Scores are league-relative. Public Sleeper league access is required.
