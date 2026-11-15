"""Reproduce day-level aggregates from the official July 2024 BTS reporting-carrier ZIP.

Run from the repository root. No raw flight records are shipped to the browser.
"""
import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ZIP = ROOT / 'raw_data' / 'bts_2024_7.zip'
OUT = ROOT / 'processed_data' / 'crowdstrike_daily.json'
SOURCE = 'https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_7.zip'
CODES = ['WN', 'DL', 'AA', 'OO', 'UA']
groups = defaultdict(lambda: dict(flights=0, cancellations=0, diversions=0,
    arrival_delay_sum=0.0, arrival_delay_count=0, arrival_delayed_15=0,
    departure_delay_sum=0.0, departure_delay_count=0))

with zipfile.ZipFile(ZIP) as z:
    entry = next(n for n in z.namelist() if n.lower().endswith('.csv'))
    with z.open(entry) as f:
        reader = csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig'))
        required = {'FlightDate','Reporting_Airline','Cancelled','Diverted','ArrDelay','DepDelay'}
        if not required.issubset(reader.fieldnames):
            raise ValueError(f'Missing columns: {required-set(reader.fieldnames)}')
        for row in reader:
            code = row['Reporting_Airline']
            if code not in CODES:
                continue
            day = row['FlightDate'][:10]
            date.fromisoformat(day)
            g = groups[(day, code)]
            g['flights'] += 1
            g['cancellations'] += int(float(row['Cancelled'] or 0))
            g['diversions'] += int(float(row['Diverted'] or 0))
            for column, prefix in [('ArrDelay','arrival'), ('DepDelay','departure')]:
                if row[column].strip():
                    value = float(row[column])
                    g[f'{prefix}_delay_sum'] += value
                    g[f'{prefix}_delay_count'] += 1
                    if prefix == 'arrival' and value >= 15:
                        g['arrival_delayed_15'] += 1

rows = []
for (day, code), g in sorted(groups.items()):
    rows.append(dict(date=day, airline=code, **g,
        cancellation_rate=g['cancellations']/g['flights'],
        avg_arrival_delay=g['arrival_delay_sum']/g['arrival_delay_count'] if g['arrival_delay_count'] else None,
        operated=g['flights']-g['cancellations']))
assert len(rows) == 31*5, f'Expected 155 carrier-day records, got {len(rows)}'
monthly = json.loads((ROOT/'processed_data'/'airline_stats.json').read_text())
validation = []
for code in CODES:
    subset = [r for r in rows if r['airline']==code]
    ref = next(r for r in monthly if r['YearMonth']=='2024-07' and r['Reporting_Airline']==code)
    for field in ['flights','cancellations','diversions']:
        actual = sum(r[field] for r in subset)
        assert actual == ref[field], (code,field,actual,ref[field])
    validation.append(dict(airline=code, flights=sum(r['flights'] for r in subset),
        cancellations=sum(r['cancellations'] for r in subset)))
payload = dict(metadata=dict(source_url=SOURCE, zip_file=ZIP.name,
    sha256=hashlib.sha256(ZIP.read_bytes()).hexdigest(),
    period=['2024-07-01','2024-07-31'], event_date='2024-07-19',
    baseline=['2024-07-01','2024-07-18'],
    unit='One row per reporting operator per scheduled FlightDate; U.S. domestic reporting records',
    selection='Fixed five largest reporting operators by 2019 record count',
    validation='Daily flights, cancellations, diversions sum exactly to supplied July 2024 monthly data',
    monthly_totals=validation), rows=rows)
OUT.write_text(json.dumps(payload, indent=2, allow_nan=False), encoding='utf-8')
print(json.dumps(payload['metadata'], indent=2))
print(f'Saved {len(rows)} rows to {OUT}')
