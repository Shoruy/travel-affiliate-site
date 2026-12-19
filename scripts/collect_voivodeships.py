"""Собирает воеводство для каждого парка из польской Wikipedia (таблица 23 парков).

Пишет research/parks_voivodeship.csv: name_pl (как в parks_clean.csv), voivodeship.
Таблица: Ilustracja | Park Narodowy | Symbol | Rok utworzenia | Powierzchnia |
Powierzchnia otuliny | Siedziba | Mezoregion | Województwo.
"""
import csv
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research' / 'parks_voivodeship.csv'
URL = 'https://pl.wikipedia.org/wiki/Parki_narodowe_w_Polsce'
UA = {'User-Agent': 'travel-affiliate-research/0.1 (personal project)'}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def clean(cell: str) -> str:
    cell = re.sub(r'<sup.*?</sup>', '', cell, flags=re.S)
    cell = re.sub(r'<[^>]+>', ' ', cell)
    return re.sub(r'\s+', ' ', cell).strip()


def main() -> int:
    html = fetch(URL)
    table = re.findall(r'<table class="wikitable[^"]*".*?</table>', html, flags=re.S)[0]
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table, flags=re.S)
    header = [clean(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', rows[0], flags=re.S)]
    idx_pl = header.index('Park Narodowy')
    idx_woj = header.index('Województwo')

    out = []
    for row in rows[1:]:
        cells = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S)]
        if len(cells) <= idx_woj:
            continue
        out.append({'name_pl_short': cells[idx_pl], 'voivodeship': cells[idx_woj]})

    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['name_pl_short', 'voivodeship'])
        w.writeheader()
        w.writerows(out)
    print(f'{len(out)} rows -> {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
