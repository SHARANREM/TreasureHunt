# IPL Player Intelligence — Data Acquisition Build

This build uses the openly licensed Cricsheet IPL CSV2 archive and Cricsheet People/Names registers. It does not reuse copied statistics from IPL Schedule Updates.

## Source coverage

- 295,732 delivery rows from 1,243 matches, 2008–2026 (by match start date)
- 819 resolved player IDs, formed from 820 distinct source-name strings
- Match rosters and result sidecars are included in the original archive
- The original ZIP, CSV extract, README, license, and identity registers are preserved in `Raw_Data/`

## Sample selection

The 150-player sample comes from 357 players with at least one roster appearance in 2023 or later. Experience tiers use the recent-eligible population’s observed match-count quartiles: high (75th percentile and above), medium (50th to below 75th), low (25th to below 50th), and emerging/low appearances (below the 25th percentile). Ties at the quantile cut points are assigned to the higher tier.

Role categories are opportunity proxies from career IPL records. A player with at least two recorded stumpings is labelled “Wicketkeeper evidence (stumping).” Otherwise, the all-rounder proxy requires both batting balls faced and legal bowling balls to reach their respective 75th percentile among players with positive opportunity. Remaining players are assigned a batting- or bowling-role proxy based on their larger opportunity count. The sample is allocated proportionally across observed role × experience groups and ranked within each group by last season, matches, runs, and wickets. It contains 10 all-rounder proxies, 61 batting-role proxies, 72 bowling-role proxies, and 7 wicketkeeper-evidence players. Experience tiers are balanced at 38 high, 37 medium, 38 low, and 37 emerging/low appearances.

These labels do not establish batting order, pace/spin type, finishing role, or keeper status. They describe observed IPL opportunities only.

## Main outputs

- `Selected_150_Players.csv`: selected sample and derived career statistics
- `Player_Master.csv`: identities, teams, seasons, appearances, and role proxies
- `Raw_Player_Profiles.csv`: career aggregates computed from the delivery source
- `Raw_Season_Statistics.csv`: batting and bowling season aggregates
- `Batting_Stats.csv`, `Bowling_Stats.csv`, `Fielding_Stats.csv`, `Wicketkeeping_Stats.csv`, `Situational_Stats.csv`
- `Match_Results.csv`, `Raw_Match_Rosters.csv`, `Raw_Player_Index.csv`, `Player_Alias_Mapping.csv`
- `External_Player_Profiles.csv`, `External_Season_Stats.csv`: headers only; external profile content is not copied
- `Data_Quality_Report.md`, `QA_Validation.csv`, `Scraping_Log.csv`, `Source_Data_Inventory.csv`

## Calculation notes

- Batter runs are runs off the bat. Balls faced exclude wides, including no-balls as balls faced.
- Legal balls bowled exclude wides and no-balls. Bowler runs conceded include runs off the bat plus wides and no-balls, excluding byes, leg-byes, and penalty runs.
- Bowler wickets exclude run-outs and other non-bowler dismissals.
- Fielding contributions are counted only when a fielder is named in the source. A one-fielder run-out is not automatically labelled a direct hit.
- Stumping contributions are recorded as wicketkeeping evidence; the source does not identify all wicketkeepers.
- Phase splits use overs 0–5 (powerplay), 6–14 (middle), and 15+ (death). Pressure and pace/spin metrics remain unavailable.

## Reproduction

Run `python src/build_dataset.py` from this project directory. The script preserves the source archive and regenerates the analysis CSVs.
