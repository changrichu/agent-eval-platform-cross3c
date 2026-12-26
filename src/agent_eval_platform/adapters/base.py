"""适配层统一接口：chat(message) -> AgentReply。

外部 Agent 接入时实现本接口；若只能回传回答文本（黑盒），
tool_calls / retrieved_doc_ids / slots 留空，归因能力降级，
报告中应标注（见设计文档 §5.1）。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from ..mockworld import MockWorld
from ..schema import ToolCallRecord, Turn


@dataclass
class AgentReply:
    answer: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    retrieved_doc_ids: list[str] = field(default_factory=list)
    slots: dict[str, Any] = field(default_factory=dict)


class AgentAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def reset(self, world: MockWorld, preset_history: list[Turn]) -> None:
        """每条用例开始前重置会话状态，注入隔离的 mock 世界与预置历史。"""

    @abstractmethod
    def chat(self, message: str, turn_index: int = 0) -> AgentReply:
        """发送一条用户消息，返回回答与本轮 Trace 信息。"""
