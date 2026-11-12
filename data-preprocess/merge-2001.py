"""Create combined local datasets after preprocess-2001.py; preserve teammate files."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / 'processed_data'
for stem, keys in [('monthly_stats', ['YearMonth']), ('airline_stats', ['YearMonth','Reporting_Airline'])]:
    original = json.loads((root/f'{stem}.json').read_text(encoding='utf-8'))
    added = json.loads((root/f'{stem}_2001.json').read_text(encoding='utf-8'))
    extra = root/f'{stem}_2002.json'
    if extra.exists():
        added += json.loads(extra.read_text(encoding='utf-8'))
    def key(row):
        return tuple(row[k] for k in keys)
    existing = {key(row):row for row in original}
    assert len(existing) == len(original), 'Duplicate original keys'
    for row in added:
        assert row['YearMonth'].startswith('2001-') or row['YearMonth'] in ('2002-01','2002-02')
        assert key(row) not in existing, 'Would overwrite existing data'
        existing[key(row)] = row
    merged = [row for _,row in sorted(existing.items())]
    assert all(existing[key(row)] == row for row in original)
    out = root/f'{stem}_completed.json'
    out.write_text(json.dumps(merged, indent=2, allow_nan=False), encoding='utf-8')
    months = {row['YearMonth'] for row in merged}
    missing = [f'{y}-{m:02}' for y in range(2000,2026) for m in range(1,13) if f'{y}-{m:02}' not in months]
    print(out.name, len(merged), 'rows;',len(months),'months; remaining gaps:',missing)
