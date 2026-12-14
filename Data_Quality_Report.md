# Data quality and acquisition report

## Acquired source

- Cricsheet IPL CSV2 archive: 295,732 deliveries, 1,243 matches, 2008–2026 by match date, 820 distinct source-name strings, resolved to 819 player IDs.
- The 150-player sample draws from 357 players with at least one roster appearance since 2023.
- Original archive, delivery CSV, README, and ODC-By license are preserved under `Raw_Data/`.

## Validation checks

- 11 of 11 checks passed. Failed checks: none. Full actual/expected values are in `QA_Validation.csv`.
- Delivery rows: 295,732; unique matches: 1,243; exact duplicate delivery rows: 0.
- Identity resolutions not exact/unique: 0. Ambiguous or unmatched names are not fuzzy-merged.
- Season years use match dates to normalize split-year labels.
- Batter balls exclude wides; legal bowling balls exclude wides and no-balls. Bowler runs charged as batter runs plus wides and no-balls; byes, leg-byes and penalties are not charged.
- Bowler wickets include caught, caught and bowled, bowled, LBW, stumped, hit wicket and hit the ball twice; run-outs, retired hurt/out and obstructing the field are excluded.
- Fielding is attributed only where Cricsheet lists a fielder. Direct-hit run-outs cannot be verified. Wicketkeeping rows report stumpings only; keeper identity is not otherwise known.

## Source and feature limits

- Website profile scraping was not performed: its terms prohibit copying, distributing, modifying, or creating derivatives of site content without express written permission. Four profile shard URLs in the index returned HTTP 403; no workaround was attempted. `External_Player_Profiles.csv` and `External_Season_Stats.csv` are empty schema files.
- Cricsheet supports delivery-derived batting, bowling, phase, fielding, and match-result features. It does not identify bowling style, batter handedness, overseas status, verified player roles, injuries, auction price, or score-state pressure features.
- Role labels and the selected sample categories are opportunity-based proxies; they do not identify batting order, pace/spin specialization, finisher role, or confirmed wicketkeeper status. The sample is not a full auction availability list.
