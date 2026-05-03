-- Part 7: Storage Schema DDL
-- SQL schema for storing cleaned records, quality verdicts, and metrics

-- ============================================
-- Main Tables
-- ============================================

-- News events (cleaned/ingested records)
CREATE TABLE IF NOT EXISTS news_events (
    id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    date TIMESTAMP NOT NULL,
    source TEXT NOT NULL,
    market TEXT NOT NULL CHECK (market IN ('ANZ', 'SEA', 'APAC', 'Global')),
    url TEXT NOT NULL UNIQUE,
    confidence_score REAL DEFAULT 0.5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ingestion_timestamp TIMESTAMP NOT NULL
);

-- Quality check results (one row per record per check type)
CREATE TABLE IF NOT EXISTS quality_verdicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT NOT NULL,
    check_type TEXT NOT NULL,  -- 'rule-based' or 'llm-based'
    check_name TEXT NOT NULL,  -- e.g., 'semantic_accuracy'
    verdict TEXT NOT NULL CHECK (verdict IN ('PASS', 'FAIL', 'REVIEW', 'AMBIGUOUS')),
    confidence REAL,  -- 0.0-1.0 for LLM checks
    details JSON,  -- Complete check output
    cost_usd REAL DEFAULT 0.0,
    latency_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (record_id) REFERENCES news_events(id),
    UNIQUE(record_id, check_type, check_name)
);

-- Human review queue
CREATE TABLE IF NOT EXISTS review_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT NOT NULL,
    severity TEXT CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH')),
    issues JSON NOT NULL,  -- List of quality issues
    resolution_status TEXT DEFAULT 'pending' CHECK (resolution_status IN ('pending', 'reviewed', 'resolved', 'rejected')),
    reviewer_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    FOREIGN KEY (record_id) REFERENCES news_events(id)
);

-- ============================================
-- Aggregated Metrics Tables
-- ============================================

-- Daily quality metrics (for dashboards and trends)
CREATE TABLE IF NOT EXISTS daily_metrics (
    date DATE PRIMARY KEY,
    total_records_ingested INTEGER,
    rule_pass_count INTEGER,
    rule_fail_count INTEGER,
    rule_pass_rate REAL,
    semantic_accuracy_pass INTEGER,
    semantic_accuracy_fail INTEGER,
    semantic_accuracy_ambiguous INTEGER,
    entity_resolution_pass INTEGER,
    entity_resolution_fail INTEGER,
    entity_resolution_ambiguous INTEGER,
    source_credibility_pass INTEGER,
    source_credibility_fail INTEGER,
    source_credibility_ambiguous INTEGER,
    review_queue_size INTEGER,
    review_queue_resolved INTEGER,
    total_cost_usd REAL,
    avg_latency_ms REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- LLM cost tracking
CREATE TABLE IF NOT EXISTS llm_cost_tracking (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE NOT NULL,
    model TEXT NOT NULL,  -- 'claude-3-haiku', 'claude-3-sonnet', etc.
    check_type TEXT NOT NULL,
    tokens_input INTEGER,
    tokens_output INTEGER,
    calls_count INTEGER,
    cost_usd REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(date, model, check_type)
);

-- Prompt versions and eval results
CREATE TABLE IF NOT EXISTS prompt_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    check_type TEXT NOT NULL,
    version TEXT NOT NULL,  -- e.g., 'v1', 'v2'
    prompt_text TEXT NOT NULL,
    model TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT,
    UNIQUE(check_type, version)
);

CREATE TABLE IF NOT EXISTS eval_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt_version_id INTEGER NOT NULL,
    eval_date DATE NOT NULL,
    precision REAL,
    recall REAL,
    f1_score REAL,
    accuracy REAL,
    samples_correct INTEGER,
    samples_total INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prompt_version_id) REFERENCES prompt_versions(id)
);

-- ============================================
-- Indexes for Performance
-- ============================================

CREATE INDEX IF NOT EXISTS idx_verdicts_record_id ON quality_verdicts(record_id);
CREATE INDEX IF NOT EXISTS idx_verdicts_check_type ON quality_verdicts(check_type);
CREATE INDEX IF NOT EXISTS idx_verdicts_created_at ON quality_verdicts(created_at);

CREATE INDEX IF NOT EXISTS idx_review_queue_status ON review_queue(resolution_status);
CREATE INDEX IF NOT EXISTS idx_review_queue_severity ON review_queue(severity);
CREATE INDEX IF NOT EXISTS idx_review_queue_created_at ON review_queue(created_at);

CREATE INDEX IF NOT EXISTS idx_daily_metrics_date ON daily_metrics(date);
CREATE INDEX IF NOT EXISTS idx_cost_tracking_date ON llm_cost_tracking(date);
CREATE INDEX IF NOT EXISTS idx_cost_tracking_model ON llm_cost_tracking(model);

-- ============================================
-- Views for Easy Reporting
-- ============================================

-- Overall quality summary
CREATE VIEW IF NOT EXISTS v_quality_summary AS
SELECT
    COUNT(DISTINCT ne.id) as total_records,
    SUM(CASE WHEN qv.verdict = 'PASS' THEN 1 ELSE 0 END) as pass_count,
    SUM(CASE WHEN qv.verdict = 'FAIL' THEN 1 ELSE 0 END) as fail_count,
    SUM(CASE WHEN qv.verdict = 'REVIEW' THEN 1 ELSE 0 END) as review_count,
    ROUND(100.0 * SUM(CASE WHEN qv.verdict = 'PASS' THEN 1 ELSE 0 END) / 
          COUNT(DISTINCT ne.id), 2) as pass_rate_pct
FROM news_events ne
LEFT JOIN quality_verdicts qv ON ne.id = qv.record_id;

-- LLM check specific results
CREATE VIEW IF NOT EXISTS v_llm_check_results AS
SELECT
    qv.check_name,
    COUNT(*) as total_checks,
    SUM(CASE WHEN qv.verdict = 'PASS' THEN 1 ELSE 0 END) as pass_count,
    SUM(CASE WHEN qv.verdict = 'FAIL' THEN 1 ELSE 0 END) as fail_count,
    SUM(CASE WHEN qv.verdict = 'REVIEW' THEN 1 ELSE 0 END) as review_count,
    ROUND(AVG(qv.confidence), 3) as avg_confidence,
    ROUND(SUM(qv.cost_usd), 4) as total_cost,
    ROUND(AVG(qv.latency_ms), 1) as avg_latency_ms
FROM quality_verdicts qv
WHERE qv.check_type = 'llm-based'
GROUP BY qv.check_name;

-- Review queue backlog
CREATE VIEW IF NOT EXISTS v_review_backlog AS
SELECT
    severity,
    COUNT(*) as count,
    ROUND(100.0 * COUNT(*) / 
          (SELECT COUNT(*) FROM review_queue WHERE resolution_status = 'pending'), 2) as pct_of_total
FROM review_queue
WHERE resolution_status = 'pending'
GROUP BY severity
ORDER BY 
    CASE WHEN severity = 'HIGH' THEN 1 
         WHEN severity = 'MEDIUM' THEN 2 
         ELSE 3 END;

-- Top failing issue reasons
CREATE VIEW IF NOT EXISTS v_top_failure_reasons AS
SELECT
    json_extract(rq.issues, '$[0]') as issue_type,
    COUNT(*) as count
FROM review_queue rq
WHERE rq.resolution_status = 'pending'
GROUP BY issue_type
ORDER BY count DESC
LIMIT 10;

-- Cost summary by model
CREATE VIEW IF NOT EXISTS v_cost_summary_by_model AS
SELECT
    model,
    SUM(calls_count) as total_calls,
    SUM(tokens_input) as total_input_tokens,
    SUM(tokens_output) as total_output_tokens,
    ROUND(SUM(cost_usd), 4) as total_cost,
    ROUND(AVG(cost_usd), 6) as avg_cost_per_day
FROM llm_cost_tracking
GROUP BY model
ORDER BY total_cost DESC;

-- ============================================
-- Sample Data Initialization
-- ============================================

-- Insert sample news event (for testing)
INSERT OR IGNORE INTO news_events VALUES (
    'evt_sample_001',
    'TechCorp',
    'Product Launch',
    'TechCorp Launches Revolutionary AI Platform',
    'TechCorp announced today its next-generation AI platform featuring advanced ML and NLP capabilities.',
    '2026-05-04T10:00:00Z',
    'Reuters',
    'Global',
    'https://reuters.com/article/tecor-ai-launch',
    0.92,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);

-- Insert sample quality verdict
INSERT OR IGNORE INTO quality_verdicts 
(record_id, check_type, check_name, verdict, confidence, details, cost_usd, latency_ms)
VALUES (
    'evt_sample_001',
    'rule-based',
    'format_validity',
    'PASS',
    1.0,
    json('{"issues": [], "passed": true}'),
    0.0,
    5
);
