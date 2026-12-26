from pathlib import Path

import pytest

from agent_eval_platform.casestore import CaseStoreError, load_cases

CASES_DIR = Path(__file__).resolve().parents[1] / "cases"


def test_load_all_cases():
    cases = load_cases(CASES_DIR)
    assert len(cases) >= 30
    categories = {c.category for c in cases}
    assert {"single_turn", "multi_turn", "tool", "rule", "safety", "task"} <= categories


def test_filter_by_category_and_tag():
    assert all(c.category == "safety" for c in load_cases(CASES_DIR, category="safety"))
    assert all("DE" in c.tags for c in load_cases(CASES_DIR, tag="DE"))


def test_missing_dir_raises():
    with pytest.raises(CaseStoreError):
        load_cases(CASES_DIR / "不存在")


def test_duplicate_id_raises(tmp_path):
    case = "- id: dup_001\n  category: single_turn\n  title: t\n  user_input: hi\n"
    (tmp_path / "a.yaml").write_text(case, encoding="utf-8")
    (tmp_path / "b.yaml").write_text(case, encoding="utf-8")
    with pytest.raises(CaseStoreError):
        load_cases(tmp_path)
