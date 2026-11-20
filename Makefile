PYTHON := uv run python
MAP ?= maps/easy/01_linear_path.txt

install:
	uv sync

run:
	$(PYTHON) main.py $(MAP) --visual

debug:
	$(PYTHON) -m pdb main.py $(MAP)

clean:
	find . -type d \( -name "__pycache__" -o -name ".mypy_cache" -o -name ".ruff_cache" \) -prune -exec rm -rf {} +

fclean: clean
	rm -rf .venv .cache

lint:
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	uv run flake8 .
	uv run mypy . --strict


.PHONY: install run debug clean fclean lint lint-strict
