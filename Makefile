# Agent Factory: every command you need. Run `make help`.
-include .env
export
REGION ?= asia-south1
A := demo_specs/a_incident_triage.md
B := demo_specs/b_travel_expense.md
C := demo_specs/c_vague.md

.PHONY: help setup seed local agents build-a build-b build-c build-all deploy status open registry reset teardown test

help:      ## Show this list
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup:     ## One time: enable APIs, create the bucket, upload the knowledge docs
	bash infra/setup.sh

seed:      ## Re-upload the knowledge docs to gs://$(BUCKET)/knowledge/
	uv run python infra/seed.py

local:     ## THE DEMO: chat with the factory in the ADK web UI (http://localhost:8000)
	uv run adk web studio

agents:    ## Chat with the generated agents locally (http://localhost:8001)
	uv run adk web --port 8001 agents

build-a:   ## Run spec A (incident triage) through the line without the UI
	uv run python -m factory.cli build $(A)
build-b:   ## Run spec B (travel & expense) through the line without the UI
	uv run python -m factory.cli build $(B)
build-c:   ## Run spec C (the vague one) through the line: it must be rejected
	uv run python -m factory.cli build $(C)
build-all: build-a build-b build-c ## A, B and C in a row (rehearsal)

deploy:    ## Ship an agent that passed its gate: make deploy AGENT=incident_triage
	uv run python -c "import sys,json; sys.path.insert(0,'.'); from factory import pipeline; print(json.dumps(pipeline.deploy_agent('$(AGENT)'), indent=2))"

status:    ## Deploy status + URL: make status AGENT=incident_triage
	uv run python -m factory.cli status $(AGENT)

open:      ## Open a shipped agent's web UI at http://localhost:8090: make open AGENT=incident_triage
	gcloud run services proxy $(subst _,-,$(AGENT)) --region=$(REGION) --project=$(PROJECT_ID) --port=8090

registry:  ## Print the registry (gs://$(BUCKET)/registry.json)
	uv run python -m factory.registry

test:      ## Unit tests for the tool library and the design-review gate (no cloud calls)
	uv run python -m pytest -q tests

reset:     ## Fresh demo: clear the registry, specs, evals and local state (asks first; keeps knowledge + services)
	bash infra/reset.sh

teardown:  ## Delete the Cloud Run services and agent SAs this factory created (asks first)
	bash infra/teardown.sh
