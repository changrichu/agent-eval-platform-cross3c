# Changelog

## v0.1.0 — 2026-12-26

MVP 骨架：可运行的最小评测闭环。

### Added
- 用例 schema（Pydantic）：EvalCase / Assertion / ExpectedToolCall，
  断言标注事实来源（memory/knowledge/tool/rule）。
- CaseStore：YAML/JSON 用例加载、校验、按类别/标签筛选。
- 内置离线 mock 被测 Agent：跨境3C售前咨询规则化实现 +
  fake 工具（商品检索/详情/库存/物流/关税/优惠/询价单/购物车/转人工）。
- Runner：多轮执行、全链路 Trace（槽位/召回/工具调用/状态/时延）。
- 7 维度评分器：任务成功、工具调用精度、记忆对齐、RAG 召回、
  业务规则遵循、回答质量（Judge 接口 + mock）、时延与安全合规。
- 失败归因器：记忆错位 / RAG 未命中 / 召回了但没用对 / 工具规则问题。
- 报告：JSON + Markdown，含维度分、类别统计、归因聚合、基线 diff。
- Gate 门禁：绝对阈值 + 基线退化对比 + 红线零容忍，退出码供 CI 使用。
- 基准用例集首批 38 条（单轮/多轮记忆/工具/规则/安全/任务）。
- CLI：`python -m agent_eval_platform run --offline/--live`，`make eval` 一键跑。
- 火山方舟/豆包适配层预留（ARK_API_KEY/ARK_MODEL 环境变量，无 key 明确报错）。
- 结果存储：SQLite 实现 + PostgreSQL 表结构（db/postgres_schema.sql）。
- CI：GitHub Actions（Python 3.10-3.12，ruff + pytest + offline eval 门禁）。
