"""The AgentSpec: the factory's blueprint for a new agent, plus the design-review gate."""

import re
from typing import Literal

from pydantic import BaseModel, Field

ToolName = Literal["search_docs", "classify_severity", "calculate", "get_current_date"]
Collection = Literal["none", "it-ops", "finance"]


class TestCase(BaseModel):
    prompt: str = Field(description="What a user would type.")
    expected_response: str = Field(description="The key facts a correct answer must contain.")
    source: Literal["requester_example", "out_of_scope_check"] = Field(
        description="requester_example = taken from the request's examples. "
                    "out_of_scope_check = the one factory test that the agent politely declines.")


class Clarity(BaseModel):
    score: int = Field(description="1-5. 5 = clear purpose, users, data source and examples. "
                                   "1-2 = too vague to build or test.")
    open_questions: list[str] = Field(description="What you would need to ask the requester. Empty if clear.")


class AgentSpec(BaseModel):
    name: str = Field(description="snake_case identifier, 3-30 chars, e.g. incident_triage")
    display_name: str
    purpose: str = Field(description="One or two sentences: what job the agent does, for whom.")
    users: str = Field(description="Who will use it.")
    instruction: str = Field(description="The full system instruction for the new agent.")
    tools: list[ToolName] = Field(description="Only tools from the approved library that this job needs.")
    knowledge_collection: Collection = Field(description="The knowledge collection search_docs reads, or none.")
    test_cases: list[TestCase]
    clarity: Clarity


def review(spec: AgentSpec) -> list[str]:
    """Design review: deterministic rules a spec must pass before anything is built."""
    problems = []
    if spec.clarity.score < 4:
        problems.append(f"Request is too vague to build (clarity {spec.clarity.score}/5).")
        problems += [f"Open question: {q}" for q in spec.clarity.open_questions[:4]]
    examples = [t for t in spec.test_cases if t.source == "requester_example"]
    if len(examples) < 2:
        problems.append(f"Needs at least 2 acceptance examples from the requester (found {len(examples)}). "
                        "Without them there is nothing to test against.")
    if len(spec.test_cases) < 3:
        problems.append(f"Needs at least 3 test cases (found {len(spec.test_cases)}).")
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,29}", spec.name):
        problems.append(f"Name '{spec.name}' is not a valid snake_case identifier.")
    if "search_docs" in spec.tools and spec.knowledge_collection == "none":
        problems.append("search_docs needs a knowledge collection.")
    if spec.knowledge_collection != "none" and "search_docs" not in spec.tools:
        problems.append("A knowledge collection was chosen but search_docs is not in the tools.")
    if len(set(spec.tools)) != len(spec.tools):
        problems.append("Duplicate tools.")
    return problems
