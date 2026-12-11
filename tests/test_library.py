import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from factory.spec import AgentSpec, Clarity, TestCase, review  # noqa: E402
from tool_library.calc import calculate  # noqa: E402
from tool_library.severity import classify_severity  # noqa: E402


def test_severity_matrix():
    assert classify_severity(True, "outage", 10000)["severity"] == "P1"
    assert classify_severity(True, "degraded", 500)["severity"] == "P2"
    assert classify_severity(False, "outage", 80)["severity"] == "P2"
    assert classify_severity(False, "degraded", 30)["severity"] == "P3"
    assert classify_severity(False, "outage", 1)["severity"] == "P4"


def test_calculate():
    assert calculate("3 * 800")["result"] == 2400
    assert "error" in calculate("__import__('os')")


def _spec(**kw):
    base = dict(name="x_agent", display_name="X", purpose="p", users="u", instruction="i", tools=[],
                knowledge_collection="none",
                test_cases=[TestCase(prompt="a", expected_response="b", source="requester_example")] * 2
                + [TestCase(prompt="c", expected_response="d", source="out_of_scope_check")],
                clarity=Clarity(score=5, open_questions=[]))
    return AgentSpec(**{**base, **kw})


def test_review_passes_clear_spec():
    assert review(_spec()) == []


def test_review_rejects_vague_spec():
    vague = _spec(clarity=Clarity(score=1, open_questions=["what stuff?"]),
                  test_cases=[TestCase(prompt="c", expected_response="d", source="out_of_scope_check")])
    problems = review(vague)
    assert any("too vague" in p for p in problems) and any("acceptance examples" in p for p in problems)


def test_review_requires_collection_for_search():
    assert review(_spec(tools=["search_docs"]))
