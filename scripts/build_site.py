"""Сборка статического каталога нацпарков Польши из research/parks_clean.csv.

Один тип страницы (правило флоу 7 дней): H1 = название парка, JSON-LD TouristAttraction,
блок «как добраться» (место/координаты) и блок «следующий шаг» под офферы (ссылки пока
плейсхолдеры без рефок). Пишет dist/index.html и dist/park/<slug>.html.
"""
import csv
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'research' / 'parks_clean.csv'
DIST = ROOT / 'dist'

OFFERS = [
    ('Noclegi w pobliżu parku', 'Booking.com', '#'),
    ('Wycieczki i bilety', 'GetYourGuide', '#'),
    ('Wynajem auta', 'DiscoverCars', '#'),
]


def slug(name: str) -> str:
    repl = {'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z'}
    s = name.lower()
    for k, v in repl.items():
        s = s.replace(k, v)
    out = []
    prev_dash = False
    for ch in s:
        if ch.isalnum() and ch.isascii():
            out.append(ch)
            prev_dash = False
        elif not prev_dash:
            out.append('-')
            prev_dash = True
    return ''.join(out).strip('-')


def page(p: dict, all_parks: list) -> str:
    e = html.escape
    ld = {
        '@context': 'https://schema.org',
        '@type': 'TouristAttraction',
        'name': f"{p['name_en']} National Park",
        'alternateName': p['name_pl'],
        'address': {'@type': 'PostalAddress', 'addressLocality': p['seat'], 'addressCountry': 'PL'},
        'geo': {'@type': 'GeoCoordinates', 'latitude': float(p['lat']), 'longitude': float(p['lon'])},
        'url': f"https://example.pl/park/{slug(p['name_en'])}.html",
    }
    offers = ''.join(
        f'<li><a href="{href}" rel="sponsored nofollow">{e(title)} — {e(brand)}</a></li>'
        for title, brand, href in OFFERS
    )
    others = ''.join(
        f'<li><a href="../../park/{slug(o["name_en"])}.html">{e(o["name_en"])}</a></li>'
        for o in all_parks if o['name_en'] != p['name_en']
    )
    return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(p['name_en'])} Park Narodowy — mapa, dojazd, bilety</title>
<meta name="description" content="{e(p['name_en'])} ({e(p['name_pl'])}) w {e(p['seat'])}: powierzchnia {e(p['area_km2'])} km², założony {e(p['established'])}. Dojazd, nocleg, wycieczki.">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<h1>{e(p['name_en'])} Park Narodowy</h1>
<p>Park narodowy w Polsce ({e(p['name_pl'])}), siedziba dyrekcji: {e(p['seat'])}.
Powierzchnia {e(p['area_km2'])} km², rok utworzenia: {e(p['established'])}.
{f'Status UNESCO: {e(p["unesco"])}.' if p['unesco'] else ''}</p>
<h2>Jak dojechać</h2>
<p>Współrzędne: {e(p['lat'])} N, {e(p['lon'])} E. Dojazd autem lub pociągiem do {e(p['seat'])}, dalej lokalny transport.</p>
<h2>Co dalej</h2>
<ul>{offers}</ul>
<h2>Inne parki narodowe Polski</h2>
<ul>{others}</ul>
</body>
</html>
"""


def main() -> int:
    with SRC.open(encoding='utf-8') as f:
        parks = list(csv.DictReader(f))
    (DIST / 'park').mkdir(parents=True, exist_ok=True)
    for p in parks:
        (DIST / 'park' / f'{slug(p["name_en"])}.html').write_text(page(p, parks), encoding='utf-8')
    cards = ''.join(
        f'<li><a href="park/{slug(p["name_en"])}.html">{html.escape(p["name_en"])}</a> '
        f'({html.escape(p["seat"])}, {html.escape(p["area_km2"])} km²)</li>'
        for p in parks
    )
    (DIST / 'index.html').write_text(
        f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><title>Parki narodowe w Polsce</title></head>
<body><h1>Parki narodowe w Polsce</h1><p>{len(parks)} parków: katalog z dojazdem i ofertami.</p>
<ul>{cards}</ul></body></html>""",
        encoding='utf-8',
    )
    print(f'built {len(parks)} pages + index -> {DIST}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
