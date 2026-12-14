# Acquisition and selection methodology

## Source decisions

Cricsheet publishes match CSV data and People/Names registers under the Open Data Commons Attribution License. The project saved the original IPL CSV2 archive and license before transformation. The archive contains delivery-level innings, batter, bowler, runs, extras, dismissal and fielder fields; accompanying `_info.csv` files provide teams, playing rosters, dates, winners and results.

The requested IPL Schedule Updates site was examined to determine feasibility. Its selector embeds an 809-player index in page JavaScript, points to four profile shards, and opens individual `/players/<slug>/` pages. The shard URLs returned HTTP 403. One profile page was inspected for schema only. The site’s Terms of Services state that content may not be copied, distributed, modified, or made into derivative works without express written permission. Therefore the project did not bulk-extract its profiles or season tables and did not attempt to bypass the 403 responses. `External_Player_Profiles.csv` and `External_Season_Stats.csv` remain empty with headers; `External_Scraping_Log.csv` records this decision.

## Identity resolution

Every source player string is mapped using exact Cricsheet unique names, canonical names, or explicit names-register variants. The crosswalk uses Cricsheet person IDs. No fuzzy merges are performed. The acquired delivery and roster fields yielded 820 distinct source strings mapped to 819 player IDs; unresolved or ambiguous matches are reported in the alias map if they arise.

## Sample eligibility and strata

The recent active pool includes rostered players with an appearance in 2023 or later (357 players). Participation is measured from the official match rosters in the source archive, not inferred from batting or bowling deliveries. Experience bands use the active pool’s empirical match-count quartiles. Selection allocates the 150 places proportionally over observed role-proxy and experience-tier combinations. Within each cell, players are ordered by latest season, match appearances, career runs, then wickets.

Role proxies use actual opportunity fields. Wicketkeeper evidence means at least two recorded stumpings. The all-rounder proxy requires batting balls faced and legal bowling balls both at or above the career-population 75th percentile for positive opportunities. Other players with both types of opportunity are assigned by their larger observed opportunity count. These proxies are not equivalent to official player classifications.

## Delivery-derived parameters

- Batting innings, runs, balls faced, dismissals, not-outs, average, strike rate, boundaries, dots, strike rotation, score thresholds and phase rates are derived from striker and dismissal events.
- Bowling innings, legal balls, bowler-charged runs, credited wickets, average, economy, strike rate, dot percentage and boundary-conceded percentage are derived from the bowler and delivery extras.
- Fielding catches, run-out contributions and stumpings are derived from the source fielder columns and dismissal type.
- Situational phase statistics use the over index. More granular pressure states, pace/spin matchups, batting order, player style, and auction information are unavailable in this archive.

`QA_Validation.csv` records source-to-output reconciliation checks and the exact player sample integrity checks.
