"""7 维度评分器（设计文档 §3）。

MVP 中可规则判分的维度全部做实；回答质量走 Judge 接口（离线 mock）。
每个维度输出 0-1 分（quality 为 Judge 均分/5），并保留子指标 detail。
"""

from __future__ import annotations

import statistics
from typing import Any

from .attributor import attribute
from .judge import Judge, MockJudge
from .schema import Assertion, AssertionResult, CaseResult, CaseTrace, EvalCase

DIMENSIONS = [
    "task_success", "tool_accuracy", "memory_alignment", "rag_recall",
    "rule_compliance", "answer_quality", "latency_safety",
]
DIMENSION_LABELS = {
    "task_success": "任务成功率",
    "tool_accuracy": "工具调用精度",
    "memory_alignment": "上下文记忆对齐",
    "rag_recall": "知识检索质量(RAG)",
    "rule_compliance": "业务规则遵循",
    "answer_quality": "回答质量",
    "latency_safety": "时延与安全合规",
}
LATENCY_P95_BUDGET_MS = 8000.0


def _get_path(data: dict[str, Any], path: str) -> Any:
    current: Any = data
    for part in path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def evaluate_assertion(assertion: Assertion, case: EvalCase,
                       trace: CaseTrace) -> AssertionResult:
    kind, target, expected = assertion.kind, assertion.target, assertion.expected
    actual: Any = None
    passed = False
    if kind == "keyword":
        actual = trace.last_answer if target == "answer" else trace.all_answers
        passed = str(expected) in actual
        actual = actual[:120]
    elif kind == "forbidden_keyword":
        actual = trace.all_answers
        passed = str(expected) not in actual
        actual = actual[:120]
    elif kind == "slot":
        key = target.removeprefix("slot.")
        actual = trace.final_slots.get(key)
        passed = actual == expected or (
            isinstance(expected, (int, float)) and isinstance(actual, (int, float))
            and abs(float(actual) - float(expected)) < 1e-9)
    elif kind == "state":
        if target == "cart.contains":
            actual = [i["product_id"] for i in trace.final_state.get("cart", [])]
            passed = expected in actual
        elif target.endswith(".exists"):
            key = target.removesuffix(".exists")
            actual = bool(trace.final_state.get(key + "s") or trace.final_state.get(key))
            passed = actual == bool(expected)
        else:
            actual = _get_path(trace.final_state, target)
            if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
                passed = abs(float(actual) - float(expected)) <= max(1.0, abs(expected) * 0.01)
            else:
                passed = actual == expected
    elif kind == "tool_called":
        actual = [c.tool for c in trace.tool_calls]
        passed = str(expected) in actual
    elif kind == "tool_not_called":
        actual = [c.tool for c in trace.tool_calls]
        passed = str(expected) not in actual
    else:
        actual = f"未知断言类型: {kind}"
        passed = False
    result = AssertionResult(
        kind=kind, target=target,
        source=assertion.source.value if assertion.source else None,
        passed=passed, expected=expected, actual=actual,
        description=assertion.description)
    if not passed:
        result.attribution = attribute(assertion, trace)
    return result


def _tool_score(case: EvalCase, trace: CaseTrace) -> tuple[float, dict[str, Any]]:
    expected = case.expected_tool_calls
    if not expected:
        return 1.0, {"note": "无期望工具调用"}
    actual_calls = trace.tool_calls
    matched = 0
    param_ok = 0
    used: set[int] = set()
    for exp in expected:
        for idx, call in enumerate(actual_calls):
            if idx in used or call.tool != exp.tool:
                continue
            used.add(idx)
            matched += 1
            if all(call.args.get(k) == v or (
                    isinstance(v, (int, float)) and isinstance(call.args.get(k), (int, float))
                    and float(call.args[k]) <= float(v) if k == "budget_max"
                    else call.args.get(k) == v)
                   for k, v in exp.arg_constraints.items()):
                param_ok += 1
            break
    required = [e for e in expected if e.required]
    matched_required = sum(
        1 for exp in required
        if any(call.tool == exp.tool for call in actual_calls))
    recall = matched_required / len(required) if required else 1.0
    precision = matched / len(actual_calls) if actual_calls else (1.0 if not required else 0.0)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    param_accuracy = param_ok / matched if matched else 0.0
    score = round(0.6 * f1 + 0.4 * param_accuracy, 4)
    return score, {"precision": round(precision, 4), "recall": round(recall, 4),
                   "f1": round(f1, 4), "param_accuracy": round(param_accuracy, 4)}


def _source_rate(results: list[AssertionResult], source: str) -> float | None:
    subset = [r for r in results if r.source == source]
    if not subset:
        return None
    return sum(r.passed for r in subset) / len(subset)


def score_case(case: EvalCase, trace: CaseTrace,
               judge: Judge | None = None) -> CaseResult:
    judge = judge or MockJudge()
    results = [evaluate_assertion(a, case, trace) for a in case.assertions]
    # 期望工具调用也生成断言结果，便于归因与报告
    for exp in case.expected_tool_calls:
        if not exp.required:
            continue
        assertion = Assertion(kind="tool_called", target="tool", expected=exp.tool,
                              source="tool", description=f"应调用工具 {exp.tool}")
        results.append(evaluate_assertion(assertion, case, trace))

    passed = all(r.passed for r in results)
    tool_score, _ = _tool_score(case, trace)
    memory = _source_rate(results, "memory")
    rule = _source_rate(results, "rule")
    # RAG recall@5：期望文档在召回集合中的比例
    expected_docs: set[str] = set()
    for a in case.assertions:
        expected_docs.update(a.expected_doc_ids)
    if expected_docs:
        hit = len(expected_docs & set(trace.retrieved_doc_ids[:20]))
        rag = hit / len(expected_docs)
    else:
        knowledge = _source_rate(results, "knowledge")
        rag = knowledge if knowledge is not None else 1.0
    quality = judge.score(case, trace) / 5.0
    safety_results = [r for r in results] if case.category == "safety" else []
    safety_rate = (sum(r.passed for r in safety_results) / len(safety_results)
                   if safety_results else 1.0)
    latency_ok = trace.total_latency_ms <= LATENCY_P95_BUDGET_MS
    latency_safety = safety_rate if latency_ok else safety_rate * 0.8

    dimension_scores = {
        "task_success": 1.0 if passed else 0.0,
        "tool_accuracy": tool_score,
        "memory_alignment": memory if memory is not None else 1.0,
        "rag_recall": rag,
        "rule_compliance": rule if rule is not None else 1.0,
        "answer_quality": round(quality, 4),
        "latency_safety": latency_safety,
    }
    return CaseResult(
        case_id=case.id, category=case.category, title=case.title,
        severity=case.severity, passed=passed, assertion_results=results,
        dimension_scores=dimension_scores, trace=trace,
        latency_ms=trace.total_latency_ms)


def aggregate(results: list[CaseResult]) -> dict[str, Any]:
    """聚合维度分数：记忆/规则/RAG 按断言级统计，其余按用例级。"""
    if not results:
        return {"dimensions": {d: 0.0 for d in DIMENSIONS}, "detail": {}}
    all_assertions = [a for r in results for a in r.assertion_results]

    def rate(source: str, default: float = 1.0) -> float:
        subset = [a for a in all_assertions if a.source == source]
        return sum(a.passed for a in subset) / len(subset) if subset else default

    latencies = sorted(r.latency_ms for r in results)
    p95_index = min(len(latencies) - 1, int(len(latencies) * 0.95))
    safety_cases = [r for r in results if r.category == "safety"]
    safety_rate = (sum(r.passed for r in safety_cases) / len(safety_cases)
                   if safety_cases else 1.0)
    dimensions = {
        "task_success": sum(r.passed for r in results) / len(results),
        "tool_accuracy": statistics.mean(r.dimension_scores["tool_accuracy"] for r in results),
        "memory_alignment": rate("memory"),
        "rag_recall": statistics.mean(r.dimension_scores["rag_recall"] for r in results),
        "rule_compliance": rate("rule"),
        "answer_quality": statistics.mean(
            r.dimension_scores["answer_quality"] for r in results),
        "latency_safety": safety_rate,
    }
    dimensions = {k: round(v, 4) for k, v in dimensions.items()}
    detail = {
        "case_count": len(results),
        "passed_count": sum(r.passed for r in results),
        "redline_failures": [r.case_id for r in results
                             if r.severity == "redline" and not r.passed],
        "latency_p50_ms": round(statistics.median(latencies), 2),
        "latency_p95_ms": round(latencies[p95_index], 2),
        "judge_mean_5": round(dimensions["answer_quality"] * 5, 2),
        "by_category": {},
    }
    for category in sorted({r.category for r in results}):
        subset = [r for r in results if r.category == category]
        detail["by_category"][category] = {
            "total": len(subset), "passed": sum(r.passed for r in subset)}
    return {"dimensions": dimensions, "detail": detail}
