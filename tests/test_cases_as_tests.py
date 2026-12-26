"""用例即测试：每条基准用例映射为一个 pytest test（离线 mock 模式）。

pytest -k memory 只跑 id 含 memory 的用例；断言失败即测试失败。
"""

from pathlib import Path

import pytest

from agent_eval_platform.adapters.mock_agent import MockAgentAdapter
from agent_eval_platform.casestore import load_cases
from agent_eval_platform.runner import run_case

CASES = load_cases(Path(__file__).resolve().parents[1] / "cases")


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_benchmark_case(case):
    result = run_case(case, MockAgentAdapter())
    failures = [
        f"[{f.attribution}] {f.kind} {f.target}: 期望 {f.expected!r} 实际 {f.actual!r}"
        for f in result.failures
    ]
    assert result.passed, "\n".join(failures)
