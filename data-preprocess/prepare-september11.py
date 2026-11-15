"""Build the small browser payload for the September 11 case from local BTS aggregates."""
import json
from pathlib import Path

root=Path(__file__).resolve().parent/'processed_data'
daily=json.loads((root/'flights_2001_daily.json').read_text())
monthly=json.loads((root/'monthly_stats_completed.json').read_text())
airlines=json.loads((root/'airline_stats_completed.json').read_text())
totals={}
for r in airlines:
    if r['YearMonth'].startswith('2000'):
        c=r['Reporting_Airline']
        totals[c]=totals.get(c,0)+r['flights']
codes=sorted(totals,key=totals.get,reverse=True)[:5]
fields=['flights','cancellations','diversions','avg_arrival_delay']
days=[dict(date=r['date'],code='ALL',**{k:r[k] for k in fields}) for r in daily['national'] if r['date'].startswith('2001-09')]
days += [dict(date=r['date'],code=r['airline'],**{k:r[k] for k in fields}) for r in daily['airlines'] if r['date'].startswith('2001-09') and r['airline'] in codes]
months=[dict(month=r['YearMonth'],code='ALL',**{k:r[k] for k in fields}) for r in monthly if '2000-01'<=r['YearMonth']<='2003-12']
months += [dict(month=r['YearMonth'],code=r['Reporting_Airline'],**{k:r[k] for k in fields}) for r in airlines if '2000-01'<=r['YearMonth']<='2003-12' and r['Reporting_Airline'] in codes]
assert len(days)==180
assert len(months)==288
expected={f'{y}-{m:02}' for y in range(2000,2004) for m in range(1,13)}
for c in ['ALL']+codes:
    assert {r['month'] for r in months if r['code']==c}==expected,c
payload=dict(metadata=dict(codes=codes,selection='Five largest reporting operators by 2000 domestic flight-record count',baseline_counts={c:totals[c] for c in codes},missing_months=[],source='Official BTS Reporting Carrier On-Time Performance',note='Daily data follow scheduled FlightDate; non-cancelled records include diversions. One-record discrepancies with the historical BTS table on September 11 and 12 are preserved.'),daily=days,monthly=months)
out=root/'september11_browser.json'
out.write_text(json.dumps(payload,separators=(',',':'),allow_nan=False),encoding='utf-8')
print(out, out.stat().st_size,'bytes;',codes)
