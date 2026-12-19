"""Мерджит воеводства в research/parks_clean.csv → research/parks_enriched.csv.

Сопоставление польской Wikipedia (name_pl_short, напр. 'Babiogórski') с
name_pl из parks_clean.csv ('Babiogórski Park Narodowy') по префиксу.
Некоторые парки лежат в нескольких воеводствах («małopolskie podkarpackie») —
берётся первое как главное, список сохраняется целиком в voivodeships.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / 'research' / 'parks_clean.csv'
VOIV = ROOT / 'research' / 'parks_voivodeship.csv'
OUT = ROOT / 'research' / 'parks_enriched.csv'

# название воеводства → краткое имя хаба (slug-часть, ascii)
VOIV_SLUG = {
    'małopolskie': 'malopolskie', 'podlaskie': 'podlaskie', 'pomorskie': 'pomorskie',
    'lubelskie': 'lubelskie', 'dolnośląskie': 'dolnoslaskie', 'zachodniopomorskie': 'zachodniopomorskie',
    'wielkopolskie': 'wielkopolskie', 'świętokrzyskie': 'swietokrzyskie', 'podkarpackie': 'podkarpackie',
    'mazowieckie': 'mazowieckie', 'lubuskie': 'lubuskie', 'kujawsko-pomorskie': 'kujawsko-pomorskie',
    'łódzkie': 'lodzkie', 'opolskie': 'opolskie', 'śląskie': 'slaskie', 'warmińsko-mazurskie': 'warminsko-mazurskie',
}

# польская таблица даёт сокращённые имена, в parks_clean.csv они полные/в кавычках
NAME_ALIASES = {
    'Park Narodowy „Bory Tucholskie”': '„Bory Tucholskie”',
    'Park Narodowy Gór Stołowych': 'Gór Stołowych',
    'Park Narodowy „Ujście Warty”': '„Ujście Warty”',
}


def short_name(name_pl: str) -> str:
    if name_pl in NAME_ALIASES:
        return NAME_ALIASES[name_pl]
    return name_pl.replace(' Park Narodowy', '').strip()


def main() -> int:
    with CLEAN.open(encoding='utf-8') as f:
        parks = list(csv.DictReader(f))
    with VOIV.open(encoding='utf-8') as f:
        voi = [r for r in csv.DictReader(f) if r['name_pl_short'] != 'Park Narodowy']

    mapped = 0
    for p in parks:
        short = short_name(p['name_pl'])
        match = next((v for v in voi if v['name_pl_short'] == short), None)
        names = match['voivodeship'].split() if match else []
        p['voivodeships'] = '|'.join(VOIV_SLUG.get(n, n) for n in names)
        p['voivodeship'] = VOIV_SLUG.get(names[0], names[0]) if names else ''
        if names:
            mapped += 1

    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(parks[0]))
        w.writeheader()
        w.writerows(parks)
    print(f'{len(parks)} rows, mapped {mapped} -> {OUT}')
    for p in parks:
        if not p['voivodeship']:
            print('UNMAPPED:', p['name_pl'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
