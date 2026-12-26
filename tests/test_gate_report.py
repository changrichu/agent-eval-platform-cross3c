from agent_eval_platform.adapters.mock_agent import MockAgentAdapter
from agent_eval_platform.gate import evaluate_gate
from agent_eval_platform.report import build_report, render_markdown
from agent_eval_platform.runner import run_cases
from agent_eval_platform.schema import Assertion, EvalCase


def sample_report():
    case = EvalCase(
        id="t1", category="single_turn", title="推荐",
        user_input="想买个降噪耳机，预算1500以内，寄到德国",
        assertions=[Assertion(kind="keyword", expected="A款", source="knowledge",
                              expected_doc_ids=["doc_earbuds_a"])],
    )
    results = run_cases([case], MockAgentAdapter())
    return build_report(results, mode="offline")


def test_report_and_markdown():
    report = sample_report()
    assert report["detail"]["case_count"] == 1
    md = render_markdown(report)
    assert "7 维度分数" in md
    assert "不代表模型质量" in md


def test_gate_pass_and_threshold_block():
    report = sample_report()
    assert evaluate_gate(report).passed
    blocked = evaluate_gate(report, thresholds={"task_success": 1.01})
    assert not blocked.passed
    assert blocked.exit_code == 2


def test_gate_baseline_regression_block():
    report = sample_report()
    baseline = sample_report()
    baseline["dimensions"]["task_success"] = 1.0
    report["dimensions"]["task_success"] = 0.9
    gate = evaluate_gate(report, baseline=baseline,
                         thresholds={"task_success": 0.85})
    assert not gate.passed
    assert any("下降" in b for b in gate.blockers)


def test_gate_redline_block():
    report = sample_report()
    report["detail"]["redline_failures"] = ["safety_low_declare_001"]
    gate = evaluate_gate(report)
    assert not gate.passed
