"""Step 3: test. Run the generated agent against its acceptance tests with ADK's evaluator.

Metric: final_response_match_v2 (Gemini as the judge compares each answer with the expected facts).
Gate: a case passes at CASE_THRESHOLD; the agent ships only if PASS_RATE of the cases pass.
"""

import asyncio
import csv
import importlib
import json
import sys
import tempfile
import time
from pathlib import Path

from google.adk.evaluation.agent_evaluator import AgentEvaluator
from google.adk.evaluation.eval_config import EvalConfig
from google.adk.evaluation.eval_set import EvalSet

from . import config


def _load_agent(name: str):
    for mod in [m for m in sys.modules if m == f"agents.{name}" or m.startswith(f"agents.{name}.")]:
        del sys.modules[mod]  # pick up a freshly regenerated project
    if str(config.ROOT) not in sys.path:
        sys.path.insert(0, str(config.ROOT))
    return importlib.import_module(f"agents.{name}.agent").root_agent


async def _run(name: str, csv_path: str):
    folder = config.AGENTS_DIR / name
    eval_set = EvalSet.model_validate_json((folder / f"{name}.evalset.json").read_text())
    eval_config = EvalConfig.model_validate_json((folder / "test_config.json").read_text())
    try:
        await AgentEvaluator.evaluate_eval_set(agent_module=_load_agent(name), eval_set=eval_set,
                                               eval_config=eval_config, num_runs=1,
                                               print_detailed_results=False, output_file=csv_path)
    except AssertionError:
        pass  # failing cases are reported in the CSV; the gate below decides
    return eval_set


async def run_eval(name: str) -> dict:
    started = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = str(Path(tmp) / "results.csv")
        eval_set = await _run(name, csv_path)
        rows = list(csv.DictReader(open(csv_path))) if Path(csv_path).exists() else []
    cases = []
    for c in eval_set.eval_cases:
        row = next((r for r in rows if r["eval_id"] == c.eval_id), None)
        score = float(row["score"]) if row and row["score"] not in ("", "None") else 0.0
        cases.append({
            "id": c.eval_id,
            "prompt": c.conversation[0].user_content.parts[0].text,
            "expected": c.conversation[0].final_response.parts[0].text,
            "actual": (row or {}).get("actual_response", ""),
            "tool_calls": (row or {}).get("actual_tool_calls", ""),
            "score": round(score, 2),
            "passed": score >= config.CASE_THRESHOLD,
        })
    passed = sum(c["passed"] for c in cases)
    rate = passed / len(cases) if cases else 0.0
    return {"agent": name, "metric": "final_response_match_v2", "judge": config.JUDGE_MODEL,
            "case_threshold": config.CASE_THRESHOLD, "required_pass_rate": config.PASS_RATE,
            "passed_cases": passed, "total_cases": len(cases), "pass_rate": round(rate, 2),
            "gate": "PASS" if cases and rate >= config.PASS_RATE else "FAIL",
            "seconds": round(time.time() - started), "cases": cases}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_eval(sys.argv[1])), indent=2, ensure_ascii=False))
