"""Забирает по одному фото каждого парка из Wikimedia Commons.

Для статьи парка в pl-wiki берётся главное изображение (pageimages), затем через
Commons API метаданные (автор, лицензия, URL превью 800px). Фото скачивается
в assets/photos/<slug>.jpg, кредит пишется в research/photos.json.

Идемпотентно: уже скачанные файлы и записи пропускаются.
"""
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'research' / 'parks_clean.csv'
OUT_JSON = ROOT / 'research' / 'photos.json'
OUT_DIR = ROOT / 'assets' / 'photos'
UA = {'User-Agent': 'travel-affiliate-research/0.1 (personal project)'}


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


def get_json(url: str, attempts: int = 4):
    for n in range(attempts):
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == attempts - 1:
                raise
            time.sleep(15 * (n + 1))
    return {}


def lead_image(title: str) -> str:
    params = urllib.parse.urlencode({
        'action': 'query', 'prop': 'pageimages', 'piprop': 'name', 'redirects': 1,
        'format': 'json', 'titles': title,
    })
    data = get_json(f'https://pl.wikipedia.org/w/api.php?{params}')
    page = next(iter(data.get('query', {}).get('pages', {}).values()), {})
    return page.get('pageimage', '')


def image_info(filename: str, width: int = 800) -> dict:
    params = urllib.parse.urlencode({
        'action': 'query', 'titles': f'File:{filename}', 'prop': 'imageinfo',
        'iiprop': 'url|extmetadata', 'iiurlwidth': width, 'format': 'json',
    })
    data = get_json(f'https://commons.wikimedia.org/w/api.php?{params}')
    page = next(iter(data.get('query', {}).get('pages', {}).values()), {})
    info = (page.get('imageinfo') or [{}])[0]
    meta = info.get('extmetadata') or {}

    def field(key: str) -> str:
        return (meta.get(key) or {}).get('value', '') or ''

    # Artist может содержать HTML-ссылки
    import re
    artist = re.sub(r'<[^>]+>', '', field('Artist')).strip()
    return {
        'url': info.get('thumburl') or info.get('url', ''),
        'file_page': info.get('descriptionurl', ''),
        'author': artist,
        'license': field('LicenseShortName'),
    }


def download(url: str, dest: Path):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    known = json.loads(OUT_JSON.read_text(encoding='utf-8')) if OUT_JSON.exists() else {}
    with SRC.open(encoding='utf-8') as f:
        parks = list(csv.DictReader(f))
    ok = skipped = failed = 0
    for p in parks:
        s = slug(p['name_en'])
        if s in known and (OUT_DIR / f'{s}.jpg').exists():
            skipped += 1
            continue
        try:
            fname = lead_image(p['name_pl'])
            if not fname:
                print('NO IMAGE:', p['name_pl'])
                failed += 1
                continue
            info = image_info(fname)
            if not info['url']:
                print('NO URL:', fname)
                failed += 1
                continue
            download(info['url'], OUT_DIR / f'{s}.jpg')
            known[s] = {'park': p['name_en'], 'source': fname, **info}
            OUT_JSON.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding='utf-8')
            ok += 1
            print('ok', s, info['license'])
            time.sleep(3)
        except urllib.error.HTTPError as e:
            print('HTTP', e.code, p['name_en'])
            failed += 1
            time.sleep(10)
    OUT_JSON.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'saved {ok}, already had {skipped}, failed {failed}, total {len(known)}')
    return 0 if ok + skipped == len(parks) else 1


if __name__ == '__main__':
    sys.exit(main())
