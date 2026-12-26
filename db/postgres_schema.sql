-- PostgreSQL 表结构（设计文档 §5.3）
-- MVP 默认使用 SQLite 存储（storage.py），长期趋势/生产环境启用本表结构。
-- 启用方式：将 ReportStorage 协议实现替换为 PostgreSQL 版本即可，
-- 评测管线本身不强制依赖 PG。

-- 用例集版本
CREATE TABLE IF NOT EXISTS casesets (
    id SERIAL PRIMARY KEY,
    version TEXT UNIQUE NOT NULL,
    case_count INT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- 评测运行（一次完整评测）
CREATE TABLE IF NOT EXISTS eval_runs (
    id SERIAL PRIMARY KEY,
    caseset_version TEXT NOT NULL,
    target_name TEXT NOT NULL,
    model_name TEXT,
    prompt_version TEXT,
    git_commit TEXT,
    trigger TEXT,
    status TEXT NOT NULL,
    started_at TIMESTAMPTZ DEFAULT now(),
    finished_at TIMESTAMPTZ
);

-- 单条用例结果
CREATE TABLE IF NOT EXISTS case_results (
    id SERIAL PRIMARY KEY,
    run_id INT REFERENCES eval_runs(id),
    case_id TEXT NOT NULL,
    category TEXT NOT NULL,
    passed BOOLEAN NOT NULL,
    severity TEXT NOT NULL DEFAULT 'normal',
    latency_ms INT,
    trace JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- 维度分数（按运行聚合）
CREATE TABLE IF NOT EXISTS dimension_scores (
    id SERIAL PRIMARY KEY,
    run_id INT REFERENCES eval_runs(id),
    dimension TEXT NOT NULL,
    score NUMERIC NOT NULL,
    detail JSONB
);

-- 断言级结果（含归因）
CREATE TABLE IF NOT EXISTS assertion_results (
    id SERIAL PRIMARY KEY,
    case_result_id INT REFERENCES case_results(id),
    assertion_kind TEXT NOT NULL,
    source TEXT,
    passed BOOLEAN NOT NULL,
    attribution TEXT,
    expected JSONB,
    actual JSONB
);

-- 基线（每个 caseset_version + target 一条当前基线）
CREATE TABLE IF NOT EXISTS baselines (
    id SERIAL PRIMARY KEY,
    caseset_version TEXT NOT NULL,
    target_name TEXT NOT NULL,
    run_id INT REFERENCES eval_runs(id),
    promoted_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE (caseset_version, target_name)
);
