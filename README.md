# Fantasy Injury Report

A hosted fantasy-football injury impact report for Sleeper leagues.

## What it measures
- Historical weekly roster exposure: attributes a player-week to the Sleeper roster that held the player that week.
- Confirmed injury absences: Out, IR, PUP and NFI statuses from nflverse injury reports; questionable/doubtful are not counted.
- Injury exposure percentage: confirmed injured player-weeks divided by total roster player-weeks.
- Unique injured-player rate: unique injured players divided by unique players rostered during the analyzed season.
- Expected fantasy points lost: average of up to four prior scoring appearances for each confirmed injured player-week.
- Value above replacement (VOR) lost: expected points minus a weekly positional replacement baseline, floored at zero.
- Starter-caliber games lost: injured player-weeks where expected points exceeded the positional replacement baseline.
- Composite injury burden: equal-weight average of league-relative percentiles for injury exposure, VOR lost, starter-caliber games, and confirmed absences.

## Data sources
- Sleeper public API: league settings/scoring, users, and weekly matchup rosters.
- nflverse: weekly injury reports and weekly player statistics.
- DynastyProcess: Sleeper-to-GSIS player ID crosswalk.

## Deployment
Render web service; Python runtime; build command `python -m compileall .`; start command `python server.py`; health check `/api/health`. Python standard library only.

## Methodology caveats
This is an estimate, not a counterfactual. Expected points are based on up to four prior scoring appearances; early-season absences without prior appearances have no points estimate. The report only attributes players matched by the crosswalk. Unsupported league scoring settings, particularly defense and unusual bonuses, may be incomplete and are surfaced in the report. The replacement baseline uses the next player at each position after the league's explicit positional starter slots; flex-slot allocation is not modeled precisely. A missed player may not have been started and could have been replaced by a bench player. Use the player-level breakdown and scoring notes when interpreting totals.
