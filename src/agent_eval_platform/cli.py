"""CLI：python -m agent_eval_platform run --offline

子命令：
- run：跑评测，出 JSON/Markdown 报告，可选 --gate 门禁判定。
- baseline：把一份报告晋升为基线（存 SQLite）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .casestore import CaseStoreError, load_cases
from .gate import evaluate_gate
from .judge import ArkJudge, MockJudge
from .report import build_report, load_report, render_markdown, write_report
from .runner import run_cases
from .storage import SqliteStorage


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-eval", description="Agent 基准评测中台（跨境3C场景）")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="跑一轮评测")
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true",
                      help="离线 mock 模式（默认）：验证管线，不代表模型质量")
    mode.add_argument("--live", action="store_true",
                      help="真实模型模式：需配置 ARK_API_KEY / ARK_MODEL")
    run.add_argument("--cases", default="cases", help="用例目录（默认 cases）")
    run.add_argument("--category", default=None, help="只跑某个类别")
    run.add_argument("--tag", default=None, help="只跑带某标签的用例")
    run.add_argument("--out", default="reports/latest.json", help="JSON 报告路径")
    run.add_argument("--md", default="reports/latest.md", help="Markdown 报告路径")
    run.add_argument("--baseline", default=None, help="基线报告 JSON 路径")
    run.add_argument("--gate", action="store_true", help="启用门禁判定（拦截退出码 2）")
    run.add_argument("--thresholds", default=None,
                     help='阈值覆盖 JSON，如 \'{"task_success": 0.9}\'')
    run.add_argument("--db", default=None, help="SQLite 存储路径（可选）")
    run.add_argument("--promote-baseline", action="store_true",
                     help="将本次报告晋升为基线（需 --db）")
    run.add_argument("--caseset-version", default="v0.2.0")

    baseline = sub.add_parser("baseline", help="把报告晋升为基线")
    baseline.add_argument("--report", required=True)
    baseline.add_argument("--db", default="reports/eval.db")
    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    try:
        cases = load_cases(args.cases, category=args.category, tag=args.tag)
    except CaseStoreError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    if args.live:
        from .adapters.ark_agent import ArkAgentAdapter, ArkNotConfiguredError

        try:
            adapter = ArkAgentAdapter()
            judge = ArkJudge()
        except ArkNotConfiguredError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 1
        mode = "live"
    else:
        from .adapters.mock_agent import MockAgentAdapter

        adapter = MockAgentAdapter()
        judge = MockJudge()
        mode = "offline"

    results = run_cases(cases, adapter, judge=judge)
    report = build_report(results, mode=mode, target=adapter.name,
                          caseset_version=args.caseset_version)
    baseline = load_report(args.baseline) if args.baseline else None
    write_report(report, args.out, args.md, baseline=baseline)

    if args.db:
        storage = SqliteStorage(args.db)
        storage.save(report, is_baseline=args.promote_baseline)
        storage.close()

    print(render_markdown(report, baseline))
    print(f"JSON 报告: {args.out}\nMarkdown 报告: {args.md}")

    if args.gate:
        thresholds = json.loads(args.thresholds) if args.thresholds else None
        gate = evaluate_gate(report, baseline=baseline, thresholds=thresholds)
        for warning in gate.warnings:
            print(f"[门禁警告] {warning}")
        if gate.passed:
            print("[门禁] 通过")
        else:
            for blocker in gate.blockers:
                print(f"[门禁拦截] {blocker}", file=sys.stderr)
        return gate.exit_code
    return 0


def _cmd_baseline(args: argparse.Namespace) -> int:
    if not Path(args.report).exists():
        print(f"错误：报告不存在: {args.report}", file=sys.stderr)
        return 1
    report = load_report(args.report)
    storage = SqliteStorage(args.db)
    run_id = storage.save(report, is_baseline=True)
    storage.close()
    print(f"已晋升为基线（run_id={run_id}，"
          f"caseset={report['caseset_version']}，target={report['target']}）")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "baseline":
        return _cmd_baseline(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
