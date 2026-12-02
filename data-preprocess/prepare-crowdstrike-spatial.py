"""Local airport/day prototype. Read cached BTS July ZIP; never replace old data.

Run from any directory: python data-preprocess/prepare-crowdstrike-spatial.py
Only airport coordinates and map geometry are fetched; flight records are local.
"""
import csv
import hashlib
import io
import json
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ZIP = ROOT / 'raw_data/bts_2024_7.zip'
ASSETS = ROOT / 'spatial_reference'
ASSETS.mkdir(exist_ok=True)
CODES = ['WN', 'DL', 'AA', 'OO', 'UA']
COORD_URL = 'https://raw.githubusercontent.com/datasets/airport-codes/master/data/airport-codes.csv'
MAP_URL = 'https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json'
for filename, url in [('airport-codes.csv', COORD_URL), ('states-10m.json', MAP_URL)]:
    p = ASSETS / filename
    if not p.exists():
        with urllib.request.urlopen(url, timeout=90) as f:
            p.write_bytes(f.read())

coords = {}
with (ASSETS / 'airport-codes.csv').open(encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        code = r.get('iata_code')
        if code and r['iso_country'] in ('US', 'PR', 'VI', 'GU', 'AS', 'MP') and r['type'] != 'closed':
            lat, lon = map(float, r['coordinates'].split(','))
            assert -90 <= lat <= 90 and -180 <= lon <= 180
            coords[code] = dict(lon=lon, lat=lat, name=r['name'], city=r['municipality'], state=r['iso_region'])
            if r['ident'] == 'KPBI':
                coords['PBI'] = dict(lon=lon, lat=lat, name='Palm Beach International Airport (2024 code: PBI)', city=r['municipality'], state=r['iso_region'])

# Retain the earlier BTS-coordinate lookup used by FP1 as a documented fallback.
fp1 = ROOT / 'spatial_reference/fp1-airports.json'
fallback = []
if fp1.exists():
    for a in json.loads(fp1.read_text(encoding='utf-8'))['airports']:
        if a['code'] not in coords:
            coords[a['code']] = dict(lon=a['longitude'], lat=a['latitude'], name=a['name'], city=a['city'], state=a['state'])
            fallback.append(a['code'])

def empty():
    return dict(flights=0, cancelled=0, diverted=0, arrival_sum=0, arrival_count=0,
                delayed15=0, departure_sum=0, departure_count=0)

groups = defaultdict(empty)
raw_rows = 0
with zipfile.ZipFile(ZIP) as z:
    member = next(n for n in z.namelist() if n.lower().endswith('.csv'))
    with z.open(member) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig')):
            raw_rows += 1
            if r['Reporting_Airline'] not in CODES:
                continue
            day = int(r['FlightDate'][8:10])
            assert r['FlightDate'].startswith('2024-07-')
            g = groups[(r['Origin'], r['Reporting_Airline'], day)]
            g['flights'] += 1
            g['cancelled'] += int(float(r['Cancelled']))
            g['diverted'] += int(float(r['Diverted']))
            for col, prefix in [('ArrDelay', 'arrival'), ('DepDelay', 'departure')]:
                if r[col].strip():
                    v = float(r[col])
                    g[prefix + '_sum'] += v
                    g[prefix + '_count'] += 1
                    if prefix == 'arrival' and v >= 15:
                        g['delayed15'] += 1

rows = [dict(airport=a, airline=c, day=d, **g) for (a,c,d),g in sorted(groups.items())]
# Reconcile every airline-day against the already validated national carrier file.
old = json.loads((ROOT / 'processed_data/crowdstrike_daily.json').read_text())['rows']
for ref in old:
    subset = [r for r in rows if r['airline'] == ref['airline'] and r['day'] == int(ref['date'][-2:])]
    for new, field in [('flights','flights'),('cancelled','cancellations'),('diverted','diversions'),
                       ('arrival_count','arrival_delay_count'),('arrival_sum','arrival_delay_sum'),('delayed15','arrival_delayed_15')]:
        assert abs(sum(r[new] for r in subset) - ref[field]) < .001, (ref['date'], ref['airline'], field)
airports = sorted({r['airport'] for r in rows})
missing = [a for a in airports if a not in coords]
payload = dict(meta=dict(period=['2024-07-01','2024-07-31'], codes=CODES,
    scope='Selected five reporting operators, scheduled departure airport; not entire U.S. aviation',
    baseline='July 1–18 pooled records; airport size is mean daily baseline records',
    raw_source='https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_7.zip',
    raw_sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(), raw_records=raw_rows,
    coordinate_source=COORD_URL, coordinate_order='Latitude, longitude in downloaded CSV', historical_coordinate_aliases={'PBI':'KPBI reference-location row'}, coordinate_fallback='Earlier FP1 BTS airport-coordinate lookup', fallback_codes=fallback, geometry_source=MAP_URL, missing_coordinates=missing,
    validation='155 airline-days reconcile flights, cancellations, diversions, valid arrival counts, arrival sums and delayed15 counts'),
    airports=[dict(code=a, **coords.get(a, dict(lon=None,lat=None,name=a,city='',state=''))) for a in airports], rows=rows)
out = ROOT / 'processed_data/crowdstrike_spatial.json'
out.write_text(json.dumps(payload, separators=(',', ':'), allow_nan=False), encoding='utf-8')
print(json.dumps(dict(output=str(out), rows=len(rows), airports=len(airports), missing_coordinates=missing,
    selected_flights=sum(r['flights'] for r in rows), bytes=out.stat().st_size, validation='passed'), indent=2))
