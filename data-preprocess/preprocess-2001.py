"""Download official BTS 2001 monthly ZIPs and retain additive, reproducible aggregates.

Run: python data-preprocess/preprocess-2001.py
Existing team aggregates are not overwritten. Output includes every reporting carrier.
"""
import csv
import argparse
import calendar
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'raw_data'
OUT = ROOT / 'processed_data'
parser = argparse.ArgumentParser()
parser.add_argument('--year',type=int,default=2001)
parser.add_argument('--months',type=int,nargs='+',default=list(range(1,13)))
args=parser.parse_args()
YEAR=args.year
MONTHS=sorted(set(args.months))
assert all(1<=m<=12 for m in MONTHS)
BASE = f'https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{YEAR}_{{}}.zip'
RAW.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)


def download(month):
    path = RAW / f'bts_{YEAR}_{month}.zip'
    for attempt in range(3):
        try:
            if not path.exists() or not zipfile.is_zipfile(path):
                with urllib.request.urlopen(BASE.format(month), timeout=180) as response:
                    blob = response.read()
                if not blob.startswith(b'PK'):
                    raise ValueError('Response is not a ZIP')
                path.write_bytes(blob)
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad:
                    raise ValueError(f'CRC failure: {bad}')
            print(f'Downloaded/verified {YEAR}-{month:02}: {path.stat().st_size:,} bytes', flush=True)
            return month, path
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def empty():
    return dict(flights=0, cancellations=0, diversions=0, total_distance=0.0,
                arrival_delay_sum=0.0, arrival_delay_count=0,
                departure_delay_sum=0.0, departure_delay_count=0)


def finalized(g):
    return dict(g, operated=g['flights']-g['cancellations'],
                cancellation_rate=g['cancellations']/g['flights'],
                diversion_rate=g['diversions']/g['flights'],
                avg_arrival_delay=g['arrival_delay_sum']/g['arrival_delay_count'] if g['arrival_delay_count'] else None,
                avg_departure_delay=g['departure_delay_sum']/g['departure_delay_count'] if g['departure_delay_count'] else None)


def save(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')


def main():
    files = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in as_completed([pool.submit(download, m) for m in MONTHS]):
            month, path = result.result()
            files[month] = path
    daily = defaultdict(empty)
    monthly = defaultdict(empty)
    carrier_monthly = defaultdict(empty)
    sources = []
    required = {'FlightDate', 'Reporting_Airline', 'Cancelled', 'Diverted', 'ArrDelay', 'DepDelay', 'Distance'}
    for month, path in sorted(files.items()):
        n = 0
        with zipfile.ZipFile(path) as z:
            entry = next(n for n in z.namelist() if n.lower().endswith('.csv'))
            with z.open(entry) as stream:
                # Historical BTS CSVs contain Windows-1252 city-name characters.
                reader = csv.DictReader(io.TextIOWrapper(stream, encoding='cp1252'))
                assert required.issubset(reader.fieldnames), reader.fieldnames
                for row in reader:
                    day = row['FlightDate'][:10]
                    dt = date.fromisoformat(day)
                    assert dt.year == YEAR and dt.month == month, day
                    code = row['Reporting_Airline']
                    assert code
                    ym = day[:7]
                    values = dict(flights=1, cancellations=int(float(row['Cancelled'])),
                                  diversions=int(float(row['Diverted'])),
                                  total_distance=float(row['Distance'] or 0),
                                  arrival_delay_sum=float(row['ArrDelay'] or 0),
                                  arrival_delay_count=int(bool(row['ArrDelay'].strip())),
                                  departure_delay_sum=float(row['DepDelay'] or 0),
                                  departure_delay_count=int(bool(row['DepDelay'].strip())))
                    assert values['cancellations'] in (0, 1) and values['diversions'] in (0, 1)
                    for g in (daily[(day, code)], monthly[ym], carrier_monthly[(ym, code)]):
                        for k, v in values.items():
                            g[k] += v
                    n += 1
        sources.append(dict(month=f'{YEAR}-{month:02}', url=BASE.format(month), file=path.name,
                            bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), records=n))
        print(f'Aggregated {YEAR}-{month:02}: {n:,} records', flush=True)
    days = {key[0] for key in daily}
    expected = {date(YEAR,m,d).isoformat() for m in MONTHS for d in range(1,calendar.monthrange(YEAR,m)[1]+1)}
    assert days == expected
    assert len(monthly) == len(MONTHS)
    for ym, g in monthly.items():
        for field in ['flights', 'cancellations', 'diversions', 'arrival_delay_count', 'departure_delay_count']:
            assert g[field] == sum(v[field] for (m, _), v in carrier_monthly.items() if m == ym)
            assert g[field] == sum(v[field] for (d, _), v in daily.items() if d.startswith(ym))
    day_totals = []
    for day in sorted(days):
        g = empty()
        for (d, code), v in daily.items():
            if d == day:
                for k in g:
                    g[k] += v[k]
        day_totals.append(dict(date=day, **finalized(g)))
    save(f'monthly_stats_{YEAR}.json', [dict(YearMonth=ym, **finalized(g)) for ym, g in sorted(monthly.items())])
    save(f'airline_stats_{YEAR}.json', [dict(YearMonth=ym, Reporting_Airline=code, **finalized(g)) for (ym, code), g in sorted(carrier_monthly.items())])
    save(f'flights_{YEAR}_daily.json', dict(metadata=dict(period=[min(expected),max(expected)],
         scope='BTS U.S. domestic on-time reporting carriers; not all aviation or passenger counts',
         operated_definition='Recorded flights minus cancellations; includes diversions',
         valid_delay_definition='Nonblank raw ArrDelay/DepDelay; counts and sums retained',
         validation=f'ZIP CRC; {len(expected)} dates; {len(MONTHS)} months; daily/carrier/monthly integer totals reconcile', sources=sources),
         national=day_totals, airlines=[dict(date=d, airline=c, **finalized(g)) for (d,c),g in sorted(daily.items())]))
    print(json.dumps(dict(records=sum(g['flights'] for g in monthly.values()), days=len(days),
                         carriers=sorted({c for d,c in daily}),
                         september=[r for r in day_totals if '2001-09-10' <= r['date'] <= '2001-09-17']), indent=2), flush=True)


if __name__ == '__main__':
    main()
