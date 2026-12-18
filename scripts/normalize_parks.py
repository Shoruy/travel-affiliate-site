"""Нормализует research/parks.csv из Wikipedia в research/parks_clean.csv.

Колонки строки таблицы: '', Image, Name (Polish), Name origin, Seat, Location,
Area (km), Year, Symbol, UNESCO status, Neighboring national parks.
Location разбирается в широту/долготу, имя вида «X National Park (X Park Narodowy)».
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'research' / 'parks.csv'
OUT = ROOT / 'research' / 'parks_clean.csv'


def split_name(cell: str):
    m = re.match(r'(.+?) National Park \((.+?)\)', cell)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return cell, ''


def parse_coords(cell: str):
    m = re.search(r'(\d+)°(\d+)′N (\d+)°(\d+)′E', cell)
    if not m:
        return '', ''
    lat = int(m.group(1)) + int(m.group(2)) / 60
    lon = int(m.group(3)) + int(m.group(4)) / 60
    return f'{lat:.4f}', f'{lon:.4f}'


def main() -> int:
    with SRC.open(encoding='utf-8') as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    idx = {name: i for i, name in enumerate(header)}
    out = []
    for r in data:
        if len(r) <= idx['Year']:
            continue
        name_en, name_pl = split_name(r[idx['Name (Polish)']])
        lat, lon = parse_coords(r[idx['Location']])
        out.append({
            'name_en': name_en,
            'name_pl': name_pl,
            'seat': r[idx['Seat']],
            'lat': lat,
            'lon': lon,
            'area_km2': r[idx['Area (km)']],
            'established': r[idx['Year']],
            'unesco': r[idx['UNESCO status']],
        })
    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f'{len(out)} rows -> {OUT}')
    print(out[0])
    return 0


if __name__ == '__main__':
    sys.exit(main())
