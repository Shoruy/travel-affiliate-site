"""Сборка статического каталога нацпарков Польши из research/parks_enriched.csv.

Один тип страницы парка (правило флоу 7 дней): H1 = название парка, JSON-LD
TouristAttraction + BreadcrumbList, блок «как добраться» (место/координаты) и блок
«следующий шаг» под офферы (ссылки пока плейсхолдеры без рефок).
Плюс хабы по воеводствам: dist/woj/<slug>.html со списком парков региона.
Пишет dist/index.html, dist/park/<slug>.html, dist/woj/<slug>.html, sitemap.xml, robots.txt.
"""
import csv
import html
import json
import math
import os
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'research' / 'parks_enriched.csv'
FALLBACK_SRC = ROOT / 'research' / 'parks_clean.csv'
WIKI = ROOT / 'research' / 'wiki'
ASSETS = ROOT / 'assets'
DIST = ROOT / 'dist'
SITE_URL = os.environ.get('SITE_URL', 'https://example.pl').rstrip('/')
SITE_NAME = 'Parki narodowe w Polsce'
UPDATED = '2026-12'

OFFERS = [
    ('Gdzie nocować w pobliżu parku', 'hotele i kwatery w miastach obok wejść'),
    ('Wycieczki z przewodnikiem', 'bilety i zwiedzanie'),
    ('Wynajem auta', 'dojazd między parkami'),
]


def nearest(parks: list, p: dict, n: int = 3) -> list:
    """Ближайшие парки по Haversine (км)."""
    lat1, lon1 = math.radians(float(p['lat'])), math.radians(float(p['lon']))
    scored = []
    for o in parks:
        if o['name_en'] == p['name_en']:
            continue
        lat2, lon2 = math.radians(float(o['lat'])), math.radians(float(o['lon']))
        a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
        km = 2 * 6371 * math.asin(math.sqrt(a))
        scored.append((km, o))
    scored.sort(key=lambda x: x[0])
    return scored[:n]

VOIV_LABEL = {
    'malopolskie': 'małopolskie', 'podlaskie': 'podlaskie', 'pomorskie': 'pomorskie',
    'lubelskie': 'lubelskie', 'dolnoslaskie': 'dolnośląskie', 'zachodniopomorskie': 'zachodniopomorskie',
    'wielkopolskie': 'wielkopolskie', 'swietokrzyskie': 'świętokrzyskie', 'podkarpackie': 'podkarpackie',
    'mazowieckie': 'mazowieckie', 'lubuskie': 'lubuskie', 'kujawsko-pomorskie': 'kujawsko-pomorskie',
    'lodzkie': 'łódzkie', 'opolskie': 'opolskie', 'slaskie': 'śląskie', 'warminsko-mazurskie': 'warmińsko-mazurskie',
}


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


def load_parks() -> list:
    src = SRC if SRC.exists() else FALLBACK_SRC
    with src.open(encoding='utf-8') as f:
        parks = list(csv.DictReader(f))
    for p in parks:
        p.setdefault('voivodeship', '')
    return parks


def group_by_voivodeship(parks: list) -> "OrderedDict[str, list]":
    groups = OrderedDict()
    for v in sorted({p['voivodeship'] for p in parks if p['voivodeship']}):
        groups[v] = [p for p in parks if p['voivodeship'] == v]
    return groups


def park_links(parks: list) -> str:
    return ''.join(
        f'<li><a href="../park/{slug(p["name_en"])}.html"><span class="name">{html.escape(p["name_en"])}</span>'
        f'<span class="meta">{html.escape(p["seat"])} · {html.escape(p["area_km2"])} km²</span></a></li>'
        for p in parks
    )


def read_wiki(name_en: str) -> dict:
    """Короткая выжимка из pl-wiki: текст + URL источника (CC BY-SA)."""
    path = WIKI / f'{slug(name_en)}.md'
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8')
    parts = raw.split('---\n')
    meta, body = (parts[1], '---\n'.join(parts[2:])) if len(parts) >= 3 else ('', raw)
    source = ''
    for line in meta.splitlines():
        if line.startswith('source:'):
            source = line.split(':', 1)[1].strip().strip('"')
    return {'text': body.strip(), 'source': source}


def page(p: dict, all_parks: list, groups: dict) -> str:
    e = html.escape
    url = f"{SITE_URL}/park/{slug(p['name_en'])}.html"
    ld = {
        '@context': 'https://schema.org',
        '@type': 'TouristAttraction',
        'name': f"{p['name_en']} National Park",
        'alternateName': p['name_pl'],
        'address': {'@type': 'PostalAddress', 'addressLocality': p['seat'], 'addressCountry': 'PL'},
        'geo': {'@type': 'GeoCoordinates', 'latitude': float(p['lat']), 'longitude': float(p['lon'])},
        'url': url,
    }
    voiv = p['voivodeship']
    crumb = [{'@type': 'ListItem', 'position': 1, 'name': SITE_NAME, 'item': f'{SITE_URL}/'}]
    if voiv:
        crumb.append({'@type': 'ListItem', 'position': 2, 'name': VOIV_LABEL.get(voiv, voiv),
                      'item': f'{SITE_URL}/woj/{voiv}.html'})
    crumb.append({'@type': 'ListItem', 'position': len(crumb) + 1,
                  'name': f"{p['name_en']} Park Narodowy", 'item': url})
    breadcrumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': crumb}

    offers = ''.join(
        f'<li><span>{e(title)}</span><span class="right">{e(hint)}</span></li>'
        for title, hint in OFFERS
    )
    nav_parts = [f'<a href="../index.html">{SITE_NAME}</a>']
    if voiv:
        nav_parts.append(f'<a href="../woj/{voiv}.html">{VOIV_LABEL.get(voiv, voiv)}</a>')
    nav_parts.append(e(p['name_en']))
    nav = ' › '.join(nav_parts)
    crumb = f'<p class="crumbs">{nav}</p>'
    region_nav = ''
    if voiv:
        region_nav = f'<a href="../woj/{voiv}.html">{e(VOIV_LABEL.get(voiv, voiv))}</a>'
    nav_header = (f'<header class="site"><a class="brand" href="../index.html">{SITE_NAME}</a>'
                  f'<nav><a href="../index.html">Katalog</a>{region_nav}</nav></header>')
    footer = (f'<footer class="site"><p>{e(SITE_NAME)} · dane: Wikipedia (pl/en), aktualizacja {UPDATED}. · '
              f'<a href="../o-nas.html">O nas</a> · '
              f'<a href="../kontakt.html">Kontakt</a> · '
              f'<a href="../polityka-prywatnosci.html">Prywatność</a> · '
              f'<a href="../ujawnienie-afiliacyjne.html">Afiliacja</a></p></footer>')
    others = ''.join(
        f'<li><a href="./{slug(o["name_en"])}.html">{e(o["name_en"])}</a> '
        f'<span class="right">{e(o["seat"])}</span></li>'
        for o in all_parks if o['name_en'] != p['name_en']
    )
    near = ''.join(
        f'<li><a href="./{slug(o["name_en"])}.html">{e(o["name_en"])}</a> '
        f'<span class="right">{km:.0f} km</span></li>'
        for km, o in nearest(all_parks, p)
    )
    same_region = groups.get(voiv, [])
    region_block = ''
    if len(same_region) > 1:
        region_block = (
            f'<h2>Inne parki w regionie ({e(VOIV_LABEL.get(voiv, voiv))})</h2><ul class="tags">'
            + ''.join(f'<li><a href="./{slug(o["name_en"])}.html">{e(o["name_en"])}</a></li>'
                      for o in same_region if o['name_en'] != p['name_en'])
            + '</ul>'
        )
    wiki = read_wiki(p['name_en'])
    wiki_block = ''
    if wiki.get('text'):
        # CC BY-SA: источник + лицензия; текст не основной, только вступление
        cite = ''
        if wiki.get('source'):
            cite = (f' Źródło: <a href="{e(wiki["source"])}" rel="nofollow">Wikipedia</a>'
                    f' (<a href="https://creativecommons.org/licenses/by-sa/4.0/" rel="nofollow license">CC BY-SA 4.0</a>).')
        wiki_block = f'<h2>O parku</h2>\n<p>{e(wiki["text"])}{cite}</p>'
    voivs = [v for v in (p.get('voivodeships') or '').split('|') if v]
    facts = [
        ('Powierzchnia', f'{e(p["area_km2"])} km²'),
        ('Rok utworzenia', e(p['established'])),
        ('Siedziba dyrekcji', e(p['seat'])),
        ('Współrzędne', f'{e(p["lat"])} N, {e(p["lon"])} E'),
        ('Województwo', ', '.join(e(VOIV_LABEL.get(v, v)) for v in voivs) if voivs else '—'),
        ('UNESCO', e(p['unesco']) if p['unesco'] else 'brak wpisu'),
    ]
    facts_table = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in facts)
    return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{url}">
<link rel="stylesheet" href="../style.css">
<title>{e(p['name_en'])} Park Narodowy — mapa, dojazd, bilety</title>
<meta name="description" content="{e(p['name_en'])} ({e(p['name_pl'])}) w {e(p['seat'])}: powierzchnia {e(p['area_km2'])} km², założony {e(p['established'])}. Dojazd, nocleg, wycieczki.">
<meta property="og:title" content="{e(p['name_en'])} Park Narodowy">
<meta property="og:url" content="{url}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(breadcrumb, ensure_ascii=False)}</script>
</head>
<body>
{nav_header}
<main>
{crumb}
<h1>{e(p['name_en'])} Park Narodowy</h1>
<p class="lead">{e(p['name_pl'])} · dyrekcja: {e(p['seat'])} · {e(p['area_km2'])} km² · od {e(p['established'])}</p>
{wiki_block}
<h2>Najważniejsze informacje</h2>
<table class="facts">{facts_table}</table>
<h2>Jak dojechać</h2>
<p class="prose">Współrzędne: {e(p['lat'])} N, {e(p['lon'])} E. Dojazd autem lub pociągiem do {e(p['seat'])}, dalej lokalny transport.
<a href="https://www.openstreetmap.org/?mlat={e(p['lat'])}&mlon={e(p['lon'])}#map=13/{e(p['lat'])}/{e(p['lon'])}" rel="nofollow">Zobacz na mapie (OpenStreetMap)</a></p>
<h2>Najbliższe parki narodowe</h2>
<ul class="rows">{near}</ul>
<h2>Planując wizytę</h2>
<ul class="rows">{offers}</ul>
{region_block}
<h2>Inne parki narodowe Polski</h2>
<ul class="rows">{others}</ul>
</main>
{footer}
</body>
</html>
"""


def voiv_page(v: str, parks: list, total: int) -> str:
    e = html.escape
    label = VOIV_LABEL.get(v, v)
    url = f'{SITE_URL}/woj/{v}.html'
    breadcrumb = {
        '@context': 'https://schema.org', '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': SITE_NAME, 'item': f'{SITE_URL}/'},
            {'@type': 'ListItem', 'position': 2, 'name': label, 'item': url},
        ],
    }
    return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{url}">
<link rel="stylesheet" href="../style.css">
<title>Parki narodowe — województwo {e(label)} ({len(parks)}/{total})</title>
<meta name="description" content="Parki narodowe w województwie {e(label)}: {len(parks)} z {total}. Lista z dojazdem i ofertami.">
<script type="application/ld+json">{json.dumps(breadcrumb, ensure_ascii=False)}</script>
</head>
<body>
<header class="site"><a class="brand" href="../index.html">{SITE_NAME}</a>
<nav><a href="../index.html">Katalog</a></nav></header>
<main>
<p class="crumbs"><a href="../index.html">{SITE_NAME}</a> › {e(label)}</p>
<h1>Parki narodowe w województwie {e(label)}</h1>
<p class="lead">{len(parks)} z {total} parków narodowych Polski leżą w tym regionie.</p>
<ul class="tiles">{park_links(parks)}</ul>
</main>
</body>
</html>
"""


def static_pages() -> dict:
    """Служебные страницы: o-nas, kontakt, polityka-prywatnosci, ujawnienie-afiliacyjne, 404."""
    e = html.escape
    pages = {}

    def wrap(title: str, path: str, body: str, noindex: bool = False) -> str:
        robots = '<meta name="robots" content="noindex">' if noindex else ''
        return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{SITE_URL}/{path}">
<link rel="stylesheet" href="/style.css">
<title>{e(title)}</title>
{robots}
</head>
<body>
<header class="site"><a class="brand" href="/index.html">{SITE_NAME}</a>
<nav><a href="/index.html">Katalog</a></nav></header>
<main>
<p class="crumbs"><a href="/index.html">{SITE_NAME}</a> › {e(title)}</p>
<h1>{e(title)}</h1>
<div class="prose">
{body}
</div>
</main>
</body>
</html>
"""

    pages['o-nas.html'] = wrap('O nas', 'o-nas.html', f"""
<p>{SITE_NAME} — katalog parków narodowych w Polsce: podstawowe dane, dojazd i najbliższe parki.
Strona prowadzona przez niezależnego wydawcę; dane zbierane z otwartych źródeł (Wikipedia pl/en) i regularnie aktualizowane.</p>
<p>Metodologia: dane o parkach (powierzchnia, rok utworzenia, siedziba dyrekcji, współrzędne, status UNESCO, województwo)
pochodzą z artykułów Wikipedii i są opatrzone źródłem. Nie jesteśmy oficjalnym serwisem parków narodowych.</p>
<p>Ostatnia aktualizacja: {UPDATED}.</p>
""")

    pages['kontakt.html'] = wrap('Kontakt', 'kontakt.html', """
<p>Kontakt w sprawach treści, korekt danych i współpracy:</p>
<ul>
<li>E-mail: kontakt@example.pl (do podmiany na adres w domenie po zakupie)</li>
<li>Poprawki danych: wskaż nazwę parku i co jest nieaktualne.</li>
</ul>
""")

    pages['polityka-prywatnosci.html'] = wrap('Polityka prywatności', 'polityka-prywatnosci.html', """
<p>Serwis nie wymaga zakładania konta i nie zbiera danych osobowych w formularzach.
Hosting może zapisywać techniczne logi serwera (adres IP, User-Agent, data zapytania), które są przechowywane
krótko i wykorzystywane wyłącznie do bezpieczeństwa i diagnostyki.</p>
<p>Cookies: strona nie ustawia własnych plików cookie do śledzenia. Jeśli zostanie podłączona analityka
(narzędzie bez cookies) lub linki afiliacyjne, informacja zostanie tu zaktualizowana z odpowiednimi odnośnikami.
Linki afiliacyjne mogą ustawiać cookies partnera zgodnie z polityką partnera.</p>
<p>Prawa osób, których dane dotyczą (RODO/GDPR): dostęp, sprostowanie, usunięcie, sprzeciw.
Kontakt: kontakt@example.pl. Podstawa prawna: art. 6 ust. 1 lit. f RODO (prawnie uzasadniony interes: bezpieczeństwo serwisu).</p>
""")

    pages['ujawnienie-afiliacyjne.html'] = wrap('Ujawnienie afiliacyjne', 'ujawnienie-afiliacyjne.html', """
<p>Na stronie mogą pojawiać się linki afiliacyjne do serwisów rezerwacji noclegów, biletów i wynajmu aut
(np. Booking.com, GetYourGuide, DiscoverCars). Jeśli dokonasz zakupu po kliknięciu, możemy otrzymać prowizję
od partnera bez dodatkowych kosztów dla Ciebie.</p>
<p>Wszystkie linki afiliacyjne są oznaczane atrybutami rel="sponsored nofollow". Rekomendacje nie są opłacane
poza prowizją afiliacyjną, a treść strony nie jest kształtowana przez partnera.</p>
""")

    pages['404.html'] = wrap('Strona nie znaleziona', '404.html', """
<p>Nie ma takiej strony. <a href="/index.html">Wróć do katalogu parków</a>.</p>
""", noindex=True)
    return pages


def main() -> int:
    parks = load_parks()
    groups = group_by_voivodeship(parks)
    (DIST / 'park').mkdir(parents=True, exist_ok=True)
    (DIST / 'woj').mkdir(parents=True, exist_ok=True)
    for name, content in static_pages().items():
        (DIST / name).write_text(content, encoding='utf-8')
    (DIST / 'style.css').write_text((ASSETS / 'style.css').read_text(encoding='utf-8'), encoding='utf-8')
    for p in parks:
        (DIST / 'park' / f'{slug(p["name_en"])}.html').write_text(page(p, parks, groups), encoding='utf-8')
    for v, ps in groups.items():
        (DIST / 'woj' / f'{v}.html').write_text(voiv_page(v, ps, len(parks)), encoding='utf-8')

    cards = ''.join(
        f'<li><a href="park/{slug(p["name_en"])}.html"><span class="name">{html.escape(p["name_en"])}</span>'
        f'<span class="meta">{html.escape(p["seat"])} · {html.escape(p["area_km2"])} km²</span></a></li>'
        for p in parks
    )
    region_cards = ''.join(
        f'<li><a href="woj/{v}.html"><span class="name">{html.escape(VOIV_LABEL.get(v, v))}</span>'
        f'<span class="meta">{len(ps)} parków</span></a></li>'
        for v, ps in groups.items()
    )
    (DIST / 'index.html').write_text(
        f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_NAME}</title>
<meta name="description" content="Katalog {len(parks)} parków narodowych w Polsce: mapa, dojazd, noclegi i wycieczki.">
<link rel="canonical" href="{SITE_URL}/">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="site"><a class="brand" href="index.html">{SITE_NAME}</a>
<nav><a href="o-nas.html">O nas</a><a href="kontakt.html">Kontakt</a></nav></header>
<main>
<h1>Parki narodowe w Polsce</h1>
<p class="lead">{len(parks)} parków narodowych: <span class="mark">dane, dojazd i najbliższe parki</span> w jednym katalogu.</p>
<h2>Województwa</h2>
<ul class="tiles">{region_cards}</ul>
<h2>Wszystkie parki</h2>
<ul class="tiles">{cards}</ul>
</main>
<footer class="site"><p><a href="o-nas.html">O nas</a> · <a href="kontakt.html">Kontakt</a> ·
<a href="polityka-prywatnosci.html">Polityka prywatności</a> ·
<a href="ujawnienie-afiliacyjne.html">Ujawnienie afiliacyjne</a></p></footer>
</body></html>""",
        encoding='utf-8',
    )
    urls = [f'{SITE_URL}/'] + \
        [f'{SITE_URL}/park/{slug(p["name_en"])}.html' for p in parks] + \
        [f'{SITE_URL}/woj/{v}.html' for v in groups] + \
        [f'{SITE_URL}/{p}' for p in ('o-nas.html', 'kontakt.html', 'polityka-prywatnosci.html', 'ujawnienie-afiliacyjne.html')]
    (DIST / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls)
        + '</urlset>\n',
        encoding='utf-8',
    )
    (DIST / 'robots.txt').write_text(
        f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n', encoding='utf-8'
    )
    # Cloudflare Pages: security-заголовки; pages.dev-превью не индексируем
    (DIST / '_headers').write_text(
        '/*\n'
        '  X-Content-Type-Options: nosniff\n'
        '  Referrer-Policy: strict-origin-when-cross-origin\n'
        '  X-Frame-Options: SAMEORIGIN\n', encoding='utf-8'
    )
    print(f'built {len(parks)} park pages + {len(groups)} region hubs + index + sitemap + robots -> {DIST}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
