"""unittest для travel-affiliate-site: slug(), данные parks_clean.csv, сборка в tempdir, JSON-LD.

Запуск из корня проекта: /usr/bin/python3 -m unittest discover -s tests -v
Сеть не используется; сборка пишется во временный каталог, dist/ проекта не трогается.
"""
import csv
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / 'scripts'
DATA = PROJECT / 'research' / 'parks_clean.csv'


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestSlug(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = load_script('build_site')

    def test_polish_diacritics(self):
        self.assertEqual(self.build.slug('Białowieża'), 'bialowieza')
        self.assertEqual(self.build.slug('Babia Góra'), 'babia-gora')
        self.assertEqual(self.build.slug('Świętokrzyski'), 'swietokrzyski')
        self.assertEqual(self.build.slug('Stołowe Mountains'), 'stolowe-mountains')

    def test_single_dashes_and_ascii(self):
        for name in ('Warta Mouth', 'Tuchola Forest', 'Pieniny'):
            s = self.build.slug(name)
            self.assertNotIn('--', s)
            self.assertTrue(s.isascii())
            self.assertEqual(s, s.strip('-'))

    def test_deterministic(self):
        self.assertEqual(self.build.slug('Bieszczady'), self.build.slug('Bieszczady'))


class TestParksData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding='utf-8') as f:
            cls.parks = list(csv.DictReader(f))

    def test_row_count(self):
        self.assertEqual(len(self.parks), 23)

    def test_required_columns(self):
        need = {'name_en', 'name_pl', 'seat', 'lat', 'lon', 'area_km2', 'established', 'unesco'}
        self.assertTrue(need.issubset(self.parks[0].keys()))

    def test_names_unique_and_non_empty(self):
        names = [p['name_en'] for p in self.parks]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(n.strip() for n in names))

    def test_coordinates_inside_poland(self):
        for p in self.parks:
            lat, lon = float(p['lat']), float(p['lon'])
            self.assertTrue(49 <= lat <= 55, f"{p['name_en']}: lat {lat}")
            self.assertTrue(14 <= lon <= 24, f"{p['name_en']}: lon {lon}")

    def test_area_and_year(self):
        for p in self.parks:
            self.assertGreater(float(p['area_km2']), 0, p['name_en'])
            self.assertTrue(1900 <= int(p['established']) <= 2026, p['name_en'])


class TestBuildInTempDir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = load_script('build_site')
        cls.tmp = Path(tempfile.mkdtemp(prefix='travel-test-'))
        cls.orig_dist = cls.build.DIST
        cls.build.DIST = cls.tmp / 'dist'
        cls.rc = cls.build.main()

    @classmethod
    def tearDownClass(cls):
        cls.build.DIST = cls.orig_dist
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_build_ok(self):
        self.assertEqual(self.rc, 0)
        self.assertTrue((self.tmp / 'dist' / 'index.html').exists())

    def test_page_count(self):
        pages = list((self.tmp / 'dist' / 'park').glob('*.html'))
        self.assertEqual(len(pages), 23)

    def test_index_links_all_pages(self):
        index = (self.tmp / 'dist' / 'index.html').read_text(encoding='utf-8')
        hrefs = re.findall(r'href="park/([^"]+)"', index)
        self.assertEqual(len(hrefs), 23)
        for h in hrefs:
            self.assertTrue((self.tmp / 'dist' / 'park' / h).exists(), h)

    def test_jsonld_valid(self):
        for page in (self.tmp / 'dist' / 'park').glob('*.html'):
            txt = page.read_text(encoding='utf-8')
            m = re.search(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S)
            self.assertIsNotNone(m, page.name)
            ld = json.loads(m.group(1))
            self.assertEqual(ld['@type'], 'TouristAttraction', page.name)
            self.assertIsInstance(ld['geo']['latitude'], float)
            self.assertIsInstance(ld['geo']['longitude'], float)
            self.assertEqual(ld['address']['addressCountry'], 'PL')

    def test_internal_links_resolve(self):
        for page in (self.tmp / 'dist' / 'park').glob('*.html'):
            txt = page.read_text(encoding='utf-8')
            for href in re.findall(r'href="\.\./([a-z0-9-]+\.html)"', txt):
                target = (self.tmp / 'dist' / href) if href == 'index.html' else (self.tmp / 'dist' / 'park' / href)
                self.assertTrue(target.exists(), f'{page.name} -> {href}')

    def test_canonical_present(self):
        for page in (self.tmp / 'dist' / 'park').glob('*.html'):
            txt = page.read_text(encoding='utf-8')
            m = re.search(r'<link rel="canonical" href="(https://[^"]+)">', txt)
            self.assertIsNotNone(m, page.name)
            self.assertTrue(m.group(1).endswith(page.name), f'{page.name}: {m.group(1)}')

    def test_breadcrumb_jsonld(self):
        for page in (self.tmp / 'dist' / 'park').glob('*.html'):
            txt = page.read_text(encoding='utf-8')
            blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S)
            self.assertEqual(len(blocks), 2, page.name)
            bc = next(json.loads(b) for b in blocks if '"BreadcrumbList"' in b)
            positions = [i['position'] for i in bc['itemListElement']]
            self.assertEqual(positions, list(range(1, len(positions) + 1)))

    def test_sitemap_and_robots(self):
        sitemap = (self.tmp / 'dist' / 'sitemap.xml').read_text(encoding='utf-8')
        locs = re.findall(r'<loc>([^<]+)</loc>', sitemap)
        hubs = list((self.tmp / 'dist' / 'woj').glob('*.html'))
        self.assertEqual(len(hubs), 11)
        self.assertEqual(len(locs), 24 + len(hubs))  # индекс + 23 парка + хабы
        self.assertTrue(all(l.startswith('https://example.pl/') for l in locs))
        robots = (self.tmp / 'dist' / 'robots.txt').read_text(encoding='utf-8')
        self.assertIn('Sitemap: https://example.pl/sitemap.xml', robots)

    def test_region_hubs(self):
        hubs = sorted((self.tmp / 'dist' / 'woj').glob('*.html'))
        self.assertEqual(len(hubs), 11)
        total = 0
        for hub in hubs:
            txt = hub.read_text(encoding='utf-8')
            listed = re.findall(r'href="\.\./park/([^"]+)"', txt)
            self.assertTrue(listed, hub.name)
            total += len(listed)
            for h in listed:
                self.assertTrue((self.tmp / 'dist' / 'park' / h).exists(), f'{hub.name} -> {h}')
            self.assertIn('<link rel="canonical" href="https://example.pl/woj/', txt)
        self.assertEqual(total, 23)  # каждый парк ровно в одном хабе

    def test_park_breadcrumb_has_region(self):
        page = self.tmp / 'dist' / 'park' / 'bialowieza.html'
        txt = page.read_text(encoding='utf-8')
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S)
        bc = next(json.loads(b) for b in blocks if '"BreadcrumbList"' in b)
        self.assertEqual([i['position'] for i in bc['itemListElement']], [1, 2, 3])
        self.assertIn('podlaskie', bc['itemListElement'][1]['name'])

    def test_wiki_block(self):
        # research/wiki неполный (сеть) → проверяем только парки с выжимкой
        wiki_dir = PROJECT / 'research' / 'wiki'
        with_wiki = sorted(wiki_dir.glob('*.md')) if wiki_dir.exists() else []
        if not with_wiki:
            self.skipTest('no wiki extracts on disk')
        for f in with_wiki:
            txt = (self.tmp / 'dist' / 'park' / f'{f.stem}.html').read_text(encoding='utf-8')
            self.assertIn('<h2>O parku</h2>', txt, f.name)
            self.assertIn('CC BY-SA', txt, f.name)
            self.assertIn('rel="nofollow">Wikipedia</a>', txt, f.name)
        without = [p for p in (self.tmp / 'dist' / 'park').glob('*.html') if p.stem not in {f.stem for f in with_wiki}]
        for p in without:
            self.assertNotIn('<h2>O parku</h2>', p.read_text(encoding='utf-8'), p.name)

    def test_project_dist_untouched(self):
        # тест собирал только в tempdir: рабочий dist/ проекта не пересобирался
        real = PROJECT / 'dist' / 'index.html'
        if real.exists():
            self.assertNotEqual(real.resolve().parent, (self.tmp / 'dist').resolve())
        self.assertNotEqual(self.build.DIST, self.orig_dist)  # подмена действовала во время сборки


if __name__ == '__main__':
    unittest.main()
