"""Генерирует собственный текст страницы парка в research/content/<slug>.json.

Текст строится только из проверенных полей каталога (место, площадь, год,
координаты, UNESCO, воеводство, ближайшие парки с расстоянием) плюс честные
практические советы без выдуманных цифр (цены, часы, тропы не сочиняются).
Идемпотентно: существующие файлы не перезаписываются.
"""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'research' / 'parks_enriched.csv'
OUT = ROOT / 'research' / 'content'


def slug(name: str) -> str:
    repl = {'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z'}
    s = name.lower()
    for k, v in repl.items():
        s = s.replace(k, v)
    out, prev = [], False
    for ch in s:
        if ch.isalnum() and ch.isascii():
            out.append(ch)
            prev = False
        elif not prev:
            out.append('-')
            prev = True
    return ''.join(out).strip('-')


def km(a: dict, b: dict) -> float:
    lat1, lon1 = math.radians(float(a['lat'])), math.radians(float(a['lon']))
    lat2, lon2 = math.radians(float(b['lat'])), math.radians(float(b['lon']))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def build(p: dict, parks: list) -> dict:
    near = sorted(((km(p, o), o) for o in parks if o['name_en'] != p['name_en']))[:3]
    near_txt = ', '.join(f'{o["name_en"]} ({d:.0f} km)' for d, o in near)
    voiv = ', '.join(v for v in (p.get('voivodeships') or '').split('|') if v) or p.get('voivodeship', '')
    unesco = p['unesco'].strip() if p['unesco'] else ''
    sections = [
        {'h': 'Gdzie leży', 'p': (
            f'{p["name_pl"]} leży w województwie {voiv}, a dyrekcja parku ma siedzibę w {p["seat"]}. '
            f'Park zajmuje {p["area_km2"]} km² i został utworzony w {p["established"]} roku. '
            f'Współrzędne centrum: {p["lat"]} N, {p["lon"]} E.')},
        {'h': 'Jak tu trafić', 'p': (
            f'Najprościej dojechać do {p["seat"]} autem lub pociągiem, a dalej lokalnym transportem. '
            f'Najbliższe parki narodowe: {near_txt}.')},
        {'h': 'Kiedy przyjechać', 'p': (
            'Wiosna i wczesna jesień dają najmniej tłumów, latem trasy bywają zatłoczone, a zima wymaga sprzętu na śnieg. '
            'Godziny otwarcia, ceny biletów i listę szlaków sprawdź przed wyjazdem na oficjalnej stronie parku — '
            'zmieniają się sezonowo i nie są tu przepisywane.')},
    ]
    if unesco:
        sections.append({'h': 'Status UNESCO', 'p': (
            f'Park ma wpis: {unesco}. To dodatkowy powód, by przestrzegać zasad zwiedzania parku.')})
    faq = [
        {'q': f'Czy w {p["name_en"]} Park Narodowy trzeba kupować bilet?',
         'a': (f'Tak, parki narodowe w Polsce zwykle pobierają opłatę za wstęp na szlaki i wybrane trasy. '
               f'Aktualny cennik i bezpłatne punkty sprawdź na oficjalnej stronie {p["name_pl"]} przed wizytą.')},
        {'q': 'Ile parków narodowych jest w Polsce?',
         'a': 'W Polsce jest 23 parki narodowe, a ten katalog opisuje wszystkie z nich z danymi, mapą i najbliższymi parkami.'},
        {'q': f'Jaki duży jest {p["name_en"]} Park Narodowy?',
         'a': f'{p["area_km2"]} km², utworzony w {p["established"]} roku, z dyrekcją w {p["seat"]}.'},
    ]
    return {'park': p['name_en'], 'sections': sections, 'faq': faq}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    parks = list(csv.DictReader(SRC.open(encoding='utf-8')))
    made = skipped = 0
    for p in parks:
        path = OUT / f'{slug(p["name_en"])}.json'
        if path.exists():
            skipped += 1
            continue
        path.write_text(json.dumps(build(p, parks), ensure_ascii=False, indent=1), encoding='utf-8')
        made += 1
    print(f'content: made {made}, kept {skipped}, total {len(parks)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
