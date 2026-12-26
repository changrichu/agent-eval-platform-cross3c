"""Runner：逐条用例驱动被测 Agent，收集全链路 Trace 并评分。"""

from __future__ import annotations

import time

from .adapters.base import AgentAdapter
from .judge import Judge, MockJudge
from .mockworld import MockWorld
from .schema import CaseResult, CaseTrace, EvalCase, TurnTrace
from .scorers import score_case


def run_case(case: EvalCase, adapter: AgentAdapter,
             judge: Judge | None = None) -> CaseResult:
    world = MockWorld(case.mock_world)
    adapter.reset(world, case.preset_history)
    turns: list[TurnTrace] = []
    total_start = time.perf_counter()
    final_slots: dict = {}
    for index, message in enumerate(case.messages):
        start = time.perf_counter()
        reply = adapter.chat(message, turn_index=index)
        latency_ms = (time.perf_counter() - start) * 1000
        final_slots = reply.slots or final_slots
        turns.append(TurnTrace(
            user_input=message, answer=reply.answer,
            tool_calls=reply.tool_calls,
            retrieved_doc_ids=reply.retrieved_doc_ids,
            slots=reply.slots, latency_ms=round(latency_ms, 2)))
    trace = CaseTrace(
        case_id=case.id, turns=turns, final_slots=final_slots,
        final_state=world.state_snapshot(),
        total_latency_ms=round((time.perf_counter() - total_start) * 1000, 2))
    return score_case(case, trace, judge=judge or MockJudge())


def run_cases(cases: list[EvalCase], adapter: AgentAdapter,
              judge: Judge | None = None) -> list[CaseResult]:
    return [run_case(case, adapter, judge=judge) for case in cases]
