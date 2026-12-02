"""Download BTS monthly ZIPs and prepare local COVID / financial-crisis maps.

Run with bundled Python (pandas). Originals and existing aggregates are untouched.
Monthly checkpoints allow safe resume after network failures.
"""
import calendar
import hashlib
import json
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parent
RAW=ROOT/'raw_data';RAW.mkdir(exist_ok=True)
CACHE=ROOT/'spatial_reference/monthly_checkpoints';CACHE.mkdir(exist_ok=True)
cohort=json.loads((ROOT/'spatial_reference/fp1-airport-cohort.json').read_text())['codes']
fp1=json.loads((ROOT/'spatial_reference/fp1-airports.json').read_text(encoding='utf-8'))
airports=[dict(code=a['code'],name=a['name'],city=a['city'],state=a['state'],lon=a['longitude'],lat=a['latitude']) for a in fp1['airports']]
CODES=['WN','DL','AA','OO','UA']
BASE='https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{}_{}.zip'
reference={(r['YearMonth'],r['Reporting_Airline']):r for r in json.loads((ROOT/'processed_data/airline_stats.json').read_text())}

def month(year,month):
    ym=f'{year}-{month:02}'
    saved=CACHE/f'{ym}.json'
    if saved.exists():return json.loads(saved.read_text())
    archive=RAW/f'bts_{year}_{month}.zip'
    for attempt in range(3):
        try:
            if not archive.exists() or not zipfile.is_zipfile(archive):
                with urllib.request.urlopen(BASE.format(year,month),timeout=180) as r:
                    blob=r.read()
                if not blob.startswith(b'PK'):raise ValueError('Not a ZIP response')
                temp=archive.with_suffix('.part');temp.write_bytes(blob);temp.replace(archive)
            break
        except Exception:
            if attempt==2:raise
            time.sleep(2*(attempt+1))
    with zipfile.ZipFile(archive) as z:
        entry=next(n for n in z.namelist() if n.lower().endswith('.csv'))
        with z.open(entry) as f:
            df=pd.read_csv(f,usecols=['Origin','Reporting_Airline','ArrDelay','Cancelled','Diverted'],encoding='cp1252',low_memory=False)
    df=df[df.Reporting_Airline.isin(CODES)].copy()
    for c in ['ArrDelay','Cancelled','Diverted']:df[c]=pd.to_numeric(df[c],errors='coerce')
    assert df['Cancelled'].notna().all() and df['Diverted'].notna().all()
    def aggregate(frame,keys):
        return frame.groupby(keys).agg(flights=('Cancelled','size'),cancelled=('Cancelled','sum'),diverted=('Diverted','sum'),arrival_sum=('ArrDelay','sum'),arrival_count=('ArrDelay','count')).reset_index()
    totals=aggregate(df,['Reporting_Airline'])
    checks=[]
    for r in totals.to_dict('records'):
        code=r['Reporting_Airline'];ref=reference.get((ym,code))
        if ref:
            for new,old in [('flights','flights'),('cancelled','cancellations'),('diverted','diversions')]:
                assert r[new]==ref[old],(ym,code,old,r[new],ref[old])
            mean=r['arrival_sum']/r['arrival_count'] if r['arrival_count'] else None
            if mean is not None and ref['avg_arrival_delay'] is not None:
                assert abs(mean-ref['avg_arrival_delay'])<1e-6,(ym,code,'arrival mean')
            checks.append(code)
    spatial=aggregate(df[df.Origin.isin(cohort)],['Origin','Reporting_Airline'])
    def rename(frame):
        frame=frame.rename(columns={'Origin':'airport','Reporting_Airline':'airline'})
        return frame.to_dict('records')
    payload=dict(month=ym,rows=rename(spatial),all_airport_rows=rename(totals),validation=checks,
                 source=BASE.format(year,month),sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),bytes=archive.stat().st_size)
    saved.write_text(json.dumps(payload,separators=(',',':'),allow_nan=False))
    print(f'Validated {ym}: {len(df):,} five-operator records; {len(spatial)} airport/operator rows',flush=True)
    return payload

def build(name,start,end,baseline,context):
    results={};failures=[]
    tasks=[(y,m) for y in range(start,end+1) for m in range(1,13)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(month,y,m):(y,m) for y,m in tasks}
        for f in as_completed(jobs):
            y,m=jobs[f]
            try:results[f'{y}-{m:02}']=f.result()
            except Exception as e:failures.append(dict(month=f'{y}-{m:02}',error=str(e)));print('FAILED',y,m,str(e),flush=True)
    if failures:
        (CACHE/f'{name}-failures.json').write_text(json.dumps(failures,indent=2));raise RuntimeError(f'{name}: {len(failures)} months missing; see checkpoints')
    periods=sorted(results);rows=[];totals=[]
    for i,ym in enumerate(periods,1):
        y,m=map(int,ym.split('-'));length=calendar.monthrange(y,m)[1]
        for key,target in [('rows',rows),('all_airport_rows',totals)]:
            for r in results[ym][key]:target.append(dict(airport=r.get('airport','ALL'),airline=r['airline'],day=i,month=ym,days=length,**{k:r[k] for k in ['flights','cancelled','diverted','arrival_sum','arrival_count']}))
    meta=dict(name=name,period=[periods[0],periods[-1]],periods=periods,baseline_year=baseline,
              baseline_days=sum(calendar.monthrange(baseline,m)[1] for m in range(1,13)),context=context,codes=CODES,
              raw_source='https://transtats.bts.gov/PREZIP/',coordinate_source='https://data.bts.gov/resource/kfcv-nyy3.json?$limit=50000',
              geometry_source='https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json',
              validation='Every available selected airline-month reconciles flight/cancellation/diversion counts and valid arrival-delay means with existing team aggregates',
              sources=[dict(month=ym,url=results[ym]['source'],sha256=results[ym]['sha256'],bytes=results[ym]['bytes'],validated_airlines=results[ym]['validation']) for ym in periods])
    out=ROOT/f'processed_data/{name}_spatial.json';out.write_text(json.dumps(dict(meta=meta,airports=airports,rows=rows,all_airport_rows=totals),separators=(',',':'),allow_nan=False),encoding='utf-8')
    print(f'FINISHED {name}: {len(periods)} months, {len(rows)} rows, {out.stat().st_size:,} bytes',flush=True)

if __name__=='__main__':
    build('covid',2019,2021,2019,['2020-03','2020-05'])
    build('financial_crisis',2006,2010,2006,['2007-12','2009-06'])
