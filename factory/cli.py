"""Run the factory line without the chat UI (rehearsals, backup, CI).

  python -m factory.cli build demo_specs/a_incident_triage.md [--deploy]
  python -m factory.cli status incident_triage
  python -m factory.cli registry
"""

import argparse
import asyncio
import json
import time

from . import config, pipeline, registry


def show(step, out):
    print(f"\n== {step}")
    print(json.dumps(out, indent=2, ensure_ascii=False)[:3000])


def build(path: str, deploy: bool) -> str:
    t0 = time.time()
    d = pipeline.design_agent(open(path).read())
    show("1. design + design review", d)
    if d["verdict"] != "DESIGN_APPROVED":
        print(f"\nREJECTED at design review in {time.time() - t0:.0f}s. Nothing was built or deployed.")
        return "rejected"
    name = d["agent"]
    show("2. generate project", pipeline.generate_project(name))
    e = asyncio.run(pipeline.run_eval(name))
    show("3. eval gate", e)
    if e["gate"] != "PASS" and config.FIX_LOOP:
        show("3b. fix round", pipeline.revise_agent(name))
        pipeline.generate_project(name)
        e = asyncio.run(pipeline.run_eval(name))
        show("3c. eval gate (after fix)", e)
    if e["gate"] != "PASS":
        print(f"\nBLOCKED by the eval gate in {time.time() - t0:.0f}s ({e['passed']} passed). Not deployed.")
        return "blocked"
    if deploy:
        show("4. deploy", pipeline.deploy_agent(name))
    print(f"\nPASSED in {time.time() - t0:.0f}s ({e['passed']}).")
    return "passed"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("spec"); b.add_argument("--deploy", action="store_true")
    s = sub.add_parser("status"); s.add_argument("agent")
    sub.add_parser("registry")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.spec, a.deploy)
    elif a.cmd == "status":
        print(json.dumps(pipeline.deploy_status(a.agent), indent=2))
    else:
        registry.print_registry()


if __name__ == "__main__":
    main()
