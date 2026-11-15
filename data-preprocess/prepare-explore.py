"""Compact monthly chart payload; no raw records, original aggregates are unchanged."""
import json
from pathlib import Path

root=Path(__file__).resolve().parent/'processed_data'
national=json.loads((root/'monthly_stats_completed.json').read_text())
airlines=json.loads((root/'airline_stats_completed.json').read_text())
months=sorted(r['YearMonth'] for r in national)
assert months==[f'{y}-{m:02}' for y in range(2000,2026) for m in range(1,13)]
rows=[]
keys=set()
for r in national+airlines:
    code=r.get('Reporting_Airline','ALL')
    key=(r['YearMonth'],code)
    assert key not in keys,key
    keys.add(key)
    rows.append(dict(month=r['YearMonth'],code=code,flights=r['flights'],cancelled=r['cancellations'],
                     diverted=r['diversions'],delay=r['avg_arrival_delay'],departure=r['avg_departure_delay']))
codes=sorted({r['code'] for r in rows if r['code']!='ALL'})
payload=dict(months=months,codes=codes,rows=rows)
out=root/'explore_browser.json'
out.write_text(json.dumps(payload,separators=(',',':'),allow_nan=False),encoding='utf-8')
print(len(months),'months;',len(codes),'reporting operators;',len(rows),'rows;',out.stat().st_size,'bytes')
