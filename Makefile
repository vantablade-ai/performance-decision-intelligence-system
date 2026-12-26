VENV ?= .venv
PYTHON ?= python3
PY = $(VENV)/bin/python
.PHONY: install demo test eval check run
install:
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -r requirements-dev.txt
demo:
	$(PY) -m engine.demo
eval:
	$(PY) -m engine.evaluation
test:
	PDIE_PROVIDER=mock $(PY) -m pytest
check:
	$(VENV)/bin/ruff check .
	$(VENV)/bin/ruff format --check .
	$(PY) -m compileall -q engine scripts tests
	PDIE_PROVIDER=mock $(PY) -m pytest
run:
	$(PY) -m uvicorn engine.api:app --host 127.0.0.1 --port 8000

.PHONY: investigation-demo investigation-eval investigation-eval-live investigation-smoke install-live investigation-holdout investigation-holdout-live
investigation-demo:
	$(PY) -m engine.investigation.evaluation demo
investigation-eval:
	$(PY) -m engine.investigation.evaluation offline --check-summary
install-live:
	$(PY) -m pip install -r requirements-openai.txt
investigation-holdout:
	$(PY) -m engine.investigation.evaluation offline --holdout
investigation-holdout-live:
	@test "$(AUTHORIZE_PAID)" = yes
	$(PY) -m engine.investigation.evaluation live --holdout --authorize-paid --output live-results/$@
investigation-smoke investigation-eval-live:
	@test "$(AUTHORIZE_PAID)" = yes
	$(PY) -m engine.investigation.evaluation $(if $(filter investigation-smoke,$@),smoke,live) --authorize-paid --output live-results/$@

.PHONY: browser-smoke
browser-smoke:
	PDIE_PROVIDER=mock $(PY) -m scripts.browser_smoke
