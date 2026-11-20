PYTHON := uv run PYTHON

install:
	uv sync

run:
	$(PYTHON) main.py

debug:
	$(PYTHON) -m pdb main.py

clean:
	find . -type d \( -name "__pycache__" -o -name ".mypy_cache" -o -name ".ruff_cache" -o -name ".cache" \) -prune -exec rm -rf {} +

fclean: clean
	rm -rf .venv

lint:
	uv run flake8 .
	uv run mypy .

lint-strict:
	uv run flake8 .
	uv run mypy --strict .


.PHONY: install run debug clean fclean lint lint-strict
