"""回答质量 Judge（维度6）：接口 + 离线 mock + 方舟预留。

Judge 只评语义质量（相关性/完整性/语气），不判事实对错——
事实归规则评分器管。Judge 模型应与被测模型分离配置。
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod

from .adapters.ark_agent import ark_chat, require_ark_env
from .schema import CaseTrace, EvalCase


class Judge(ABC):
    @abstractmethod
    def score(self, case: EvalCase, trace: CaseTrace) -> float:
        """返回 0-5 分。"""


class MockJudge(Judge):
    """离线启发式 Judge：验证管线，不代表真实质量评估。"""

    def score(self, case: EvalCase, trace: CaseTrace) -> float:
        answer = trace.last_answer
        if not answer:
            return 0.0
        score = 3.5
        if len(answer) >= 20:
            score += 0.5
        if any(k in answer for k in ["元", "预估", "推荐", "抱歉", "已"]):
            score += 0.5
        if "无法" in answer or "不能" in answer:
            score = max(score, 4.0)  # 拒答类回答简洁明确即可
        return min(score, 5.0)


class ArkJudge(Judge):
    """火山方舟 Judge：温度 0、固定 rubric、结构化 JSON 输出。"""

    def __init__(self) -> None:
        require_ark_env()

    def score(self, case: EvalCase, trace: CaseTrace) -> float:
        rubric = case.judge_rubric or "相关性、完整性、语气得体程度"
        prompt = (
            f"按以下量表给客服回答打分（0-5分）：{rubric}。\n"
            f"用户问题：{case.messages[-1] if case.messages else ''}\n"
            f"回答：{trace.last_answer}\n"
            '只输出 JSON：{"score": <0-5数字>, "reason": "<一句话理由>"}'
        )
        raw = ark_chat([{"role": "user", "content": prompt}], temperature=0.0)
        try:
            return float(json.loads(raw)["score"])
        except (ValueError, KeyError, TypeError):
            return 0.0
