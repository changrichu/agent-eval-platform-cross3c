"""CaseStore：从 cases/ 目录加载 YAML/JSON 用例并用 Pydantic 校验。"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from .schema import EvalCase


class CaseStoreError(ValueError):
    pass


def _load_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        data = json.loads(text)
    else:
        data = yaml.safe_load(text)
    if data is None:
        return []
    if isinstance(data, dict) and "cases" in data:
        data = data["cases"]
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise CaseStoreError(f"{path}: 用例文件顶层必须是列表或含 cases 键的对象")
    return data


def load_cases(
    cases_dir: str | Path,
    category: str | None = None,
    tag: str | None = None,
) -> list[EvalCase]:
    root = Path(cases_dir)
    if not root.exists():
        raise CaseStoreError(f"用例目录不存在: {root}")
    files = sorted(
        p for p in root.rglob("*") if p.suffix in {".yaml", ".yml", ".json"} and p.is_file()
    )
    cases: list[EvalCase] = []
    seen_ids: set[str] = set()
    for path in files:
        for raw in _load_file(path):
            try:
                case = EvalCase.model_validate(raw)
            except Exception as exc:  # noqa: BLE001 - 汇总为可读错误
                raise CaseStoreError(f"{path}: 用例校验失败: {exc}") from exc
            if case.id in seen_ids:
                raise CaseStoreError(f"用例 id 重复: {case.id}（{path}）")
            seen_ids.add(case.id)
            if category and case.category != category:
                continue
            if tag and tag not in case.tags:
                continue
            cases.append(case)
    if not cases:
        raise CaseStoreError(f"{root} 下没有符合条件的用例")
    return cases
