.PHONY: test run clean install

PYTHON ?= python3
export PYTHONPATH := src:$(PYTHONPATH)

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest tests/ -v

# Example: make run IN=examples/server.conf OUT=out.json
run:
	@if [ -z "$(IN)" ] || [ -z "$(OUT)" ]; then \
		echo "Usage: make run IN=input.conf OUT=output.json"; \
		exit 1; \
	fi
	./run.sh -o $(OUT) < $(IN)

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	rm -f *.json
