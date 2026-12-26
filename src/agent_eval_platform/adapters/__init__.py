"""被测 Agent 适配层。"""

from .base import AgentAdapter, AgentReply
from .mock_agent import MockAgentAdapter

__all__ = ["AgentAdapter", "AgentReply", "MockAgentAdapter"]
