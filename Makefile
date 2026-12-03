.PHONY: build test check clean

build:
	python3 tools/build.py

test:
	python3 -m pytest

check: build test

clean:
	rm -rf .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
