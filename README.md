# Travel Affiliate Site

Тревел-аффилиат сайт по материалам канала @tr34aff (разноязычный бурж-SEO, партнёрки GYG/Tiqets/LocalRent, статика на Cloudflare Pages).

## База знаний (vault)

- `/root/obsidian/tldr/бизнес/07 Сайты и SEO/SEO/tr34aff-travel-affiliate-channel-2026-12-17.md` — весь канал (40 сообщений через pyrogram): концепт ниши, Tier-1 языки, сезонность, партнёрки, дроп-домены, атрибуция.
- `/root/obsidian/tldr/бизнес/07 Сайты и SEO/SEO/tr34aff-chat-2026-12-18.md` — чат при канале (92 сообщения): WP→статика на CF Pages по API, .ru домены, дейтинг-провал, сезонность.
- `/root/obsidian/tldr/бизнес/07 Сайты и SEO/SEO/travel-affiliate-site-models-2026-12-17.md` — 8 кейсов сайтов, 6 моделей, матрица офферов.
- Стек: `seo-stack` → `marketing/seo` (`pseo_schema.md`, `international-seo.md`, `ai-sites-affiliate-pipeline.md`).

## Выбранный флоу (по гайдам)

1. Оффер сначала: подключиться к партнёрке, которой не хватает в сети Travelpayouts (иначе трафик без рефок).
2. Ниша + язык: разноязычный тревел (FR/IT/ES/PL/PT/NL/DE под Tier-1), не внутренний туризм.
3. Сезонный календарь спроса по DataForSEO → запуск заранее под пик.
4. Домен: найденный рабочий паттерн (EMD-новорег) или дроп с историей.
5. Статика + Cloudflare Pages; заливка по API Token, без ручного кабинета.
6. Рефки через API Travelpayouts, hreflang со страницы, sub_id на каждый язык.
7. Атрибуция: Sub ID + собственный трекер кликов, доход считать по факту броней.

## Статус

- [x] Выбрана связка №1: нацпарки Польши, язык PL (`research/shortlist-niches.md`)
- [ ] Подключить оффер (партнёрка) ← ссылки пока плейсхолдеры `#`
- [ ] Найти домен
- [x] Собрать каркас статики ← `scripts/build_site.py`, 23 страницы + индекс в `dist/`
- [x] Первые страницы ← данные `research/parks_clean.csv` (23 парка, Wikipedia), страница = 1 тип шаблона с JSON-LD TouristAttraction

## Скрипты

- `scripts/collect_parks.py` — вытягивает таблицу 23 парков из Wikipedia в `research/parks.csv`.
- `scripts/normalize_parks.py` — чистит имена, координаты, площадь, год → `research/parks_clean.csv`.
- `scripts/build_site.py` — собирает `dist/` (PL, JSON-LD, блоки «как добраться» и «что дальше» под офферы).

Прогон: `python3 scripts/collect_parks.py && python3 scripts/normalize_parks.py && python3 scripts/build_site.py`

## Правила

- Без платных действий, публикаций и новых аккаунтов без ок владельца.
- Секреты (API-ключи партнёрок) — только в env, не в репозиторий.
