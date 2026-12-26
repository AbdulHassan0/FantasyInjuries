# Fantasy Injury Report

Hosted fantasy-football injury impact analysis for public Sleeper leagues.

## Product features
- Responsive desktop/mobile report interface.
- League selector when a Sleeper account has multiple leagues.
- Team/manager search and sortable injury metrics.
- Desktop leaderboard and mobile team cards.
- Expandable player-level injury breakdowns.
- CSV export and print-friendly reports.
- Explicit methodology notes and scoring-coverage warnings.
- No Sleeper password or login token requested by this app.

## Metrics
- **Injury burden index:** equal-weight average of league-relative percentile ranks for roster injury exposure, estimated value above replacement lost, starter-caliber injury player-weeks, and confirmed injury player-weeks. This is a comparative index, not a probability or percentage.
- **Roster injury exposure:** confirmed injury player-weeks divided by total roster player-weeks.
- **Unique injured-player rate:** unique players with at least one confirmed injury week divided by unique players rostered.
- **Expected points unavailable:** estimated using up to four prior scoring appearances; not actual lineup points lost.
- **VOR lost:** expected points above an estimated positional replacement baseline. Flex-slot allocation is approximate.
- **Confirmed injury player-weeks:** Out, IR, PUP and NFI statuses while rostered; questionable/doubtful statuses are excluded.

## Data sources and attribution
- Sleeper public API for user, league, roster, scoring and weekly matchup data. API documentation: https://docs.sleeper.com/
- nflverse weekly injuries and player statistics: https://nflverse.com/data.html. The majority of nflverse release data is CC BY 4.0; preserve attribution and check the license for each specific dataset.
- DynastyProcess player ID crosswalk: https://github.com/dynastyprocess/data. The repository includes a GPL-3.0 license; review the license and data-file provenance before redistributing or incorporating the dataset into a commercial offering.

## Commercial-use gate — important
**This deployment is not cleared for commercial operation yet.** Sleeper's official API documentation says its API is free for non-commercial use and directs commercial users to contact api@sleeper.app to discuss licensing. Obtain written permission from Sleeper before charging users, selling access, or operating this as a commercial third-party service. Official documentation: https://docs.sleeper.com/ . The Sleeper terms also contain restrictions on third-party automated access and commercial services. Have counsel review the applicable terms and the specific use case.

nflverse states that most data in its releases is CC BY 4.0 and may be used commercially with attribution, subject to each dataset's specific license and upstream rights. DynastyProcess's repository license and the rights applicable to its generated crosswalk should also be reviewed. This README is not legal advice or a substitute for permission from data providers.

## Technical deployment
Render web service:
- Runtime: Python
- Build: `python -m compileall .`
- Start: `python server.py`
- Health check: `/api/health`
- Python standard library only.

The service caches source CSVs in `.cache`; Render's free service filesystem is ephemeral, so caches can be rebuilt after restarts. The app does not intentionally persist Sleeper usernames or generated reports, but hosting/provider request logs and operational metadata may exist.

## Methodology limitations
This is a retrospective estimate, not a counterfactual lineup replay. The injured player may not have been started, and a bench player may have replaced them. Early-season injuries without prior scoring appearances have no expected-points estimate. Players that cannot be matched through the crosswalk are excluded from player-value calculations. Defensive scoring and unusual custom bonuses may be incomplete. Replacement-level estimates use the league's starter slots and approximate flex allocations, not a full waiver-wire simulation.

## Before a paid public launch
1. Obtain written commercial API permission from Sleeper.
2. Review all third-party data licenses and attribution requirements with counsel.
3. Add a reviewed privacy policy and terms of service for the actual operator and business model.
4. Move to production hosting with durable cache, monitoring, rate limits, abuse controls, backups and an incident process.
5. Run validation against multiple real league formats and compare estimates with actual weekly starting-lineup outcomes.
