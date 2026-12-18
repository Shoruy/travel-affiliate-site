"""Собирает данные о национальных парках Польши (23 парка) из Wikipedia.

Пишет research/parks.csv: name_en, name_pl, voivodeship, area_km2, established, website.
У строки есть то, чего нет у соседней (площадь, год, воеводство, сайт) — правило разбора кейсов.
"""
import csv
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research' / 'parks.csv'
URL = 'https://en.wikipedia.org/wiki/List_of_national_parks_of_Poland'
UA = {'User-Agent': 'travel-affiliate-research/0.1 (personal project)'}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def clean(cell: str) -> str:
    cell = re.sub(r'<sup.*?</sup>', '', cell, flags=re.S)
    cell = re.sub(r'<style.*?</style>', '', cell, flags=re.S)
    cell = re.sub(r'<[^>]+>', ' ', cell)
    cell = cell.replace('&#160;', ' ').replace('&nbsp;', ' ').replace('&amp;', '&')
    return re.sub(r'\s+', ' ', cell).strip()


def main() -> int:
    html = fetch(URL)
    tables = re.findall(r'<table class="wikitable[^"]*".*?</table>', html, flags=re.S)
    main_table = next((t for t in tables if 'National Park' in t), None)
    if main_table is None:
        print('main table not found')
        return 1
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', main_table, flags=re.S)
    header = [clean(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', rows[0], flags=re.S)]
    print('header:', header)

    parks = []
    for row in rows[1:]:
        cells = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S)]
        if len(cells) < 3:
            continue
        parks.append(cells)

    # сохранить как есть + сырое сопоставление колонок по заголовку
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header or [f'col{i}' for i in range(len(parks[0]))])
        w.writerows(parks)
    print(f'parsed {len(parks)} parks -> {OUT}')
    for p in parks[:3]:
        print(p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
