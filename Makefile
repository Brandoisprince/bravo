PY      ?= python3
VENV    := .venv
BIN     := $(VENV)/bin
IMAGE   ?= bravo-sandbox:latest

.PHONY: help up down venv test run web doctor worker brief status release publish clean

help:
	@echo "make up      build the isolated sandbox image (needs Docker; skipped if unavailable)"
	@echo "make venv    create .venv and install bravo + dev deps"
	@echo "make test    run the offline test suite (no API key, no cost)"
	@echo "make run     chat with the Director"
	@echo "make web     phone screen (open the printed link on your phone)"
	@echo "make doctor  check credentials, sandbox, hardware"
	@echo "make worker  run scheduled objectives in the foreground"
	@echo "make brief   print the last-24h briefing"

up:
	@mkdir -p data
	@if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then \
		echo "building sandbox image $(IMAGE)"; \
		docker build -q -t $(IMAGE) sandbox/ && echo "sandbox: docker (isolated, no network)"; \
	else \
		echo "⚠  Docker daemon not reachable: agent code will run in subprocess mode"; \
		echo "   (time/memory caps only, same user, network reachable). Start Docker and"; \
		echo "   re-run 'make up' for real isolation."; \
	fi

down:
	-@docker image rm $(IMAGE) >/dev/null 2>&1 && echo "removed $(IMAGE)" || true

STAMP   := $(VENV)/.installed

# Reinstall only when pyproject.toml changes (code is installed editable).
$(STAMP): pyproject.toml
	@test -x $(BIN)/python || $(PY) -m venv $(VENV)
	@$(BIN)/pip install -q --disable-pip-version-check --upgrade pip
	@$(BIN)/pip install -q --disable-pip-version-check -e '.[dev]' 2>&1 | grep -v -i -e warning -e '^ *$$' -e '\*\*\*' -e '!!' -e 'careful with folders' -e 'name as your package' -e 'take precedence' -e 'WheelFile' || true
	@$(BIN)/python -c 'import bravo, anthropic' && touch $@
	@echo "venv ready: $(VENV)"

venv: $(STAMP)

test: venv
	$(BIN)/python -m pytest -q

run: venv
	$(BIN)/bravo chat

web: venv
	$(BIN)/bravo web

doctor: venv
	$(BIN)/bravo doctor

worker: venv
	$(BIN)/bravo worker

brief: venv
	@$(BIN)/bravo brief

status: venv
	@$(BIN)/bravo status

release: test
	$(BIN)/python release/check_js.py
	$(BIN)/python release/build.py --notes "$(NOTES)"

# release + push: every BRAVO picks the new build up from GitHub within 6 hours
publish: release
	git add updates bravo/__init__.py
	git commit -m "Release build $$(sed -n 's/^BUILD = \([0-9]*\).*/\1/p' bravo/__init__.py): $(NOTES)" || true
	git push origin HEAD:main

clean:
	rm -rf $(VENV) .pytest_cache *.egg-info dist
