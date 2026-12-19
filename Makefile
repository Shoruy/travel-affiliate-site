.PHONY: test build clean

PYTHON = /usr/bin/python3

# Формальная проверка: hermes verify авто-детектит `make test`.
test:
	$(PYTHON) -m unittest discover -s tests -v

build:
	$(PYTHON) scripts/collect_parks.py
	$(PYTHON) scripts/normalize_parks.py
	$(PYTHON) scripts/build_site.py

clean:
	rm -rf dist
