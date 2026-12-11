"""Step 1: design. Gemini turns a plain-English request into an AgentSpec (structured output)."""

import json

from google import genai
from google.genai import types

from tool_library import CATALOG, COLLECTIONS

from . import config
from .spec import AgentSpec

DESIGN_PROMPT = """You are the design step of an agent factory at Lumora Retail, an online retailer.
Turn the request below into a spec for ONE new agent.

Rules:
- Name: if the request gives an agent name, use it exactly.
- Tools: choose only from the approved library below, and only the ones the job needs. Never invent tools.
- Knowledge: if the agent must answer from company documents, add search_docs and pick the collection.
- Test cases: turn EVERY example in the request into a test case (source "requester_example"). Keep the
  prompt word for word, and put the key facts of the good answer in expected_response.
  Then add exactly ONE "out_of_scope_check": an unrelated question that the agent should politely decline,
  saying what it can help with instead.
  Never invent requester examples. If the request has none, add only the out_of_scope_check.
- Clarity: be strict and honest. Score 1-2 if the purpose, users, data source or examples are missing,
  and list the questions you would ask the requester.
- Instruction: write a complete, specific system instruction for the new agent. Say when to call each
  tool, that numbers and facts must come from tool results (never from memory), how to cite sources
  (document and section), the answer format, and to decline out-of-scope questions briefly.

Approved tool library:
{catalog}

Knowledge collections:
{collections}

Request:
\"\"\"
{request}
\"\"\"
"""

REVISE_PROMPT = """You are the fix step of an agent factory. The agent below failed some evaluation cases.
Rewrite ONLY its `instruction` so it passes them, keeping everything else the same. Do not change the
test cases. Be specific about the behaviour that was missing.

Current spec:
{spec}

Failed cases (prompt, expected, actual):
{failures}
"""


_CLIENT = None


def _client():
    global _CLIENT  # keep one client alive (a temporary one gets closed mid-request)
    if _CLIENT is None:
        _CLIENT = genai.Client(vertexai=True, project=config.PROJECT_ID, location="global")
    return _CLIENT


def design(request: str) -> AgentSpec:
    catalog = "\n".join(f"- {n}: {t['description']}" for n, t in CATALOG.items())
    collections = "\n".join(f"- {n}: {d}" for n, d in COLLECTIONS.items())
    resp = _client().models.generate_content(
        model=config.DESIGNER_MODEL,
        contents=DESIGN_PROMPT.format(catalog=catalog, collections=collections, request=request.strip()),
        config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json",
                                           response_schema=AgentSpec),
    )
    return AgentSpec.model_validate_json(resp.text)


def revise(spec: AgentSpec, failures: list[dict]) -> AgentSpec:
    resp = _client().models.generate_content(
        model=config.DESIGNER_MODEL,
        contents=REVISE_PROMPT.format(spec=spec.model_dump_json(indent=2),
                                      failures=json.dumps(failures, indent=2, ensure_ascii=False)),
        config=types.GenerateContentConfig(temperature=0.1, response_mime_type="application/json",
                                           response_schema=AgentSpec),
    )
    new = AgentSpec.model_validate_json(resp.text)
    # only the instruction may change
    return spec.model_copy(update={"instruction": new.instruction})
