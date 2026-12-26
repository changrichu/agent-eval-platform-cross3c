"""报告生成：JSON（机器可读/基线对比）+ Markdown（人读/PR 评论）。"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .attributor import LABELS
from .schema import CaseResult
from .scorers import DIMENSION_LABELS, DIMENSIONS, aggregate


def build_report(results: list[CaseResult], mode: str = "offline",
                 target: str = "mock-cross3c-agent",
                 caseset_version: str = "v0.2.0") -> dict[str, Any]:
    agg = aggregate(results)
    attribution_counter: Counter[str] = Counter()
    for result in results:
        for failure in result.failures:
            attribution_counter[failure.attribution or "unattributed"] += 1
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "mode_note": ("offline 模式验证评测管线，不代表模型质量"
                      if mode == "offline" else "live 模式：真实模型评测"),
        "target": target,
        "caseset_version": caseset_version,
        "dimensions": agg["dimensions"],
        "detail": agg["detail"],
        "attribution_summary": dict(attribution_counter),
        "cases": [
            {
                "case_id": r.case_id, "category": r.category, "title": r.title,
                "severity": r.severity, "passed": r.passed,
                "dimension_scores": r.dimension_scores,
                "latency_ms": r.latency_ms,
                "failures": [
                    {"kind": f.kind, "target": f.target, "source": f.source,
                     "expected": f.expected, "actual": f.actual,
                     "attribution": f.attribution,
                     "attribution_label": LABELS.get(f.attribution or "", ""),
                     "description": f.description}
                    for f in r.failures
                ],
            }
            for r in results
        ],
    }


def render_markdown(report: dict[str, Any],
                    baseline: dict[str, Any] | None = None) -> str:
    lines = [
        "# Agent 评测报告",
        "",
        f"- 模式：`{report['mode']}`（{report['mode_note']}）",
        f"- 被测对象：`{report['target']}`",
        f"- 用例集版本：`{report['caseset_version']}`",
        f"- 用例：{report['detail']['passed_count']}/{report['detail']['case_count']} 通过",
        f"- 时延 P50/P95：{report['detail']['latency_p50_ms']}ms / "
        f"{report['detail']['latency_p95_ms']}ms",
        "",
        "## 7 维度分数",
        "",
        "| 维度 | 分数 |" + (" 基线 | 变化 |" if baseline else ""),
        "|---|---|" + ("---|---|" if baseline else ""),
    ]
    for dim in DIMENSIONS:
        score = report["dimensions"][dim]
        row = f"| {DIMENSION_LABELS[dim]} | {score:.1%} |"
        if baseline:
            base = baseline["dimensions"].get(dim, 0)
            row += f" {base:.1%} | {score - base:+.1%} |"
        lines.append(row)
    lines += ["", "## 按类别", "", "| 类别 | 通过/总数 |", "|---|---|"]
    for category, stats in report["detail"]["by_category"].items():
        lines.append(f"| {category} | {stats['passed']}/{stats['total']} |")
    if report["attribution_summary"]:
        lines += ["", "## 失败归因聚合", "", "| 归因 | 失败断言数 |", "|---|---|"]
        for key, count in sorted(report["attribution_summary"].items(),
                                 key=lambda kv: -kv[1]):
            lines.append(f"| {LABELS.get(key, key)} | {count} |")
    failures = [c for c in report["cases"] if not c["passed"]]
    if failures:
        lines += ["", "## 失败用例", ""]
        for case in failures:
            lines.append(f"### {case['case_id']}（{case['title']}）")
            for failure in case["failures"]:
                lines.append(
                    f"- [{failure['attribution_label'] or '未归因'}] "
                    f"{failure['kind']} {failure['target']}："
                    f"期望 {failure['expected']!r}，实际 {failure['actual']!r}")
            lines.append("")
    else:
        lines += ["", "全部用例通过。", ""]
    return "\n".join(lines)


def write_report(report: dict[str, Any], json_path: str | Path | None,
                 md_path: str | Path | None,
                 baseline: dict[str, Any] | None = None) -> None:
    if json_path:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    if md_path:
        path = Path(md_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_markdown(report, baseline), encoding="utf-8")


def load_report(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
