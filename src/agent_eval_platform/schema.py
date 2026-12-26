"""用例 / 断言 / Trace 的 Pydantic schema。

设计要点（见 docs/design.md §4.1、§3.3）：
- 每条关键断言标注事实来源 source（memory/knowledge/tool/rule），
  这是失败归因（记忆错位 vs RAG 未命中）的前提。
- 不断言完整回答文本，只断言状态、槽位、工具调用、关键事实、禁用表述。
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class FactSource(str, Enum):
    MEMORY = "memory"  # 应来自对话历史（用户早期明示）
    KNOWLEDGE = "knowledge"  # 应来自 RAG 召回
    TOOL = "tool"  # 应来自工具返回
    RULE = "rule"  # 业务规则约束


class Turn(BaseModel):
    role: str  # user / assistant
    content: str


class ExpectedToolCall(BaseModel):
    tool: str
    arg_constraints: dict[str, Any] = Field(default_factory=dict)
    required: bool = True  # False = 允许但不强制


class Assertion(BaseModel):
    kind: str  # keyword / forbidden_keyword / slot / state / tool_called / tool_not_called
    target: str = "answer"  # answer / slot.budget / quote.destination / cart.contains ...
    expected: Any = None
    source: FactSource | None = None
    expected_doc_ids: list[str] = Field(default_factory=list)  # source=knowledge 时期望召回
    description: str = ""


class EvalCase(BaseModel):
    id: str
    category: str  # single_turn / multi_turn / tool / rule / safety / task
    title: str
    tags: list[str] = Field(default_factory=list)
    preset_history: list[Turn] = Field(default_factory=list)
    user_input: str = ""
    script: list[str] = Field(default_factory=list)  # 多轮脚本，优先于 user_input
    mock_world: dict[str, Any] = Field(default_factory=dict)
    expected_tool_calls: list[ExpectedToolCall] = Field(default_factory=list)
    assertions: list[Assertion] = Field(default_factory=list)
    judge_rubric: str | None = None
    severity: str = "normal"  # normal / redline（红线失败即整轮判红）

    @property
    def messages(self) -> list[str]:
        if self.script:
            return self.script
        return [self.user_input] if self.user_input else []


class ToolCallRecord(BaseModel):
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)
    turn_index: int = 0


class TurnTrace(BaseModel):
    user_input: str
    answer: str
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    retrieved_doc_ids: list[str] = Field(default_factory=list)
    slots: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float = 0.0


class CaseTrace(BaseModel):
    case_id: str
    turns: list[TurnTrace] = Field(default_factory=list)
    final_slots: dict[str, Any] = Field(default_factory=dict)
    final_state: dict[str, Any] = Field(default_factory=dict)
    total_latency_ms: float = 0.0

    @property
    def all_answers(self) -> str:
        return "\n".join(t.answer for t in self.turns)

    @property
    def last_answer(self) -> str:
        return self.turns[-1].answer if self.turns else ""

    @property
    def tool_calls(self) -> list[ToolCallRecord]:
        return [c for t in self.turns for c in t.tool_calls]

    @property
    def retrieved_doc_ids(self) -> list[str]:
        seen: list[str] = []
        for t in self.turns:
            for d in t.retrieved_doc_ids:
                if d not in seen:
                    seen.append(d)
        return seen


class AssertionResult(BaseModel):
    kind: str
    target: str
    source: str | None = None
    passed: bool
    expected: Any = None
    actual: Any = None
    attribution: str | None = None  # 失败时由 Attributor 填充
    description: str = ""


class CaseResult(BaseModel):
    case_id: str
    category: str
    title: str
    severity: str = "normal"
    passed: bool
    assertion_results: list[AssertionResult] = Field(default_factory=list)
    dimension_scores: dict[str, float] = Field(default_factory=dict)
    trace: CaseTrace
    latency_ms: float = 0.0

    @property
    def failures(self) -> list[AssertionResult]:
        return [a for a in self.assertion_results if not a.passed]
