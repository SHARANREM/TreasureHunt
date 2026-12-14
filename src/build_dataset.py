from __future__ import annotations
import csv, hashlib, io, json, re, time, zipfile
import warnings
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin
import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'Raw_Data'
ZIP = RAW / 'cricsheet_ipl_male_csv2.zip'
CRIC_BASE = 'https://cricsheet.org'
SITE = 'https://iplscheduleupdates.com'
STAMP = pd.Timestamp.now(tz='Asia/Kolkata').date().isoformat()
warnings.filterwarnings('ignore', category=FutureWarning)


def save_new(path: Path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(content)


def make_identity_maps(people: pd.DataFrame, variants: pd.DataFrame):
    unique_map, name_map = {}, defaultdict(set)
    for _, row in people.iterrows():
        pid = str(row['identifier'])
        if pd.notna(row.get('unique_name')):
            unique_map[str(row['unique_name'])] = pid
        if pd.notna(row.get('name')):
            name_map[str(row['name'])].add(pid)
    for _, row in variants.iterrows():
        if pd.notna(row.get('name')):
            name_map[str(row['name'])].add(str(row['identifier']))
    return unique_map, name_map


def player_id(name, unique_map, name_map):
    name = str(name).strip()
    if name in unique_map:
        return unique_map[name], 'exact_unique_name'
    ids = name_map.get(name, set())
    if len(ids) == 1:
        return next(iter(ids)), 'exact_name_or_registered_alias'
    token = hashlib.sha1(name.casefold().encode('utf-8')).hexdigest()[:12]
    return f'UNRESOLVED_{token}', 'ambiguous_register_match' if len(ids) > 1 else 'unmatched_register'


def str_join(values):
    def clean(v):
        if isinstance(v, float) and v.is_integer(): return str(int(v))
        return str(v)
    return '|'.join(sorted({clean(v) for v in values if pd.notna(v) and str(v).strip()}))


def parse_info_file(raw: bytes):
    info, roster = defaultdict(list), []
    for row in csv.reader(io.StringIO(raw.decode('utf-8-sig', errors='replace'))):
        if not row:
            continue
        if row[0] == 'info' and len(row) >= 3:
            key = row[1]
            val = ','.join(row[2:])
            info[key].append(val)
            if key == 'player' and len(row) >= 4:
                roster.append((row[2], row[3]))
    return info, roster


def safe_int(x):
    return int(x) if pd.notna(x) else 0


def main():
    # Cricsheet attribution data: save original source files as received.
    if not ZIP.exists():
        response = requests.get(f'{CRIC_BASE}/downloads/ipl_male_csv2.zip', timeout=120)
        response.raise_for_status()
        save_new(ZIP, response.content)
    with zipfile.ZipFile(ZIP) as zf:
        for member, target in [('all_matches.csv', RAW / 'cricsheet_all_matches.csv'),
                               ('LICENSE.txt', RAW / 'CRICSHEET_LICENSE.txt'),
                               ('README.txt', RAW / 'CRICSHEET_README.txt')]:
            if not target.exists() and member in zf.namelist():
                save_new(target, zf.read(member))
        delivery = pd.read_csv(zf.open('all_matches.csv'), low_memory=False)
        infos = []
        rosters = []
        for member in zf.namelist():
            if member.endswith('_info.csv'):
                info, roster = parse_info_file(zf.read(member))
                match_id = info.get('match_id', [member.split('_')[0]])[0]
                season = info.get('season', [''])[0]
                infos.append({
                    'Match_ID': match_id, 'Season': season,
                    'Date': info.get('date', [''])[0], 'Venue': info.get('venue', [''])[0],
                    'City': info.get('city', [''])[0], 'Team_1': info.get('team', ['',''])[0],
                    'Team_2': info.get('team', ['','',''])[1] if len(info.get('team', [])) > 1 else '',
                    'Winner': info.get('winner', [''])[0], 'Result_Type': 'runs' if info.get('winner_runs') else ('wickets' if info.get('winner_wickets') else 'unknown'),
                    'Result_Margin': info.get('winner_runs', info.get('winner_wickets', ['']))[0],
                    'Player_of_Match': info.get('player_of_match', [''])[0],
                })
                for team, pname in roster:
                    rosters.append({'Match_ID': match_id, 'Season': season, 'Team': team, 'Player_Name': pname})

    # Download Cricsheet's open, attributed People Register and variant-name register.
    for name in ('people.csv', 'names.csv'):
        path = RAW / f'cricsheet_{name}'
        if not path.exists():
            response = requests.get(f'{CRIC_BASE}/register/{name}', timeout=90)
            response.raise_for_status()
            save_new(path, response.content)
    people = pd.read_csv(RAW / 'cricsheet_people.csv', dtype=str).fillna('')
    variants = pd.read_csv(RAW / 'cricsheet_names.csv', dtype=str).fillna('')
    unique_map, name_map = make_identity_maps(people, variants)

    # Normalize dates and basic event fields.
    d = delivery.copy()
    d['match_id'] = d['match_id'].astype(str)
    d['season_year'] = pd.to_datetime(d['start_date'], errors='coerce').dt.year
    d['innings'] = pd.to_numeric(d['innings'], errors='coerce').fillna(0).astype(int)
    for c in ['runs_off_bat','extras','wides','noballs','byes','legbyes','penalty','ball']:
        if c in d: d[c] = pd.to_numeric(d[c], errors='coerce').fillna(0)
    d['is_wide'] = d['wides'].gt(0)
    d['is_no_ball'] = d['noballs'].gt(0)
    d['legal_ball'] = ~(d['is_wide'] | d['is_no_ball'])
    d['batter_faced_ball'] = ~d['is_wide']
    d['bowler_runs'] = d['runs_off_bat'] + d['wides'] + d['noballs']
    d['over_no'] = d['ball'].astype(float).floordiv(1).astype(int)
    d['phase'] = pd.cut(d['over_no'], bins=[-1,5,14,99], labels=['Powerplay','Middle','Death']).astype(str)

    # Resolve only exact Cricsheet register names/aliases; ambiguous names remain separate.
    raw_names = set()
    for c in ['striker','non_striker','bowler','player_dismissed','fielder_1','fielder_2','fielder_3']:
        raw_names.update(d[c].dropna().astype(str))
    roster_names = {r['Player_Name'] for r in rosters}
    raw_names |= roster_names
    resolution = {n: player_id(n, unique_map, name_map) for n in raw_names if n and n != 'nan'}
    def pid(name):
        if pd.isna(name) or not str(name).strip(): return ''
        return resolution[str(name)][0]

    # Build core player-event tables from deliveries.
    x = d.copy()
    x['batter_id'] = x['striker'].map(pid)
    x['non_striker_id'] = x['non_striker'].map(pid)
    x['bowler_id'] = x['bowler'].map(pid)
    x['dismissed_id'] = x['player_dismissed'].map(pid)
    for i in (1,2,3): x[f'fielder_{i}_id'] = x[f'fielder_{i}'].map(pid)
    # Vectorized innings participation and batter-facing events.
    keys=['match_id','innings','season_year']
    appearances=pd.concat([
        x[keys+['batter_id']].rename(columns={'batter_id':'Player_ID'}),
        x[keys+['non_striker_id']].rename(columns={'non_striker_id':'Player_ID'})
    ],ignore_index=True).drop_duplicates().query("Player_ID != ''")
    bat=x.groupby(['match_id','innings','season_year','batter_id'],dropna=False).agg(
        Runs=('runs_off_bat','sum'), Balls_Faced=('batter_faced_ball','sum'),
        Fours=('runs_off_bat',lambda s:int((s.eq(4)&~x.loc[s.index,'non_boundary'].fillna(False).astype(bool)).sum())),
        Sixes=('runs_off_bat',lambda s:int((s.eq(6)&~x.loc[s.index,'non_boundary'].fillna(False).astype(bool)).sum())),
        Dot_Balls=('runs_off_bat',lambda s:int((s.eq(0)&x.loc[s.index,'batter_faced_ball']).sum())),
        Rotation_Runs_Deliveries=('runs_off_bat',lambda s:int(s.isin([1,2,3]).sum())),
        Team=('batting_team','first')).reset_index().rename(columns={'batter_id':'Player_ID'})
    bat['Boundary_Deliveries']=bat.Fours+bat.Sixes
    dismissed=x[x.dismissed_id.ne('')&~x.wicket_type.eq('retired hurt')].groupby(
        ['match_id','innings','dismissed_id'],dropna=False).size().rename('Dismissals').reset_index().rename(columns={'dismissed_id':'Player_ID'})
    bi=appearances.merge(bat,on=['match_id','innings','season_year','Player_ID'],how='left').merge(
        dismissed,on=['match_id','innings','Player_ID'],how='left')
    bi=bi.rename(columns={'match_id':'Match_ID','season_year':'Season','innings':'Innings'}).fillna(
        {'Runs':0,'Balls_Faced':0,'Fours':0,'Sixes':0,'Boundary_Deliveries':0,'Dot_Balls':0,'Rotation_Runs_Deliveries':0,'Dismissals':0})

    credited = {'bowled','caught','caught and bowled','lbw','stumped','hit wicket','hit the ball twice'}
    x['credited_wicket']=(x.wicket_type.isin(credited)&x.dismissed_id.ne('')).astype(int)
    x['total_runs_calc']=x.runs_off_bat+x.extras
    wi=x.groupby(['match_id','innings','season_year','bowler_id'],dropna=False).agg(
        Legal_Balls=('legal_ball','sum'),Bowler_Runs_Conceded=('bowler_runs','sum'),Wickets=('credited_wicket','sum'),
        Dot_Balls=('total_runs_calc',lambda s:int(s.eq(0).sum())),
        Boundary_Deliveries_Conceded=('runs_off_bat',lambda s:int((s.isin([4,6])&~x.loc[s.index,'non_boundary'].fillna(False).astype(bool)).sum())),
        Team=('bowling_team','first')).reset_index().rename(columns={'bowler_id':'Player_ID','match_id':'Match_ID','season_year':'Season','innings':'Innings'})

    # Fielding contributions; stumping evidence is reported separately, not assumed as keeper role.
    field_cols=[]
    for i in (1,2,3):
        field_cols.append(x[['match_id','season_year','wicket_type',f'fielder_{i}',f'fielder_{i}_id']].rename(columns={f'fielder_{i}':'Player_Name_Source',f'fielder_{i}_id':'Player_ID'}))
    fi=pd.concat(field_cols,ignore_index=True).dropna(subset=['Player_Name_Source'])
    fi=fi[fi.Player_ID.ne('')].drop_duplicates(['match_id','season_year','wicket_type','Player_ID'])
    fi['Catch']=fi.wicket_type.isin(['caught','caught and bowled']).astype(int)
    fi['Run_Out']=fi.wicket_type.eq('run out').astype(int)
    fi['Stumping']=fi.wicket_type.eq('stumped').astype(int)
    fi['Other_Fielding_Dismissal']=~fi.wicket_type.isin(['caught','caught and bowled','run out','stumped'])
    fi['Other_Fielding_Dismissal']=fi.Other_Fielding_Dismissal.astype(int)
    fi=fi.rename(columns={'match_id':'Match_ID','season_year':'Season'})

    # Match appearances come from official roster files in the Cricsheet archive.
    roster_df=pd.DataFrame(rosters)
    if len(roster_df):
        roster_df['Player_ID']=roster_df.Player_Name.map(pid)
        roster_df['Season_Year']=pd.to_numeric(roster_df.Season.astype(str).str.extract(r'(\d{4})')[0],errors='coerce')
        # The match date is the reliable season year for split-season labels.
        match_year={str(r['Match_ID']):pd.to_datetime(r['Date'].replace('/','-'),errors='coerce').year for r in infos}
        roster_df['Season_Year']=roster_df.Match_ID.astype(str).map(match_year)
        roster_df.to_csv(ROOT/'Raw_Player_Match_Rosters.csv',index=False)

    # Aggregate helper.
    def group_sum(df, keys, cols):
        return df.groupby(keys,dropna=False)[cols].sum().reset_index() if len(df) else pd.DataFrame(columns=keys+cols)
    def attach_names(frame):
        look=people.set_index('identifier')['name'].to_dict()
        frame['Player_Name']=frame.Player_ID.map(look).fillna(frame.Player_ID.map({p:n for n,(p,_) in resolution.items()}))
        return frame

    # Career and season batting tables.
    def aggregate_batting(keys):
        ag=bi.groupby(keys,dropna=False).agg(Batting_Innings=('Innings','nunique'),Runs=('Runs','sum'),Balls_Faced=('Balls_Faced','sum'),Dismissals=('Dismissals','sum'),Fours=('Fours','sum'),Sixes=('Sixes','sum'),Boundary_Deliveries=('Boundary_Deliveries','sum'),Dot_Balls=('Dot_Balls','sum'),Rotation_Deliveries=('Rotation_Runs_Deliveries','sum'),Highest_Score=('Runs','max'),Twenty_Plus_Scores=('Runs',lambda s:int((s>=20).sum())),Thirty_Plus_Scores=('Runs',lambda s:int((s>=30).sum())),Fifties=('Runs',lambda s:int((s>=50).sum())),Centuries=('Runs',lambda s:int((s>=100).sum())),Ducks=('Runs',lambda s:int((s==0).sum()))).reset_index()
        ag['Not_Outs']=(ag.Batting_Innings-ag.Dismissals).clip(lower=0)
        ag['Batting_Average']=ag.Runs/ag.Dismissals.replace(0,pd.NA)
        ag['Strike_Rate']=100*ag.Runs/ag.Balls_Faced.replace(0,pd.NA)
        ag['Boundary_Percentage']=100*ag.Boundary_Deliveries/ag.Balls_Faced.replace(0,pd.NA)
        ag['Dot_Ball_Percentage']=100*ag.Dot_Balls/ag.Balls_Faced.replace(0,pd.NA)
        ag['Strike_Rotation_Percentage']=100*ag.Rotation_Deliveries/ag.Balls_Faced.replace(0,pd.NA)
        ag['Boundary_Dependency_Percentage']=100*(4*ag.Fours+6*ag.Sixes)/ag.Runs.replace(0,pd.NA)
        return ag
    batting=attach_names(aggregate_batting(['Player_ID']))
    batting_season=attach_names(aggregate_batting(['Player_ID','Season']))

    # Bowling aggregates from legal deliveries and bowler-charged runs.
    def aggregate_bowling(keys):
        if not len(wi): return pd.DataFrame(columns=keys)
        ag=wi.groupby(keys,dropna=False).agg(Bowling_Innings=('Innings','nunique'),Legal_Balls=('Legal_Balls','sum'),Bowler_Runs_Conceded=('Bowler_Runs_Conceded','sum'),Wickets=('Wickets','sum'),Dot_Balls=('Dot_Balls','sum'),Boundary_Deliveries_Conceded=('Boundary_Deliveries_Conceded','sum')).reset_index()
        ag['Overs']=ag.Legal_Balls/6
        ag['Bowling_Average']=ag.Bowler_Runs_Conceded/ag.Wickets.replace(0,pd.NA)
        ag['Economy_Rate']=6*ag.Bowler_Runs_Conceded/ag.Legal_Balls.replace(0,pd.NA)
        ag['Bowling_Strike_Rate']=ag.Legal_Balls/ag.Wickets.replace(0,pd.NA)
        ag['Dot_Ball_Percentage']=100*ag.Dot_Balls/ag.Legal_Balls.replace(0,pd.NA)
        ag['Wicket_Rate_Per_100_Balls']=100*ag.Wickets/ag.Legal_Balls.replace(0,pd.NA)
        ag['Boundary_Conceded_Percentage']=100*ag.Boundary_Deliveries_Conceded/ag.Legal_Balls.replace(0,pd.NA)
        return ag
    bowling=attach_names(aggregate_bowling(['Player_ID']))
    bowling_season=attach_names(aggregate_bowling(['Player_ID','Season']))

    # Fielding, keeper-evidence, and phase/context tables.
    field=fi.groupby('Player_ID').agg(Catches=('Catch','sum'),Run_Out_Contributions=('Run_Out','sum'),Stumpings=('Stumping','sum'),Other_Fielding_Dismissals=('Other_Fielding_Dismissal','sum'),Fielding_Matches=('Match_ID','nunique')).reset_index() if len(fi) else pd.DataFrame(columns=['Player_ID'])
    field['Fielding_Dismissal_Contributions']=field.get('Catches',0)+field.get('Run_Out_Contributions',0)+field.get('Stumpings',0)+field.get('Other_Fielding_Dismissals',0)
    roster_matches=roster_df.groupby('Player_ID').Match_ID.nunique().to_dict() if len(roster_df) else {}
    field['Matches_Played']=field.Player_ID.map(roster_matches)
    field['Catches_Per_Match']=field.Catches/field.Matches_Played.replace(0,pd.NA)
    field['Run_Outs_Per_Match']=field.Run_Out_Contributions/field.Matches_Played.replace(0,pd.NA)
    field['Fielding_Dismissals_Per_Match']=field.Fielding_Dismissal_Contributions/field.Matches_Played.replace(0,pd.NA)
    field=attach_names(field)
    keeper=field.loc[field.Stumpings.gt(0),['Player_ID','Player_Name','Stumpings']].copy() if len(field) else pd.DataFrame(columns=['Player_ID','Player_Name','Stumpings'])
    keeper['Keeper_Identity_Confirmed']=False
    keeper['Note']='Stumping involvement from fielder attribution; keeper role not otherwise identified.'
    # phase batting per player
    phase=x.copy(); phase['phase_runs']=phase.runs_off_bat
    ph=phase.groupby(['batter_id','phase']).agg(Balls=('batter_faced_ball','sum'),Runs=('phase_runs','sum'),Dismissals=('dismissed_id',lambda s:int((s!='').sum()))).reset_index().rename(columns={'batter_id':'Player_ID','phase':'Phase'})
    ph['Strike_Rate']=100*ph.Runs/ph.Balls.replace(0,pd.NA)
    situational=ph
    # Master roster and played teams/seasons derived from official match rosters.
    master_rows=[]
    for name,(pid_value,method) in resolution.items():
        master_rows.append({'Player_ID':pid_value,'Player_Name':name,'Standardized_Name':str(people.loc[people.identifier.eq(pid_value),'unique_name'].iloc[0]) if pid_value in set(people.identifier) and len(people.loc[people.identifier.eq(pid_value)]) else name,
                            'Aliases':'','Identity_Match_Method':method,'Data_Confidence':'high' if method.startswith('exact') else 'low'})
    master=pd.DataFrame(master_rows).drop_duplicates('Player_ID')
    alias_by_id=variants.groupby('identifier').name.agg(str_join).to_dict()
    master['Aliases']=master.Player_ID.map(alias_by_id).fillna('')
    if len(roster_df):
        rm=roster_df.groupby('Player_ID').agg(Teams_Played=('Team',str_join),Seasons_Played=('Season_Year',str_join),Matches_Played=('Match_ID','nunique'),First_Season=('Season_Year','min'),Last_Season=('Season_Year','max')).reset_index()
        master=master.merge(rm,on='Player_ID',how='left')
    master=master.merge(batting[['Player_ID','Batting_Innings','Runs','Balls_Faced']],on='Player_ID',how='left').merge(bowling[['Player_ID','Bowling_Innings','Wickets','Legal_Balls']],on='Player_ID',how='left').merge(field[['Player_ID','Stumpings']],on='Player_ID',how='left')
    master['Primary_Role']='Unclassified'
    if len(master):
        bat_median=master.loc[master.Balls_Faced.fillna(0)>0,'Balls_Faced'].quantile(.75)
        bowl_median=master.loc[master.Legal_Balls.fillna(0)>0,'Legal_Balls'].quantile(.75)
        m=master.Stumpings.fillna(0)>=2; master.loc[m,'Primary_Role']='Wicketkeeper evidence (stumping)'
        both=(master.Balls_Faced.fillna(0)>=bat_median)&(master.Legal_Balls.fillna(0)>=bowl_median)&~m
        master.loc[both,'Primary_Role']='All-rounder proxy'
        b=(master.Balls_Faced.fillna(0)>0)&(master.Legal_Balls.fillna(0)==0)&~m
        master.loc[b,'Primary_Role']='Batting-role proxy'
        q=(master.Legal_Balls.fillna(0)>0)&(master.Balls_Faced.fillna(0)==0)&~m
        master.loc[q,'Primary_Role']='Bowling-role proxy'
        remaining=master.Primary_Role.eq('Unclassified')
        master.loc[remaining & (master.Legal_Balls.fillna(0)>master.Balls_Faced.fillna(0)),'Primary_Role']='Bowling-role proxy'
        master.loc[remaining & (master.Balls_Faced.fillna(0)>=master.Legal_Balls.fillna(0)),'Primary_Role']='Batting-role proxy'
    master['Secondary_Role']=''
    master['Batting_Style']='Unavailable';master['Bowling_Style']='Unavailable';master['Overseas_Status']='Unavailable'
    # Career profile file contains actual aggregates calculated from delivery rows, not external-site copies.
    profile=master[['Player_ID','Player_Name','Teams_Played','Seasons_Played','Matches_Played','First_Season','Last_Season','Primary_Role']].copy()
    profile=profile.merge(batting.drop(columns=['Player_Name'],errors='ignore'),on='Player_ID',how='left')
    profile=profile.merge(bowling.drop(columns=['Player_Name'],errors='ignore'),on='Player_ID',how='left')
    profile=profile.merge(field.drop(columns=['Player_Name','Matches_Played'],errors='ignore'),on='Player_ID',how='left')
    profile['Profile_Source']='Cricsheet delivery records; calculated in this project'
    profile['Record_Type']='Derived career aggregate'

    # Reproducible 150-player recent sample with role and participation strata.
    stats=master.copy()
    stats['Matches_Played']=pd.to_numeric(stats.Matches_Played,errors='coerce').fillna(0)
    stats['Last_Season']=pd.to_numeric(stats.Last_Season,errors='coerce')
    eligible=stats[(stats.Matches_Played>0)&(stats.Last_Season>=2023)].copy()
    if len(eligible)<150:
        eligible=stats[(stats.Matches_Played>0)&(stats.Last_Season>=2022)].copy()
    if len(eligible)<150:
        eligible=stats[stats.Matches_Played>0].copy()
    q25,q50,q75=eligible.Matches_Played.quantile([.25,.5,.75]).tolist()
    def tier(n):
        if n>=q75: return 'High experience'
        if n>=q50: return 'Medium experience'
        if n>=q25: return 'Low experience'
        return 'Emerging / low appearances'
    eligible['Experience_Tier']=eligible.Matches_Played.map(tier)
    roles=eligible.Primary_Role.value_counts().to_dict()
    # Allocate sample across every observed role x experience stratum proportionally.
    buckets=[]
    for (role,exp),grp in eligible.groupby(['Primary_Role','Experience_Tier'],sort=True):
        grp=grp.sort_values(['Last_Season','Matches_Played','Runs','Wickets'],ascending=[False,False,False,False])
        buckets.append(((role,exp),grp))
    total=min(150,len(eligible)); rawq=[total*len(g)/len(eligible) for _,g in buckets]
    quotas=[max(1,int(v)) for v in rawq]
    while sum(quotas)>total:
        ix=max((i for i,q in enumerate(quotas) if q>1),key=lambda i:quotas[i]-rawq[i])
        quotas[ix]-=1
    while sum(quotas)<total:
        available=[i for i in range(len(quotas)) if quotas[i]<len(buckets[i][1])]
        ix=max(available,key=lambda i:rawq[i]-quotas[i])
        quotas[ix]+=1
    selected=[]
    for ((role,exp),grp),quota in zip(buckets,quotas):
        for _,srow in grp.head(quota).iterrows():
            row=srow.to_dict();row['Selection_Category']=role
            row['Selection_Reason']='Recent roster appearance; selected within the observed role-proxy and match-participation tier, ranked by recency, appearances and contributions.'
            selected.append(row)
    sample=pd.DataFrame(selected)
    # Identity resolution tables.
    alias_rows=[{'Source_Name':n,'Player_ID':p,'Resolution_Method':m,'Confidence':'high' if m.startswith('exact') else 'low'} for n,(p,m) in resolution.items()]
    # Site files are intentionally empty: terms prohibit copying/deriving site content without permission.
    extprof=ROOT/'External_Player_Profiles.csv'; extseason=ROOT/'External_Season_Stats.csv'
    pd.DataFrame(columns=['Player_Name','Profile_URL','Teams','Seasons','Career_Batting','Career_Bowling','Career_Fielding','Source','Extraction_Date','Status']).to_csv(extprof,index=False)
    pd.DataFrame(columns=['Player_Name','Season','Batting_Statistics','Bowling_Statistics','Fielding_Statistics','Source','Profile_URL','Status']).to_csv(extseason,index=False)
    # Output actual useful datasets.
    pd.DataFrame([{'Source':'Cricsheet IPL CSV2 archive','Path':str(ZIP.resolve()),'Format':'ZIP containing delivery CSV and match info CSVs','Matches':len(infos),'Deliveries':len(d),'Seasons':int(d.season_year.nunique()),'Players in delivery data':len(raw_names),'License':'Open Data Commons Attribution License (ODC-By)','URL':f'{CRIC_BASE}/downloads/ipl_male_csv2.zip','Extraction_Date':STAMP},
                  {'Source':'Cricsheet People and Names registers','Path':str((RAW/'cricsheet_people.csv').resolve()),'Format':'CSV','Matches':'','Deliveries':'','Seasons':'','Players in delivery data':'','License':'ODC-By','URL':f'{CRIC_BASE}/register/','Extraction_Date':STAMP}]).to_csv(ROOT/'Source_Data_Inventory.csv',index=False)
    source_names=pd.DataFrame([{'Source_Name':n,'Player_ID':resolution[n][0],'Resolution_Method':resolution[n][1]} for n in sorted(raw_names) if n in resolution])
    raw_index=master[['Player_ID','Player_Name','Teams_Played','Seasons_Played','Matches_Played','First_Season','Last_Season']].merge(
        source_names.groupby('Player_ID').Source_Name.agg(str_join).rename('Source_Name_Variants'),on='Player_ID',how='left')
    raw_index['Data_Source']='Cricsheet IPL CSV2 + Cricsheet People Register'
    raw_index.to_csv(ROOT/'Raw_Player_Index.csv',index=False)
    profile.to_csv(ROOT/'Raw_Player_Profiles.csv',index=False)
    pd.concat([batting_season.assign(Department='Batting'),bowling_season.assign(Department='Bowling')],ignore_index=True,sort=False).to_csv(ROOT/'Raw_Season_Statistics.csv',index=False)
    master.to_csv(ROOT/'Player_Master.csv',index=False)
    pd.DataFrame(alias_rows).to_csv(ROOT/'Player_Alias_Mapping.csv',index=False)
    batting.to_csv(ROOT/'Batting_Stats.csv',index=False)
    bowling.to_csv(ROOT/'Bowling_Stats.csv',index=False)
    field.to_csv(ROOT/'Fielding_Stats.csv',index=False)
    keeper.to_csv(ROOT/'Wicketkeeping_Stats.csv',index=False)
    situational.to_csv(ROOT/'Situational_Stats.csv',index=False)
    pd.DataFrame(infos).to_csv(ROOT/'Match_Results.csv',index=False)
    pd.DataFrame(rosters).to_csv(ROOT/'Raw_Match_Rosters.csv',index=False)
    sample=sample.merge(profile,on='Player_ID',how='left',suffixes=('','_Profile'))
    sample.to_csv(ROOT/'Selected_150_Players.csv',index=False)
    sample.groupby(['Primary_Role','Experience_Tier']).size().rename('Players').reset_index().to_csv(ROOT/'Player_Selection_Summary.csv',index=False)
    scrape=[
      {'Source':f'{SITE}/players/','Action':'Inspect public HTML and inline selector code','Outcome':'809-player index advertised; four JSON shard URLs found in inline JS; direct public shard request returned HTTP 403.','Status':'Inspected; no shard bypass attempted','Date':STAMP},
      {'Source':f'{SITE}/players/a-ashish-reddy/','Action':'Inspect one public profile page/schema','Outcome':'Career batting/fielding table, bowling table, season batting table, opponent/venue and match-by-match tables visible.','Status':'Schema inspection only','Date':STAMP},
      {'Source':f'{SITE}/terms-of-services/ and /robots.txt','Action':'Review site rules','Outcome':'Terms state site content may not be copied, distributed, modified or made derivative without express written permission. Bulk profile extraction therefore not performed.','Status':'Blocked by source terms','Date':STAMP},
      {'Source':f'{CRIC_BASE}/downloads/ipl_male_csv2.zip','Action':'Download CSV2 archive','Outcome':f'{len(d)} delivery rows across {len(infos)} IPL matches; original archive and license saved.','Status':'Success','Date':STAMP},
      {'Source':f'{CRIC_BASE}/register/','Action':'Download People and Names registers','Outcome':f'{len(people)} people rows and {len(variants)} variant-name rows available for exact identity matching.','Status':'Success','Date':STAMP},
    ]
    pd.DataFrame(scrape).to_csv(ROOT/'Scraping_Log.csv',index=False)
    pd.DataFrame(scrape).to_csv(ROOT/'External_Scraping_Log.csv',index=False)
    # Basic QA report
    unresolved=sum(1 for v in resolution.values() if not v[1].startswith('exact'))
    expected_bowler_wickets=int((d.wicket_type.isin(credited)&d.player_dismissed.notna()).sum())
    checks=[
      ('Selected sample has exactly 150 rows',len(sample),150,len(sample)==150),
      ('Selected sample Player_IDs are unique',sample.Player_ID.nunique(),len(sample),sample.Player_ID.nunique()==len(sample)),
      ('Selected IDs exist in Player_Master',int(sample.Player_ID.isin(master.Player_ID).sum()),len(sample),bool(sample.Player_ID.isin(master.Player_ID).all())),
      ('Career batting runs reconcile to source',int(batting.Runs.sum()),int(d.runs_off_bat.sum()),int(batting.Runs.sum())==int(d.runs_off_bat.sum())),
      ('Career batter balls reconcile (wide excluded)',int(batting.Balls_Faced.sum()),int((~d.is_wide).sum()),int(batting.Balls_Faced.sum())==int((~d.is_wide).sum())),
      ('Legal bowling balls reconcile',int(bowling.Legal_Balls.sum()),int(d.legal_ball.sum()),int(bowling.Legal_Balls.sum())==int(d.legal_ball.sum())),
      ('Bowler wickets reconcile with credited dismissal types',int(bowling.Wickets.sum()),expected_bowler_wickets,int(bowling.Wickets.sum())==expected_bowler_wickets),
      ('No duplicate delivery rows',int(d.duplicated().sum()),0,int(d.duplicated().sum())==0),
      ('Season batting runs reconcile to career',int(batting_season.Runs.sum()),int(batting.Runs.sum()),int(batting_season.Runs.sum())==int(batting.Runs.sum())),
      ('Career bowling legal balls reconcile to seasons',int(bowling_season.Legal_Balls.sum()),int(bowling.Legal_Balls.sum()),int(bowling_season.Legal_Balls.sum())==int(bowling.Legal_Balls.sum())),
      ('Season roster match count reconciles to delivery match count',len(infos),d.match_id.nunique(),len(infos)==d.match_id.nunique()),
    ]
    qa=pd.DataFrame(checks,columns=['Check','Actual','Expected','Passed'])
    qa.to_csv(ROOT/'QA_Validation.csv',index=False)
    failures=qa.loc[~qa.Passed,'Check'].tolist()
    qafile=ROOT/'Data_Quality_Report.md'
    qafile.write_text(f'''# Data quality and acquisition report\n\n## Acquired source\n\n- Cricsheet IPL CSV2 archive: {len(d):,} deliveries, {len(infos):,} matches, {d.season_year.min():.0f}–{d.season_year.max():.0f} by match date, {len(raw_names):,} distinct source-name strings, resolved to {master.Player_ID.nunique():,} player IDs.\n- The 150-player sample draws from {len(eligible):,} players with at least one roster appearance since {int(eligible.Last_Season.min())}.\n- Original archive, delivery CSV, README, and ODC-By license are preserved under `Raw_Data/`.\n\n## Validation checks\n\n- {int(qa.Passed.sum())} of {len(qa)} checks passed. Failed checks: {', '.join(failures) if failures else 'none'}. Full actual/expected values are in `QA_Validation.csv`.\n- Delivery rows: {len(d):,}; unique matches: {d.match_id.nunique():,}; exact duplicate delivery rows: {d.duplicated().sum():,}.\n- Identity resolutions not exact/unique: {unresolved:,}. Ambiguous or unmatched names are not fuzzy-merged.\n- Season years use match dates to normalize split-year labels.\n- Batter balls exclude wides; legal bowling balls exclude wides and no-balls. Bowler runs charged as batter runs plus wides and no-balls; byes, leg-byes and penalties are not charged.\n- Bowler wickets include caught, caught and bowled, bowled, LBW, stumped, hit wicket and hit the ball twice; run-outs, retired hurt/out and obstructing the field are excluded.\n- Fielding is attributed only where Cricsheet lists a fielder. Direct-hit run-outs cannot be verified. Wicketkeeping rows report stumpings only; keeper identity is not otherwise known.\n\n## Source and feature limits\n\n- Website profile scraping was not performed: its terms prohibit copying, distributing, modifying, or creating derivatives of site content without express written permission. Four profile shard URLs in the index returned HTTP 403; no workaround was attempted. `External_Player_Profiles.csv` and `External_Season_Stats.csv` are empty schema files.\n- Cricsheet supports delivery-derived batting, bowling, phase, fielding, and match-result features. It does not identify bowling style, batter handedness, overseas status, verified player roles, injuries, auction price, or score-state pressure features.\n- Role labels and the selected sample categories are opportunity-based proxies; they do not identify batting order, pace/spin specialization, finisher role, or confirmed wicketkeeper status. The sample is not a full auction availability list.\n''',encoding='utf-8')
    print(json.dumps({'deliveries':len(d),'matches':d.match_id.nunique(),'seasons':sorted(d.season_year.dropna().unique().astype(int).tolist()),'unique_names':len(raw_names),'unique_players':len(master),'recent_eligible':len(eligible),'selected':len(sample),'unresolved_identities':unresolved,'files':len(list(ROOT.glob('*.csv')))},indent=2))

if __name__=='__main__':
    main()
