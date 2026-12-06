PROJECT ?= dw735_magnetic_dust_adapter

.PHONY: setup test list build clean

setup:
	uv sync

test:
	uv run pytest -v

list:
	uv run modeling list

build:
	uv run modeling build $(PROJECT)

clean:
	rm -rf dist .pytest_cache .ruff_cache
