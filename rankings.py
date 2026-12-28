"""Motor de apuração Ratos de Chandon Awards. Independente do Streamlit."""
import argparse
import json
import math
from pathlib import Path
from datetime import date, timedelta, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import pandas as pd

CUTOFF = date(2026, 12, 26)
RIO = (-22.9068, -43.1729)
DISTANCE_TYPES = {'Rei da corrida': {'running'}}
TOTAL_DISTANCE_CATEGORY = 'Rato quilométrico'


def local_timestamp(value, timezone):
    if not value:
        return pd.NaT
    ts = pd.to_datetime(value, utc=True, errors='coerce')
    try:
        zone = ZoneInfo(timezone or 'America/Sao_Paulo')
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo('America/Sao_Paulo')
    return ts.tz_convert(zone) if pd.notna(ts) else pd.NaT


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def coordinates(record):
    details = record.get('details') or {}
    candidates = [(details.get('location_latitude'), details.get('location_longitude'), 'details')]
    candidates += [(m.get('exif_location_latitude'), m.get('exif_location_longitude'), 'exif')
                   for m in record.get('check_in_media') or []]
    for lat, lon, source in candidates:
        lat, lon = number(lat), number(lon)
        if lat is not None and lon is not None and abs(lat)<=90 and abs(lon)<=180 and (lat,lon)!=(0,0):
            return lat, lon, source
    return None, None, None


def haversine(lat, lon):
    if lat is None or lon is None:
        return None
    a,b = map(math.radians, [lat, RIO[0]])
    delta = math.radians(lon-RIO[1])
    h = math.sin((a-b)/2)**2 + math.cos(a)*math.cos(b)*math.sin(delta/2)**2
    return 6371.0088*2*math.asin(math.sqrt(min(1,max(0,h))))


def recorded_metric(record, activities, key):
    # Prefer the check-in total; nested activity values are a fallback, not additive.
    value = number(record.get(key))
    if value is not None and value > 0:
        return value
    values = [number(a.get(key)) for a in activities]
    values = [v for v in values if v is not None and v > 0]
    if values:
        return sum(values)
    if key == 'duration_millis':
        minutes = number(record.get('duration'))
        if minutes is not None and minutes > 0:
            return minutes * 60000
    return None


def load_data(path, cutoff=CUTOFF, as_of=None):
    raw = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if raw.get('score_by') != 'days':
        raise ValueError('O desafio não utiliza score_by=days.')
    start = pd.Timestamp(raw['start_date']).date()  # data nominal do desafio
    members = pd.DataFrame(raw['members']).rename(columns={'id':'account_id','full_name':'name'})
    members = members[['account_id','name','profile_picture_url']].drop_duplicates('account_id')
    rows, acts, seen = [], [], set()
    invalid = duplicates = 0
    for r in raw['check_ins']:
        if r['id'] in seen:
            duplicates += 1
            continue
        seen.add(r['id'])
        tz = r.get('timezone')
        occurred = local_timestamp(r.get('occurred_at'), tz)
        if pd.isna(occurred) or r.get('account_id') not in set(members.account_id):
            invalid += 1
            continue
        day = occurred.date()
        if not start <= day <= cutoff or (as_of and day > as_of):
            continue
        activities = r.get('check_in_activities') or []
        times = [local_timestamp(a.get('start_time'),tz) for a in activities]
        valid_times = [t for t in times if pd.notna(t)]
        started = min(valid_times) if valid_times else occurred
        lat, lon, source = coordinates(r)
        base = dict(checkin_id=r['id'],account_id=r['account_id'],day=day,
                    title=r.get('title'),photo_url=r.get('photo_url'))
        rows.append(dict(base, occurred_at=occurred.isoformat(), start_time=started.isoformat(),
                         timezone=tz, hour=started.hour+started.minute/60+started.second/3600,
                         early=started.time()<time(7), late=started.time()>time(19),
                         lat=lat, lon=lon, location_source=source, rio_km=haversine(lat,lon),
                         **{k:recorded_metric(r,activities,k) for k in ("duration_millis","calories","steps")}))
        valid_distance = False
        for a in activities:
            miles=number(a.get('distance_miles'))
            valid_distance |= miles is not None and miles > 0
            acts.append(dict(base, activity_id=a.get('id'), activity=a.get('platform_activity'),
                             distance_km=miles*1.609344 if miles is not None and miles>0 else None))
        # Use the check-in total only when no activity distance is available.
        miles = number(r.get('distance_miles'))
        if not valid_distance and miles is not None and miles > 0:
            acts.append(dict(base, activity_id=None, activity=None, distance_km=miles*1.609344))
    checks=pd.DataFrame(rows,columns=['checkin_id','account_id','day','title','photo_url','occurred_at','start_time','timezone','hour','early','late','lat','lon','location_source','rio_km','duration_millis','calories','steps'])
    activities=pd.DataFrame(acts,columns=['checkin_id','account_id','day','title','photo_url','activity_id','activity','distance_km'])
    end=min(cutoff,as_of or (max(checks.day) if len(checks) else start))
    if end<start: raise ValueError('Data de referência anterior ao início do desafio.')
    return members,checks,activities,dict(start=start,end=end,cutoff=cutoff,invalid=invalid,duplicates=duplicates,raw_count=len(raw['check_ins']))


def rank(members, values, unit, include_zero=True):
    result=members.merge(values.rename('value'),left_on='account_id',right_index=True,how='left')
    if include_zero: result['value']=result.value.fillna(0)
    result=result.dropna(subset=['value']).sort_values(['value','name'],ascending=[False,True])
    result['rank']=result.value.rank(method='min',ascending=False).astype(int)
    result['winner']=(result['rank']==1)&(result.value>0)
    result['unit']=unit
    return result.reset_index(drop=True)


def period_winners(days, mode, end, start):
    d=days.copy()
    stamp=pd.to_datetime(d.day)
    d['period']=stamp.dt.to_period('M' if mode=='month' else 'W-SUN')
    counts=d.groupby(['period','account_id']).size().rename('active_days').reset_index()
    counts['winner']=counts.active_days.eq(counts.groupby('period').active_days.transform('max'))
    counts['period_start']=counts.period.map(lambda p: max(start,p.start_time.date()))
    counts['period_end']=counts.period.map(lambda p: min(end,p.end_time.date()))
    counts['calendar_period_complete']=counts.period.map(lambda p: p.end_time.date()<=end)
    counts['period']=counts.period.astype(str)
    return counts


def streaks(days):
    records=[]
    for account,g in days.groupby('account_id'):
        dates=sorted(g.day)
        first=prev=dates[0]
        for day in dates[1:]:
            if day!=prev+timedelta(days=1):
                records.append((account,first,prev,(prev-first).days+1)); first=day
            prev=day
        records.append((account,first,prev,(prev-first).days+1))
    return pd.DataFrame(records,columns=['account_id','start','end','length'])


def comebacks(days,end):
    records=[]
    for account,g in days.groupby('account_id'):
        dates=sorted(g.day)
        for previous,returned in zip(dates,dates[1:]):
            gap=(returned-previous).days-1
            if gap<14: continue
            window_end=returned+timedelta(days=27)
            active=sum(returned<=d<=window_end for d in dates)
            complete=window_end<=end
            records.append(dict(account_id=account,last_active=previous,return_date=returned,
                                inactive_days=gap,window_end=window_end,active_days=active,
                                complete=complete,eligible=complete and active>=12,
                                score=gap*active/28))
    return pd.DataFrame(records,columns=['account_id','last_active','return_date','inactive_days','window_end','active_days','complete','eligible','score'])


def couple_ranking(members, days, path):
    """Read UTF-8 couples; validate names and sum individual active days."""
    columns = ['account_id', 'name', 'profile_picture_url', 'member_1',
               'member_2', 'member_1_id', 'member_2_id', 'days_1', 'days_2',
               'value', 'rank', 'winner', 'unit']
    counts = days.groupby('account_id').size()
    used, rows = set(), []
    for line_no, line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        names = [x.strip() for x in line.split(';')]
        if len(names) != 2 or not all(names):
            raise ValueError(f'{path}: linha {line_no}: esperado Nome 1;Nome 2')
        pair = []
        for name in names:
            matches = members[members.name.str.strip().str.casefold() == name.casefold()]
            if len(matches) != 1:
                raise ValueError(f'{path}: linha {line_no}: nome inexistente ou ambíguo: {name}')
            member = matches.iloc[0]
            if member.account_id in used:
                raise ValueError(f'{path}: linha {line_no}: participante repetido: {name}')
            used.add(member.account_id)
            pair.append(member)
        a, b = pair
        x, y = int(counts.get(a.account_id, 0)), int(counts.get(b.account_id, 0))
        rows.append(dict(account_id=f'couple:{a.account_id}:{b.account_id}',
                         name=f'{a["name"]} & {b["name"]}', profile_picture_url=None,
                         member_1=a["name"], member_2=b["name"], member_1_id=a.account_id,
                         member_2_id=b.account_id, days_1=x, days_2=y, value=x+y,
                         unit='pontos'))
    if not rows:
        return pd.DataFrame(columns=columns)
    result = pd.DataFrame(rows).sort_values(['value', 'name'], ascending=[False, True])
    result['rank'] = result.value.rank(method='min', ascending=False).astype(int)
    result['winner'] = (result['rank'] == 1) & (result.value > 0)
    return result[columns].reset_index(drop=True)


def apurate(path, cutoff=CUTOFF, as_of=None, couples_path=None):
    members,c,a,meta=load_data(path,cutoff,as_of)
    days=c[['account_id','day']].drop_duplicates()
    monthly=period_winners(days,'month',meta['end'],meta['start'])
    weekly=period_winners(days,'week',meta['end'],meta['start'])
    streak=streaks(days); comeback=comebacks(days,meta['end'])
    rankings={}
    def add(name,values,unit,zero=True): rankings[name]=rank(members,values,unit,zero)
    add('Vencedor do ano',days.groupby('account_id').size(),'dias')
    couples_file = Path(couples_path) if couples_path is not None else Path(__file__).with_name('casais.txt')
    if couples_path is not None or couples_file.exists():
        couples = couple_ranking(members, days, couples_file)
    else:
        couples = pd.DataFrame(columns=['account_id','name','profile_picture_url','member_1',
                                        'member_2','member_1_id','member_2_id','days_1','days_2',
                                        'value','rank','winner','unit'])
    rankings['Ganhadores por casal'] = couples
    meta['couples_registered'] = len(couples)
    add('Vencedor de mais meses',monthly[monthly.winner].groupby('account_id').size(),'meses')
    add('Vencedor de mais semanas',weekly[weekly.winner].groupby('account_id').size(),'semanas')
    add('Comeback of the Year',comeback[comeback.eligible].groupby('account_id').score.max(),'score',False)
    for category,types in DISTANCE_TYPES.items():
        distances = a[a.activity.isin(types)].groupby('account_id').distance_km
        values = distances.sum(min_count=1)
        add(category, values, 'km', False)
    add(TOTAL_DISTANCE_CATEGORY, a.groupby('account_id').distance_km.sum(min_count=1), 'km', False)
    valid_activities = a[a.activity.notna() & ~a.activity.isin(['other', ''])]
    diversity = (valid_activities.groupby('account_id').activity
                 .agg(lambda x: sorted(set(x))))
    add('Rato polivalente', diversity.map(len), 'modalidades')
    rankings['Rato polivalente']['modalidades'] = rankings['Rato polivalente'].account_id.map(
        diversity.map(', '.join)).fillna('')
    add('Rato noturno',c[c.late].groupby('account_id').size(),'check-ins')
    add('Rato madrugador',c[c.early].groupby('account_id').size(),'check-ins')
    add('Maior sequência',streak.groupby('account_id').length.max(),'dias')
    located=c[c.rio_km.notna()]
    travel=located.assign(outside=located.rio_km.gt(50)).groupby('account_id').outside.sum()
    add('Rato viajante (experimental)',travel,'check-ins',False)
    coverage=members[['account_id','name']].copy()
    coverage['checkins']=coverage.account_id.map(c.groupby('account_id').size()).fillna(0).astype(int)
    coverage['located']=coverage.account_id.map(located.groupby('account_id').size()).fillna(0).astype(int)
    coverage['location_coverage']=coverage.located.div(coverage.checkins.replace(0,float('nan')))
    meta.update(checkins=len(c),active_days=len(days),structured_checkins=a[a.activity_id.notna()].checkin_id.nunique(),
                distance_checkins=a[a.distance_km.notna()].checkin_id.nunique(),located_checkins=len(located))
    for category, table in rankings.items():
        table['awarded'] = ((table['rank'] <= 3) & (table['value'] > 0)) if category == 'Vencedor do ano' else table['winner'].astype(bool)
    return dict(rankings=rankings, members=members,checkins=c,activities=a,monthly=monthly,weekly=weekly,
                streaks=streak,comebacks=comeback,coverage=coverage,couples=couples,metadata=meta)


def export(result, directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    all_ranks=pd.concat([r.assign(category=k) for k,r in result['rankings'].items()],ignore_index=True)
    for name,table in [('rankings',all_ranks),('winners',all_ranks[all_ranks.winner]),('awarded',all_ranks[all_ranks.awarded])]+[(k,result[k]) for k in ['monthly','weekly','streaks','comebacks','coverage','checkins','activities','couples']]:
        table.to_csv(directory/f'{name}.csv',index=False,encoding='utf-8-sig')
    (directory/'metadata.json').write_text(json.dumps(result['metadata'],default=str,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('json_path',type=Path)
    parser.add_argument('--cutoff',type=date.fromisoformat,default=CUTOFF)
    parser.add_argument('--as-of',type=date.fromisoformat,help='Data até a qual o JSON está completo')
    parser.add_argument('--output',default='exports')
    parser.add_argument('--couples',type=Path,help='Arquivo de casais (padrão: casais.txt ao lado do script)')
    args=parser.parse_args()
    result=apurate(args.json_path,args.cutoff,args.as_of,couples_path=args.couples)
    export(result,args.output)
    print(result['metadata'])
    for name,r in result['rankings'].items():
        winners=r[r.winner]
        print(name+': '+('; '.join(f'{x.name} — {x.value:.2f} {x.unit}' for x in winners.itertuples()) or 'Sem vencedor elegível'))
