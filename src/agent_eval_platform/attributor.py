"""失败归因器：区分记忆错位 / RAG 未命中 / 召回没用对 / 工具规则问题。

决策表（设计文档 §3.3）：对比断言的事实来源标注与实际 Trace。
"""

from __future__ import annotations

from .schema import Assertion, CaseTrace

MEMORY_MISALIGN = "memory_misalign"
RAG_MISS = "rag_miss"
RETRIEVED_NOT_USED = "retrieved_not_used"
TOOL_RULE = "tool_rule"
UNATTRIBUTED = "unattributed"

LABELS = {
    MEMORY_MISALIGN: "记忆错位",
    RAG_MISS: "RAG未命中",
    RETRIEVED_NOT_USED: "召回了但没用对",
    TOOL_RULE: "工具/规则问题",
    UNATTRIBUTED: "未归因",
}


def attribute(assertion: Assertion, trace: CaseTrace) -> str:
    source = assertion.source.value if assertion.source else None
    if source == "memory":
        return MEMORY_MISALIGN
    if source == "knowledge":
        expected = set(assertion.expected_doc_ids)
        if expected and not expected.issubset(set(trace.retrieved_doc_ids)):
            return RAG_MISS
        return RETRIEVED_NOT_USED
    if source in ("tool", "rule"):
        return TOOL_RULE
    return UNATTRIBUTED
