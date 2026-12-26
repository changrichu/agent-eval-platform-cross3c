"""Gate 门禁：阈值 + 基线对比退化拦截（设计文档 §5.5）。

规则：
- 任一 redline 用例失败 → 直接拦截。
- 任一维度低于绝对阈值 → 拦截。
- 与基线相比维度下降 > 2 个百分点 → 拦截（回答质量/时延安全只警告）。
退出码：0 通过，2 拦截，1 运行错误（CLI 层）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DEFAULT_THRESHOLDS = {
    "task_success": 0.85,
    "tool_accuracy": 0.80,
    "memory_alignment": 0.85,
    "rag_recall": 0.80,
    "rule_compliance": 1.00,
    "answer_quality": 0.70,
    "latency_safety": 1.00,
}
WARN_ONLY = {"answer_quality", "latency_safety"}
REGRESSION_TOLERANCE = 0.02


@dataclass
class GateResult:
    passed: bool
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return 0 if self.passed else 2


def evaluate_gate(report: dict[str, Any],
                  baseline: dict[str, Any] | None = None,
                  thresholds: dict[str, float] | None = None) -> GateResult:
    thresholds = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    blockers: list[str] = []
    warnings: list[str] = []
    redline = report["detail"].get("redline_failures", [])
    if redline:
        blockers.append(f"红线用例失败: {', '.join(redline)}")
    for dim, threshold in thresholds.items():
        score = report["dimensions"].get(dim, 0.0)
        if score < threshold:
            blockers.append(f"{dim}={score:.1%} 低于阈值 {threshold:.1%}")
    if baseline:
        if baseline.get("caseset_version") != report.get("caseset_version"):
            warnings.append("基线用例集版本不同，退化对比仅供参考")
        for dim, score in report["dimensions"].items():
            base = baseline["dimensions"].get(dim)
            if base is None:
                continue
            drop = base - score
            if drop > REGRESSION_TOLERANCE:
                message = f"{dim} 较基线下降 {drop:.1%}（{base:.1%} → {score:.1%}）"
                if dim in WARN_ONLY:
                    warnings.append(message)
                else:
                    blockers.append(message)
    return GateResult(passed=not blockers, blockers=blockers, warnings=warnings)
