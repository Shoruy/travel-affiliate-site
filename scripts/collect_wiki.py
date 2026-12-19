"""Забирает краткое описание каждого парка из польской Wikipedia (API extract).

Пишет research/wiki/<slug>.md: первые 2–3 предложения ввода статьи + URL источника.
Текст переиспользуется на страницах парков как короткая цитата с атрибуцией
(Wikipedia, CC BY-SA), а не как основной контент.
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
OUT = ROOT / 'research' / 'wiki'
UA = {'User-Agent': 'travel-affiliate-research/0.1 (personal project)'}


def slug(name: str) -> str:
    repl = {'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z'}
    s = name.lower()
    for k, v in repl.items():
        s = s.replace(k, v)
    out, prev = [], False
    for ch in s:
        if ch.isalnum() and ch.isascii():
            out.append(ch); prev = False
        elif not prev:
            out.append('-'); prev = True
    return ''.join(out).strip('-')


def fetch_extract(title: str, attempts: int = 4) -> str:
    """REST summary-эндпоинт: меньше отдаёт 429, чем action=query&prop=extracts."""
    url = 'https://pl.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(title.replace(' ', '_'))
    for n in range(attempts):
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode('utf-8'))
            return data.get('extract', '')
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == attempts - 1:
                raise
            time.sleep(15 * (n + 1))
    return ''


def to_markdown(title: str, extract: str) -> str:
    sentences = [s.strip() for s in extract.split('. ') if s.strip()]
    short = '. '.join(sentences[:3]).strip()
    if short and not short.endswith('.'):
        short += '.'
    url = 'https://pl.wikipedia.org/wiki/' + urllib.parse.quote(title.replace(' ', '_'))
    return f'---\nsource: "{url}"\nlicense: "CC BY-SA 4.0 (Wikipedia)"\n---\n\n{short}\n'


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with SRC.open(encoding='utf-8') as f:
        parks = list(csv.DictReader(f))
    ok = skipped = 0
    for p in parks:
        out_file = OUT / f'{slug(p["name_en"])}.md'
        if out_file.exists():  # идемпотентно: докачиваем только недостающее
            skipped += 1
            continue
        # имя статьи в pl-wiki = name_pl («X Park Narodowy» или «Park Narodowy „X”»)
        title = p['name_pl']
        try:
            extract = fetch_extract(title)
        except urllib.error.HTTPError as e:
            print('HTTP', e.code, '->', title)
            continue
        if not extract.strip():
            print('EMPTY:', p['name_pl'], '->', title)
            continue
        out_file.write_text(to_markdown(title, extract), encoding='utf-8')
        ok += 1
        time.sleep(5)
    print(f'saved {ok}, already had {skipped} -> {OUT}')
    return 0 if ok + skipped == len(parks) else 1


if __name__ == '__main__':
    sys.exit(main())
