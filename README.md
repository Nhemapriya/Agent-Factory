# Agent Factory

An agent that designs, tests and ships other agents, on Google Cloud.

You describe the agent you need in plain English. The factory turns the request into a structured spec, checks
the spec, generates a standard ADK project from a template, evaluates it, and deploys it to Cloud Run **only if it
passes**. Every agent comes out the same shape, with tests, using only tools you have approved.

**Stack:** [Agent Development Kit (ADK)](https://google.github.io/adk-docs/) · Gemini on Vertex AI · Cloud Run ·
Cloud Storage (Cloud Build and Artifact Registry are used automatically by the deploy).


## Architecture

```
            plain-English request
                     │
┌────────────────────▼─────────────────────────────────────────────────────────┐
│ Factory agent (ADK LlmAgent, Gemini)                                          │
│                                                                               │
│  1 Design ──► 2 Review ──► 3 Generate ──► 4 Evaluate ──► 5 Ship               │
│  Gemini       plain-code    Jinja          ADK eval,       adk deploy         │
│  structured   rules on      template →     LLM judge,      cloud_run          │
│  output →     the spec      ADK project    pass threshold  (only if passed)   │
│  AgentSpec        │                              │                            │
│                   └─► REJECTED: questions        └─► FAILED: blocked          │
│                       back to the requester          (optional fix round)     │
└──────────┬────────────────────────────────────────────────────┬──────────────┘
           │ every step, pass or fail                           │
┌──────────▼──────────────────────────┐        ┌────────────────▼──────────────┐
│ Cloud Storage                        │        │ Cloud Run: one private        │
│ knowledge/<collection>/  (agent docs)│◄───────│ service per agent, its own    │
│ specs/<agent>/v<N>/spec.json         │  reads │ service account               │
│ evals/<agent>/v<N>/report.json       │        └───────────────────────────────┘
│ registry.json  (what exists, status) │
└──────────────────────────────────────┘
```

### The five stations

| # | Station | Code | What it does |
|---|---|---|---|
| 1 | **Design** | `factory/designer.py` | Gemini fills an `AgentSpec` (Pydantic) with structured output: purpose, users, instruction, tools, knowledge collection, test cases and a clarity score. |
| 2 | **Review** | `factory/spec.py` → `review()` | Deterministic rules, no LLM: clarity ≥ 4/5, ≥ 2 acceptance examples from the requester, ≥ 3 test cases, valid name, tools and knowledge that match. A failing spec is sent back with open questions. |
| 3 | **Generate** | `factory/generator.py`, `templates/` | Renders a standard ADK project into `agents/<name>/` and vendors in only the library tools it uses, so it deploys on its own. |
| 4 | **Evaluate** | `factory/evaluator.py` | Runs ADK eval on the generated evalset (`final_response_match_v2`, Gemini as judge). A case passes at ≥ 0.6; the agent passes when ≥ 80% of cases pass. |
| 5 | **Ship** | `factory/deployer.py` | `adk deploy cloud_run` with a dedicated service account, private by default. Refuses to run unless that exact version passed. |

`factory/registry.py` writes every spec, report and status to Cloud Storage. `factory/pipeline.py` exposes the
stations as tools; `studio/agent_factory/` wraps them in the factory agent you chat with.

### Design choices

- **Constrain, don't generate.** The factory composes approved parts. `ToolName` in `factory/spec.py` is a `Literal`,
  so Gemini cannot pick a tool that isn't in `tool_library/`. New tools are written and reviewed by people.
- **Two gates.** A vague request produces easy tests that would grade themselves, so it is stopped at design review,
  before any eval runs.
- **Tests come from the requester.** Their examples become test cases, plus one out-of-scope check written by the factory.
- **Everything is versioned.** Each run of a request creates `v<N>`; rejected designs are recorded too.

It maps to Google Cloud's agent design patterns: a **sequential** line with a **review-and-critique** gate, optional
**iterative refinement** (`FIX_LOOP=1`), and **human-in-the-loop** approval in production
([Architecture Center](https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system)).

## Quick start

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), the gcloud CLI, and a Google Cloud project with billing.

```bash
gcloud auth login && gcloud auth application-default login
cp .env.example .env          # set PROJECT_ID, REGION, BUCKET
uv sync
make setup                    # enable APIs, create the bucket, upload knowledge/
make test                     # unit tests, no cloud calls
make local                    # factory chat at http://localhost:8000 → pick "agent_factory"
```

In the chat, paste a request, for example the contents of `demo_specs/a_incident_triage.md`. Or run the line from
the terminal:

```bash
uv run python -m factory.cli build demo_specs/a_incident_triage.md            # design → review → generate → eval
uv run python -m factory.cli build demo_specs/a_incident_triage.md --deploy   # ...and ship if it passed
make status AGENT=incident_triage     # deploy status and URL
make open AGENT=incident_triage       # open the shipped agent at http://localhost:8090 (authenticated proxy)
make registry                         # everything the factory has built
```

Run `make help` for all commands.

## Writing a request

A good request says what the agent does, for whom, which knowledge to use, and gives **at least two examples of a
good answer**. Without examples the request is rejected, because there is nothing to test against.

```text
Request from: Finance team
Agent name: travel_expense_assistant

Answer employees' travel and expense questions from our policy, and say which section the answer comes from.
Don't make up limits. If the policy doesn't cover it, say so and point to Finance.

Examples of what good looks like:
- "Can I expense a ₹6,000 per night hotel in Mumbai?" -> Not in full: the metro limit is ₹5,000 per night ... (Hotels)
- "Can I fly business class to Singapore? It's 5 hours." -> No. Business class is only for flights over 8 hours ... (Flights)
```

## Extending it

| To… | Do this |
|---|---|
| **Add a tool** | Add a function with a clear docstring to `tool_library/`, add its name to `ToolName` in `factory/spec.py`, add a unit test in `tests/`, and get it reviewed. |
| **Add a knowledge collection** | Put markdown files in `knowledge/<collection>/`, add the name to `Collection` in `factory/spec.py`, and run `make seed`. |
| **Change what every agent looks like** | Edit `templates/*.j2` (logging, model settings, README). Every newly generated agent picks it up. |
| **Tighten or relax the gates** | Change `CASE_THRESHOLD` / `PASS_RATE` in `.env`, or the rules in `review()` in `factory/spec.py`. |
| **Change models** | `DESIGNER_MODEL`, `AGENT_MODEL` and `JUDGE_MODEL` in `.env`. |
| **Let it fix failures** | `FIX_LOOP=1`: on a failed eval, the factory rewrites the instruction once as a new version and re-tests. |

## Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `PROJECT_ID`, `REGION` | – | Where everything is created |
| `BUCKET` | `agent-factory-<project>` | Knowledge docs, specs, eval reports, registry |
| `GOOGLE_CLOUD_LOCATION` | `global` | Vertex AI location for Gemini |
| `DESIGNER_MODEL` | `gemini-3.1-pro-preview` | Writes the AgentSpec |
| `AGENT_MODEL` | `gemini-3.5-flash` | Factory chat and generated agents |
| `JUDGE_MODEL` | `gemini-3.5-flash` | ADK eval judge |
| `CASE_THRESHOLD` | `0.6` | Judge score a test case needs to pass |
| `PASS_RATE` | `0.8` | Share of cases that must pass to ship |
| `FIX_LOOP` | `0` | `1` enables one automatic fix round |
| `KNOWLEDGE_LOCAL_DIR` | – | Read knowledge from local files instead of Cloud Storage (offline use) |

## Project layout

```
factory/        the line: designer, spec + review gate, generator, evaluator, deployer, registry, pipeline, cli
studio/         the factory as an ADK agent (adk web)
tool_library/   approved tools: search_docs, classify_severity, calculate, get_current_date
templates/      Jinja templates for every generated agent
knowledge/      knowledge collections, uploaded to gs://<bucket>/knowledge/
demo_specs/     example requests
agents/         generated output (gitignored)
infra/          setup, seed, reset, teardown
tests/          unit tests (tool library, review gate)
```

## Security

- Each shipped agent runs as its own service account with `roles/aiplatform.user` and **read-only** access to the
  bucket. For production, scope it further (one bucket per agent or prefix-level access).
- Services are deployed with `--no-allow-unauthenticated`; `make open` uses an authenticated local proxy.
- Generated agents never contain secrets. Tools that need keys should read them from Secret Manager at runtime.
- The factory cannot add tools or run generated code outside the eval.

## Taking it to production

This repo is deliberately small. A production factory adds: specs in Git with pull-request review · Cloud Build
triggers that run the line on every change · human approval before prod · Artifact Registry + Cloud Deploy for staged
rollout · Cloud Run or Vertex AI Agent Runtime · a registry in Firestore or BigQuery · eval datasets in BigQuery and
the Gen AI evaluation service · Cloud Logging, Trace and Monitoring · IAP, VPC Service Controls and Model Armor ·
budgets and per-agent cost labels · an owner and review process for every tool.

## Cleanup

```bash
make reset      # delete specs/, evals/, registry.json and generated code (asks first; keeps knowledge and services)
make teardown   # delete the Cloud Run services and service accounts labelled app=agent-factory (asks first)
```

## References

- [Choose a design pattern for your agentic AI system](https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system), Google Cloud Architecture Center
- [Single-agent AI system using ADK and Cloud Run](https://docs.cloud.google.com/architecture/single-agent-ai-system-adk-cloud-run)
- [ADK: evaluate agents](https://google.github.io/adk-docs/evaluate/) · [ADK: deploy to Cloud Run](https://google.github.io/adk-docs/deploy/cloud-run/)
- [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents), Anthropic (evaluator-optimizer)
- [Guidance for Building an Agentic AI Factory on Amazon Bedrock AgentCore](https://docs.aws.amazon.com/solutions/building-an-agentic-ai-factory-on-amazon-bedrock-agentcore/)
