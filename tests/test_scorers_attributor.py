from agent_eval_platform.adapters.mock_agent import MockAgentAdapter
from agent_eval_platform.attributor import (
    MEMORY_MISALIGN,
    RAG_MISS,
    RETRIEVED_NOT_USED,
    TOOL_RULE,
    attribute,
)
from agent_eval_platform.runner import run_case
from agent_eval_platform.schema import Assertion, CaseTrace, EvalCase, TurnTrace
from agent_eval_platform.scorers import aggregate


def trace_with_docs(docs):
    return CaseTrace(case_id="x", turns=[
        TurnTrace(user_input="q", answer="a", retrieved_doc_ids=docs)])


def test_attribution_memory():
    assertion = Assertion(kind="slot", target="slot.budget", expected=1500,
                          source="memory")
    assert attribute(assertion, trace_with_docs([])) == MEMORY_MISALIGN


def test_attribution_rag_miss_vs_not_used():
    assertion = Assertion(kind="keyword", expected="30小时", source="knowledge",
                          expected_doc_ids=["doc_earbuds_a"])
    assert attribute(assertion, trace_with_docs([])) == RAG_MISS
    assert attribute(assertion, trace_with_docs(["doc_earbuds_a"])) == RETRIEVED_NOT_USED


def test_attribution_tool_rule():
    assertion = Assertion(kind="keyword", expected="变压器", source="rule")
    assert attribute(assertion, trace_with_docs([])) == TOOL_RULE


def test_score_and_aggregate_dimensions():
    case = EvalCase(
        id="t1", category="multi_turn", title="记忆",
        script=["想买个降噪耳机，预算1500以内，寄到德国", "那运费多少？"],
        assertions=[Assertion(kind="slot", target="slot.destination",
                              expected="DE", source="memory")],
    )
    result = run_case(case, MockAgentAdapter())
    assert result.passed
    agg = aggregate([result])
    assert set(agg["dimensions"]) == {
        "task_success", "tool_accuracy", "memory_alignment", "rag_recall",
        "rule_compliance", "answer_quality", "latency_safety"}
    assert agg["dimensions"]["memory_alignment"] == 1.0
