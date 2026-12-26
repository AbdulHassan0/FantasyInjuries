# Third-Party Data Rights Review

**Preliminary research only — not a legal clearance.** This inventory reflects the sources currently referenced in server.py and must be rechecked against the exact downloaded release files and upstream terms before commercial launch.

| Source | Current use | Preliminary public terms | Required action |
|---|---|---|---|
| Sleeper API | User lookup, league list, users, rosters, weekly matchups | Official docs state free for non-commercial use and ask commercial users to contact api@sleeper.app | Obtain written commercial license before paid or commercial operation |
| nflverse injuries release | Weekly injury report CSV | nflverse says the majority of its release data is CC BY 4.0, with dataset-specific exceptions | Inspect exact injuries release and upstream attribution for each season |
| nflverse player stats release | Weekly player statistics CSV.GZ | Majority CC BY 4.0; exceptions exist | Inspect exact stats release and upstream attribution for each season |
| DynastyProcess player ID crosswalk | Runtime download of db_playerids.csv | The repository's LICENSE file contains GNU GPL v3 text; this does not, by itself, conclusively establish the license of every data file in the repository | Ask maintainers for the specific CSV's license/provenance or have counsel determine applicable rights; assess whether to replace |

## Important GPL distinction
The DynastyProcess repository's LICENSE file is the GNU GPL v3 text. The license contains a network-use clarification: mere interaction with a user through a computer network, without transfer of a copy, is not itself “conveying” under the GPL definition. That observation is not a conclusion that this particular CSV is necessarily GPL-covered, nor does it resolve database rights, copyright in the data, terms of source websites, or other applicable obligations. The CSV's own provenance and licensing must be confirmed. GPLv3 is not the same license as AGPLv3.

## Runtime source URLs currently present
- Sleeper API: https://api.sleeper.app/v1/
- Injuries: https://github.com/nflverse/nflverse-data/releases/download/injuries/injuries_{season}.csv
- Weekly stats: https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{season}.csv.gz
- Player ID crosswalk: https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv

## Attribution baseline
- Sleeper: identify Sleeper as the source of public league and roster data; comply with any written commercial license and branding requirements.
- nflverse: provide CC BY 4.0 attribution and upstream provider attribution where required by the exact release.
- DynastyProcess: do not assume attribution alone is sufficient; confirm file-level license and obligations.

## Evidence to retain
For each release used in production, retain the source URL, download date, release/tag or commit identifier where available, license text, attribution text, checksum, and review date. Re-review when the source URL, dataset, release, or license changes.
