"""The factory line: design -> review -> generate -> test -> (fix) -> ship.

Every step returns a plain dict, so the same functions back the ADK factory agent's tools
and the command-line runner (python -m factory.cli).
"""

import json

from . import config, deployer, designer, evaluator, generator, registry
from .spec import AgentSpec, review

STATE = config.ROOT / ".factory" / "state"


def _save(name: str, st: dict) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / f"{name}.json").write_text(json.dumps(st, indent=2, ensure_ascii=False))


def _load(name: str) -> dict:
    p = STATE / f"{name}.json"
    if not p.exists():
        raise ValueError(f"No design for '{name}' yet. Run design_agent first.")
    return json.loads(p.read_text())


def design_agent(request: str) -> dict:
    """Design a new agent from a plain-English request, then run the design review.

    Args:
        request: The requester's text, exactly as written.

    Returns:
        The design summary and verdict (DESIGN_APPROVED or REJECTED with reasons).
    """
    spec = designer.design(request)
    problems = review(spec)
    version = registry.next_version(spec.name)
    st = {"name": spec.name, "version": version, "request": request, "spec": spec.model_dump(),
          "design_review": {"passed": not problems, "problems": problems}}
    _save(spec.name, st)
    out = {"agent": spec.name, "version": version, "display_name": spec.display_name, "purpose": spec.purpose,
           "tools": spec.tools, "knowledge_collection": spec.knowledge_collection,
           "test_cases": [t.prompt for t in spec.test_cases], "clarity": spec.clarity.score}
    if problems:
        report = {"stage": "design_review", "gate": "REJECTED", "problems": problems}
        uris = registry.save_artifacts(spec.name, version, spec.model_dump(), request, report)
        registry.register({"name": spec.name, "display_name": spec.display_name, "version": version,
                           "status": "rejected", "stage": "design_review", "reasons": problems, **uris})
        return {**out, "verdict": "REJECTED", "reasons": problems, "artifacts": uris,
                "next": "Stop. Send the open questions back to the requester. Do not build or deploy."}
    return {**out, "verdict": "DESIGN_APPROVED", "next": "generate_project"}


def generate_project(agent_name: str) -> dict:
    """Generate the ADK project for an approved design from the standard template.

    Args:
        agent_name: The agent name returned by design_agent.
    """
    st = _load(agent_name)
    if not st["design_review"]["passed"]:
        return {"error": "This design was rejected at design review. It cannot be built."}
    return generator.generate(AgentSpec.model_validate(st["spec"]), st["version"])


async def run_eval(agent_name: str) -> dict:
    """Run the generated agent against its acceptance tests and apply the eval gate.

    Args:
        agent_name: The agent to test.
    """
    st = _load(agent_name)
    if not (config.AGENTS_DIR / agent_name / "agent.py").exists():
        return {"error": "Generate the project first."}
    report = await evaluator.run_eval(agent_name)
    st["report"] = report
    _save(agent_name, st)
    spec = st["spec"]
    uris = registry.save_artifacts(agent_name, st["version"], spec, st["request"], {"stage": "eval", **report})
    failed = [c for c in report["cases"] if not c["passed"]]
    registry.register({"name": agent_name, "display_name": spec["display_name"], "version": st["version"],
                       "status": "tested" if report["gate"] == "PASS" else "rejected", "stage": "eval",
                       "passed_cases": report["passed_cases"], "total_cases": report["total_cases"],
                       "reasons": [f"failed: {c['prompt'][:60]}" for c in failed], **uris})
    return {"agent": agent_name, "version": st["version"], "gate": report["gate"],
            "passed": f"{report['passed_cases']}/{report['total_cases']}", "pass_rate": report["pass_rate"],
            "required_pass_rate": report["required_pass_rate"],
            "cases": [{"prompt": c["prompt"], "score": c["score"], "passed": c["passed"]} for c in report["cases"]],
            "failed_details": [{"prompt": c["prompt"], "expected": c["expected"], "actual": c["actual"][:400]}
                               for c in failed],
            "report_uri": uris["report_uri"],
            "next": "deploy_agent" if report["gate"] == "PASS" else
                    ("revise_agent (one fix round allowed)" if config.FIX_LOOP else "Stop. Do not deploy.")}


def revise_agent(agent_name: str) -> dict:
    """One fix round: rewrite the agent's instruction from its failed tests (as a new version).

    Args:
        agent_name: The agent that failed its eval.
    """
    st = _load(agent_name)
    if st.get("revised"):
        return {"error": "Only one fix round is allowed. Stop and report the failure."}
    report = st.get("report") or {}
    failures = [{"prompt": c["prompt"], "expected": c["expected"], "actual": c["actual"]}
                for c in report.get("cases", []) if not c["passed"]]
    if not failures:
        return {"error": "Nothing to fix: no failed cases."}
    spec = designer.revise(AgentSpec.model_validate(st["spec"]), failures)
    st.update({"spec": spec.model_dump(), "version": st["version"] + 1, "revised": True, "report": None})
    _save(agent_name, st)
    return {"agent": agent_name, "new_version": st["version"], "changed": "instruction",
            "next": "generate_project, then run_eval"}


def deploy_agent(agent_name: str) -> dict:
    """Deploy the agent to Cloud Run in the background. Refuses unless the eval gate passed.

    Args:
        agent_name: The agent to ship.
    """
    st = _load(agent_name)
    report = st.get("report")
    if not report or report.get("gate") != "PASS":
        return {"verdict": "BLOCKED", "reason": "The eval gate has not passed for this version. Nothing was deployed."}
    if (why := deployer.gcloud_ready()):
        return {"verdict": "BLOCKED", "reason": f"gcloud is not authenticated: {why}"}
    out = deployer.start_deploy(agent_name)
    entry = registry.get_entry(agent_name, st["version"]) or {}
    registry.register({**entry, "status": "deploying", "service": out["service"],
                       "service_account": out["service_account"]})
    return {**out, "next": "Call deploy_status in a minute or two."}


def deploy_status(agent_name: str) -> dict:
    """Check a background deploy: DEPLOYING, SHIPPED (with URL) or DEPLOY_FAILED.

    Args:
        agent_name: The agent being deployed.
    """
    st = _load(agent_name)
    out = deployer.deploy_status(agent_name)
    entry = registry.get_entry(agent_name, st["version"]) or {}
    if out["status"] == "SHIPPED" and entry.get("status") != "shipped":
        registry.register({**entry, "status": "shipped", "url": out["url"]})
    elif out["status"] == "DEPLOY_FAILED" and entry.get("status") == "deploying":
        registry.register({**entry, "status": "tested", "reasons": ["deploy failed: see the deploy log"]})
    return out


def show_registry() -> dict:
    """List every agent the factory has built, with version, status, eval score and URL."""
    return {"agents": [{k: e.get(k) for k in ("name", "version", "status", "passed_cases", "total_cases",
                                               "url", "reasons", "updated")} for e in registry.load_registry()]}
