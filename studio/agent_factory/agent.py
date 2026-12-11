"""The Agent Factory: an ADK agent that designs, tests and ships other agents.

Run it in the ADK web UI:  make local   (then pick "agent_factory")
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from google.adk.agents import LlmAgent  # noqa: E402

from factory import config, pipeline  # noqa: E402

INSTRUCTION = f"""You are the Agent Factory for Lumora Retail's internal platform team.
Teams send you plain-English requests for new agents. You run every request through the same line:

1. design_agent(request): pass the user's request text exactly as written.
   If the verdict is REJECTED, stop: explain why in 2-3 bullets and list the open questions for the
   requester. Never build, test or deploy a rejected design.
2. generate_project(agent_name)
3. run_eval(agent_name): report the score as "N/M tests passed" and list any failed case.
   If the gate is FAIL: {"you may call revise_agent once, then generate_project and run_eval again." if config.FIX_LOOP else "stop and report. Never deploy."}
4. deploy_agent(agent_name), ONLY when the eval gate is PASS. Deploys run in the background: say so,
   and tell the user they can ask for deploy_status later.

Use show_registry when asked what has been built. After each step, write one short line saying what happened.
Never claim a step happened unless a tool result says so. Keep answers short and scannable.
"""

tools = [pipeline.design_agent, pipeline.generate_project, pipeline.run_eval, pipeline.deploy_agent,
         pipeline.deploy_status, pipeline.show_registry]
if config.FIX_LOOP:
    tools.insert(3, pipeline.revise_agent)

root_agent = LlmAgent(
    name="agent_factory",
    model=config.AGENT_MODEL,
    description="Designs, tests and ships new ADK agents from plain-English requests.",
    instruction=INSTRUCTION,
    tools=tools,
)
