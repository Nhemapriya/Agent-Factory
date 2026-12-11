"""Step 2: generate. Render a standard ADK project for the spec from the templates."""

import json
import shutil
import uuid
from importlib.metadata import version as pkg_version

from google.adk.evaluation.eval_case import EvalCase, Invocation, SessionInput
from google.adk.evaluation.eval_set import EvalSet
from google.genai import types
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from tool_library import CATALOG

from . import config
from .spec import AgentSpec

_env = Environment(loader=FileSystemLoader(config.TEMPLATES_DIR), undefined=StrictUndefined,
                   keep_trailing_newline=True)
_env.filters["pyrepr"] = repr


def eval_criteria() -> dict:
    return {"criteria": {"final_response_match_v2": {
        "threshold": config.CASE_THRESHOLD,
        "judge_model_options": {"judge_model": config.JUDGE_MODEL, "num_samples": 3}}}}


def build_evalset(spec: AgentSpec) -> EvalSet:
    cases = []
    for i, t in enumerate(spec.test_cases, 1):
        cases.append(EvalCase(
            eval_id=f"case_{i}_{t.source}",
            conversation=[Invocation(
                invocation_id=str(uuid.uuid4()),
                user_content=types.Content(role="user", parts=[types.Part(text=t.prompt)]),
                final_response=types.Content(role="model", parts=[types.Part(text=t.expected_response)]))],
            session_input=SessionInput(app_name=spec.name, user_id="eval_user", state={}),
        ))
    return EvalSet(eval_set_id=f"{spec.name}_acceptance", name=f"{spec.display_name} acceptance tests",
                   eval_cases=cases)


def generate(spec: AgentSpec, version: int) -> dict:
    out = config.AGENTS_DIR / spec.name
    if out.exists():
        shutil.rmtree(out)  # generated output only: always rebuilt from the spec
    (out / "tools").mkdir(parents=True)
    ctx = {"spec": spec, "version": version, "model": config.AGENT_MODEL, "bucket": config.BUCKET,
           "catalog": CATALOG, "gcs_version": pkg_version("google-cloud-storage")}
    for tpl, name in [("agent.py.j2", "agent.py"), ("__init__.py.j2", "__init__.py"),
                      ("requirements.txt.j2", "requirements.txt"), ("README.md.j2", "README.md")]:
        (out / name).write_text(_env.get_template(tpl).render(**ctx))
    # vendor only the approved tool modules this agent uses, so it deploys on its own
    modules = {CATALOG[t]["module"] for t in spec.tools}
    (out / "tools" / "__init__.py").write_text("")
    for m in sorted(modules):
        shutil.copy(config.TOOL_LIBRARY_DIR / f"{m}.py", out / "tools" / f"{m}.py")
    (out / f"{spec.name}.evalset.json").write_text(build_evalset(spec).model_dump_json(indent=2))
    (out / "test_config.json").write_text(json.dumps(eval_criteria(), indent=2))
    (out / "spec.json").write_text(spec.model_dump_json(indent=2))
    files = sorted(str(p.relative_to(config.AGENTS_DIR)) for p in out.rglob("*") if p.is_file())
    return {"path": str(out.relative_to(config.ROOT)), "files": files, "vendored_tools": sorted(modules)}
