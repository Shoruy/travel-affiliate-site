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
SITE_URL = 'https://example.pl'
SITE_NAME = 'Parki narodowe w Polsce'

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
        'url': f"{SITE_URL}/park/{slug(p['name_en'])}.html",
    }
    offers = ''.join(
        f'<li><a href="{href}" rel="sponsored nofollow">{e(title)} — {e(brand)}</a></li>'
        for title, brand, href in OFFERS
    )
    others = ''.join(
        f'<li><a href="../{slug(o["name_en"])}.html">{e(o["name_en"])}</a></li>'
        for o in all_parks if o['name_en'] != p['name_en']
    )
    breadcrumb = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': SITE_NAME, 'item': f'{SITE_URL}/'},
            {'@type': 'ListItem', 'position': 2, 'name': f"{p['name_en']} Park Narodowy",
             'item': f"{SITE_URL}/park/{slug(p['name_en'])}.html"},
        ],
    }
    return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{SITE_URL}/park/{slug(p['name_en'])}.html">
<title>{e(p['name_en'])} Park Narodowy — mapa, dojazd, bilety</title>
<meta name="description" content="{e(p['name_en'])} ({e(p['name_pl'])}) w {e(p['seat'])}: powierzchnia {e(p['area_km2'])} km², założony {e(p['established'])}. Dojazd, nocleg, wycieczki.">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(breadcrumb, ensure_ascii=False)}</script>
</head>
<body>
<nav><a href="../index.html">{SITE_NAME}</a> › {e(p['name_en'])}</nav>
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
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_NAME}</title>
<meta name="description" content="Katalog {len(parks)} parków narodowych w Polsce: mapa, dojazd, noclegi i wycieczki.">
<link rel="canonical" href="{SITE_URL}/">
</head>
<body><h1>{SITE_NAME}</h1><p>{len(parks)} parków: katalog z dojazdem i ofertami.</p>
<ul>{cards}</ul></body></html>""",
        encoding='utf-8',
    )
    (DIST / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}/</loc></url>\n'
        + ''.join(
            f'  <url><loc>{SITE_URL}/park/{slug(p["name_en"])}.html</loc></url>\n'
            for p in parks
        )
        + '</urlset>\n',
        encoding='utf-8',
    )
    (DIST / 'robots.txt').write_text(
        f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n', encoding='utf-8'
    )
    print(f'built {len(parks)} pages + index + sitemap + robots -> {DIST}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
