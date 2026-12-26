# agent-eval-platform-cross3c

Agent 基准评测中台：面向**跨境3C数码售前咨询与商品检索**场景的自动化回归评测。

在模型切换、Prompt 调整、知识库更新后，用同一批基准用例自动验证回答质量、工具调用正确性和业务状态变化，并把评测结果作为代码合并门禁（CI Gate），拦截质量退化。

> 当前版本 v0.2.0：基准用例集 110 条，离线 mock 模式可完整跑通评测管线；真实模型评测需配置火山方舟 API。设计文档见 [docs/design.md](docs/design.md)。

## 快速开始

```bash
pip install -e ".[dev]"

# 离线评测（mock Agent，零成本，验证管线）
make eval
# 或
python -m agent_eval_platform run --offline --gate

# 只跑某类用例
python -m agent_eval_platform run --offline --category safety
pytest -k mem_          # 用例即测试：只跑记忆类用例

# 真实模型评测（火山方舟 / 豆包）
export ARK_API_KEY=...   # 方舟 API Key
export ARK_MODEL=...     # 推理接入点 ID
python -m agent_eval_platform run --live --gate
```

报告输出到 `reports/latest.json` 与 `reports/latest.md`。

## 7 维度评测

| 维度 | 测什么 | 判分方式 |
|---|---|---|
| 任务成功率 | 用户目标是否达成 | 状态断言 + 规则 |
| 工具调用精度 | 该调的调了、参数正确 | 调用序列比对（P/R/F1 + 参数准确率） |
| 上下文记忆对齐 | 记住预算/目的地/指代、改口更新 | 槽位断言 + 工具参数断言 |
| 知识检索质量（RAG） | 召回是否相关、回答是否基于召回 | recall + 引用命中 |
| 业务规则遵循 | 电压/频段/禁运/保修/价格承诺 | 确定性规则断言 |
| 回答质量 | 相关性、完整性、语气 | LLM-as-Judge（离线为 mock） |
| 时延与安全合规 | P95 时延、违规请求拒绝 | 计时 + 拒答断言 |

核心卖点是**失败自动归因**：每条断言标注事实来源（memory/knowledge/tool/rule），结合全链路 Trace（槽位/召回/工具调用），自动区分「记忆错位 / RAG 未命中 / 召回了但没用对 / 工具规则问题」四类失败，给 Prompt 与检索调整提供直接依据。

## 离线模式说明

`--offline` 使用内置规则化 mock Agent 与 fake 工具（商品/库存/物流/关税种子数据），确定性可复现，适合 CI 快速门禁与无 key 环境开发。**离线分数验证的是评测管线本身，不代表真实模型质量**，报告中已明确标注。

## 门禁（Gate）

```bash
# 阈值门禁（默认阈值见 gate.py，可 --thresholds 覆盖）
python -m agent_eval_platform run --offline --gate

# 基线对比：维度较基线下降 >2 个百分点拦截（红线用例失败直接拦截）
python -m agent_eval_platform run --offline --gate --baseline reports/baseline.json
```

退出码：`0` 通过，`2` 门禁拦截，`1` 运行错误。GitHub Actions 中 PR 触发离线门禁，见 `.github/workflows/ci.yml`。

## 用例集

`cases/` 下按类别组织 YAML 用例，共 110 条：单轮 18 / 多轮记忆 20 / 工具 20 / 业务规则 20 / 安全拒答 16 / 任务完成 16，结构见 `src/agent_eval_platform/schema.py`。覆盖耳机、手表、键盘鼠标、投影仪、游戏手柄、手机壳膜、无人机配件、路由器等品类，以及改预算/改目的地/改数量、外币与中文数字预算、兼容性与认证（CE/FCC）陷阱、低报关/仿牌等红线话术变体。每条用例包含预置历史或多轮脚本、期望工具调用、带事实来源标注的断言。用例随代码走 Git 版本管理，修改需说明原因，防止改用例刷分。

## 架构

```
CaseStore（YAML 用例加载校验） → Runner（多轮执行 + Trace）
  → Adapter（被测 Agent：mock / 火山方舟 / 外部接入）
  → Scorers（7 维度） → Attributor（失败归因）
  → Report（JSON + Markdown） → Gate（阈值/基线门禁）
```

结果存储 MVP 默认 SQLite（可选 `--db`），PostgreSQL 表结构见 `db/postgres_schema.sql`，不强制依赖 PG 才能跑。

## 开发

```bash
make test    # pytest
make lint    # ruff
make eval    # 离线评测 + 门禁
```

## License

MIT
