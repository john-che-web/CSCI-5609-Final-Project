"""Airport/day aggregates for the local 9/11 glyph draft. Cached BTS only."""
import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent
ZIP=ROOT/'raw_data/bts_2001_9.zip'
FP1=ROOT/'spatial_reference/fp1-airports.json'
fp1=json.loads(FP1.read_text(encoding='utf-8'))
codes=['WN','DL','UA','US','AA']
cohort=json.loads((ROOT/'spatial_reference/fp1-airport-cohort.json').read_text())['codes']
assert set(cohort)=={a['code'] for a in fp1['airports']} and len(cohort)==40
def empty():
    return dict(flights=0,cancelled=0,diverted=0,arrival_sum=0.,arrival_count=0,delayed15=0,departure_sum=0.,departure_count=0)
groups=defaultdict(empty)
totals=defaultdict(empty)
with zipfile.ZipFile(ZIP) as z:
    member=next(n for n in z.namelist() if n.lower().endswith('.csv'))
    with z.open(member) as f:
        for r in csv.DictReader(io.TextIOWrapper(f,encoding='cp1252')):
            airline=r['Reporting_Airline']
            if airline not in codes:continue
            assert r['FlightDate'].startswith('2001-09-')
            day=int(r['FlightDate'][8:10])
            v=dict(flights=1,cancelled=int(float(r['Cancelled'])),diverted=int(float(r['Diverted'])),
                arrival_sum=float(r['ArrDelay'] or 0),arrival_count=int(bool(r['ArrDelay'].strip())),
                delayed15=int(bool(r['ArrDelay'].strip()) and float(r['ArrDelay'])>=15),
                departure_sum=float(r['DepDelay'] or 0),departure_count=int(bool(r['DepDelay'].strip())))
            target=[totals[(airline,day)]]
            if r['Origin'] in cohort:target.append(groups[(r['Origin'],airline,day)])
            for g in target:
                for k,x in v.items():g[k]+=x

old=json.loads((ROOT/'processed_data/flights_2001_daily.json').read_text())['airlines']
validation=0
for ref in old:
    if not ref['date'].startswith('2001-09-') or ref['airline'] not in codes:continue
    g=totals[(ref['airline'],int(ref['date'][-2:]))]
    for new,key in [('flights','flights'),('cancelled','cancellations'),('diverted','diversions'),
                    ('arrival_sum','arrival_delay_sum'),('arrival_count','arrival_delay_count'),
                    ('departure_sum','departure_delay_sum'),('departure_count','departure_delay_count')]:
        assert abs(g[new]-ref[key])<.001,(ref['date'],ref['airline'],key)
    validation+=1
assert validation==150
rows=[dict(airport=a,airline=c,day=d,**g) for (a,c,d),g in sorted(groups.items())]
airports=[dict(code=a['code'],name=a['name'],city=a['city'],state=a['state'],lon=a['longitude'],lat=a['latitude']) for a in fp1['airports']]
meta=dict(period=['2001-09-01','2001-09-30'],codes=codes,baseline='September 1–10 pooled records',
    raw_source='https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2001_9.zip',
    raw_sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),coordinate_source='https://data.bts.gov/resource/kfcv-nyy3.json?$limit=50000',
    geometry_source='https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json',
    validation='150 airline-days reconcile counts and valid-delay sums/counts with the existing 2001 aggregates',
    historical_limit='Fixed retrospective 2025 airport cohort; current reference coordinates, not historical airport infrastructure',
    discrepancy='Current BTS download differs from the published historical table by one non-cancelled record on September 11 and 12; downloaded values retained. Scheduled FlightDate is not proof of actual flight movement.')
out=ROOT/'processed_data/september11_spatial.json'
out.write_text(json.dumps(dict(meta=meta,airports=airports,rows=rows,
    all_airport_rows=[dict(airport='ALL',airline=c,day=d,**g) for (c,d),g in sorted(totals.items())]),separators=(',',':'),allow_nan=False),encoding='utf-8')
print(json.dumps(dict(output=str(out),rows=len(rows),airports=len(airports),matched_airline_days=validation,
    selected_airport_records=sum(r['flights'] for r in rows),all_airport_records=sum(g['flights'] for g in totals.values())),indent=2))
