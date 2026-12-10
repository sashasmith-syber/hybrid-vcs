-- Hybrid VCS Database Schema for Supabase (PostgreSQL)
-- This schema mirrors the current SQLite structure with enhancements for scalability

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search

-- ============================================
-- VCS CORE TABLES
-- ============================================

-- VCS Snapshots (replaces state.db state table)
CREATE TABLE IF NOT EXISTS vcs_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    key TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    data JSONB NOT NULL,
    data_size_bytes INTEGER,
    commit_hash TEXT,
    tags TEXT[],
    metadata JSONB DEFAULT '{}',
    
    -- Partitioning support for large datasets
    created_date DATE NOT NULL DEFAULT CURRENT_DATE
) PARTITION BY RANGE (created_date);

-- Create initial partitions
CREATE TABLE vcs_snapshots_2024 PARTITION OF vcs_snapshots
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE vcs_snapshots_2025 PARTITION OF vcs_snapshots
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

-- Index for efficient queries
CREATE INDEX idx_vcs_snapshots_key ON vcs_snapshots(key);
CREATE INDEX idx_vcs_snapshots_created ON vcs_snapshots(created_at DESC);
CREATE INDEX idx_vcs_snapshots_tags ON vcs_snapshots USING GIN(tags);
CREATE INDEX idx_vcs_snapshots_data_gin ON vcs_snapshots USING GIN(data);

-- File Commits (replaces file_commits table)
CREATE TABLE IF NOT EXISTS file_commits (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    file_hash TEXT NOT NULL,
    commit_hash TEXT NOT NULL,
    file_path TEXT,
    compressed_size_bytes INTEGER,
    original_size_bytes INTEGER,
    compression_ratio DECIMAL(5,2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(file_hash, commit_hash)
);

CREATE INDEX idx_file_commits_hash ON file_commits(file_hash);
CREATE INDEX idx_file_commits_commit ON file_commits(commit_hash);
CREATE INDEX idx_file_commits_created ON file_commits(created_at DESC);

-- ============================================
-- SPIDER ENTITY TABLES
-- ============================================

-- Crawl Sessions (enhanced from spider_entity.py)
CREATE TABLE IF NOT EXISTS spider_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id INTEGER,
    start_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    end_time TIMESTAMPTZ,
    pages_crawled INTEGER DEFAULT 0,
    pages_failed INTEGER DEFAULT 0,
    config JSONB,
    status TEXT DEFAULT 'running',
    total_time_seconds INTEGER,
    created_date DATE NOT NULL DEFAULT CURRENT_DATE
) PARTITION BY RANGE (created_date);

CREATE TABLE spider_sessions_2024 PARTITION OF spider_sessions
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE spider_sessions_2025 PARTITION OF spider_sessions
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

CREATE INDEX idx_spider_sessions_start ON spider_sessions(start_time DESC);
CREATE INDEX idx_spider_sessions_status ON spider_sessions(status);

-- Crawl Data (enhanced from spider_entity.py pages table)
CREATE TABLE IF NOT EXISTS crawl_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    url TEXT NOT NULL,
    title TEXT,
    content_hash TEXT,
    content_length INTEGER,
    status_code INTEGER,
    crawl_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    depth INTEGER DEFAULT 0,
    parent_url TEXT,
    links_found TEXT[],
    metadata JSONB DEFAULT '{}',
    content_preview TEXT,
    spider_session_id UUID REFERENCES spider_sessions(id),
    created_date DATE NOT NULL DEFAULT CURRENT_DATE
) PARTITION BY RANGE (created_date);

CREATE TABLE crawl_data_2024 PARTITION OF crawl_data
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE crawl_data_2025 PARTITION OF crawl_data
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

CREATE INDEX idx_crawl_data_url ON crawl_data(url);
CREATE INDEX idx_crawl_data_crawl_time ON crawl_data(crawl_time DESC);
CREATE INDEX idx_crawl_data_session ON crawl_data(spider_session_id);
CREATE INDEX idx_crawl_data_content_hash ON crawl_data(content_hash);
CREATE INDEX idx_crawl_data_title_trgm ON crawl_data USING GIN(title gin_trgm_ops);

-- ============================================
-- COMPLIANCE TABLES (from compliance platform)
-- ============================================

-- Subprocessors (enhanced from compliance_database.py)
CREATE TABLE IF NOT EXISTS subprocessors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    legal_name TEXT,
    address TEXT,
    jurisdiction TEXT NOT NULL,
    entity_type TEXT DEFAULT 'subprocessor',
    services TEXT[],
    data_categories TEXT[],
    dpf_certified BOOLEAN DEFAULT FALSE,
    dpf_url TEXT,
    tia_completed BOOLEAN DEFAULT FALSE,
    tia_completion_date TIMESTAMPTZ,
    risk_score INTEGER CHECK (risk_score >= 0 AND risk_score <= 100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_subprocessors_name ON subprocessors(name);
CREATE INDEX idx_subprocessors_jurisdiction ON subprocessors(jurisdiction);
CREATE INDEX idx_subprocessors_dpf ON subprocessors(dpf_certified);
CREATE INDEX idx_subprocessors_risk ON subprocessors(risk_score);

-- Data Processing Activities
CREATE TABLE IF NOT EXISTS data_processing_activities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    activity_name TEXT NOT NULL,
    purpose TEXT,
    legal_basis TEXT,
    data_categories TEXT[],
    retention_period TEXT,
    subprocessor_id UUID REFERENCES subprocessors(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_processing_activities_subprocessor ON data_processing_activities(subprocessor_id);

-- Data Transfers
CREATE TABLE IF NOT EXISTS data_transfers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_jurisdiction TEXT NOT NULL,
    destination_jurisdiction TEXT NOT NULL,
    transfer_mechanism TEXT, -- SCCs, adequacy, etc.
    subprocessor_id UUID REFERENCES subprocessors(id),
    tia_reference TEXT,
    risk_assessment_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_data_transfers_subprocessor ON data_transfers(subprocessor_id);
CREATE INDEX idx_data_transfers_source_dest ON data_transfers(source_jurisdiction, destination_jurisdiction);

-- Legal Frameworks
CREATE TABLE IF NOT EXISTS legal_frameworks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    jurisdiction TEXT NOT NULL,
    framework_name TEXT NOT NULL, -- FISA 702, EO 12333, PDPA, etc.
    description TEXT,
    safeguards TEXT[],
    redress_mechanisms TEXT[],
    risk_level TEXT CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_legal_frameworks_jurisdiction ON legal_frameworks(jurisdiction);
CREATE INDEX idx_legal_frameworks_name ON legal_frameworks(framework_name);

-- Risk Assessments
CREATE TABLE IF NOT EXISTS risk_assessments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    subprocessor_id UUID REFERENCES subprocessors(id),
    risk_score INTEGER CHECK (risk_score >= 0 AND risk_score <= 100),
    risk_level TEXT CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    risk_factors JSONB DEFAULT '[]',
    mitigating_measures JSONB DEFAULT '[]',
    residual_risk_score INTEGER,
    review_date TIMESTAMPTZ,
    next_review_date TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_risk_assessments_subprocessor ON risk_assessments(subprocessor_id);
CREATE INDEX idx_risk_assessments_score ON risk_assessments(risk_score);
CREATE INDEX idx_risk_assessments_review ON risk_assessments(next_review_date);

-- Compliance Records
CREATE TABLE IF NOT EXISTS compliance_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    record_type TEXT NOT NULL, -- TIA, DPIA, audit, etc.
    title TEXT NOT NULL,
    document_id TEXT UNIQUE,
    exporter_name TEXT,
    importer_name TEXT,
    content JSONB NOT NULL,
    format TEXT DEFAULT 'json', -- json, markdown, html
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_date DATE NOT NULL DEFAULT CURRENT_DATE
) PARTITION BY RANGE (created_date);

CREATE TABLE compliance_records_2024 PARTITION OF compliance_records
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE compliance_records_2025 PARTITION OF compliance_records
    FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');

CREATE INDEX idx_compliance_records_type ON compliance_records(record_type);
CREATE INDEX idx_compliance_records_generated ON compliance_records(generated_at DESC);

-- ============================================
-- ANALYTICS & MONITORING TABLES
-- ============================================

-- System Metrics (for Grafana)
CREATE TABLE IF NOT EXISTS system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_name TEXT NOT NULL,
    metric_value DECIMAL(18,6),
    metric_type TEXT, -- gauge, counter, histogram
    labels JSONB DEFAULT '{}',
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_date DATE NOT NULL DEFAULT CURRENT_DATE
) PARTITION BY RANGE (created_date);

CREATE TABLE system_metrics_2024 PARTITION OF system_metrics
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

CREATE INDEX idx_system_metrics_name ON system_metrics(metric_name);
CREATE INDEX idx_system_metrics_timestamp ON system_metrics(timestamp DESC);

-- Data Growth Tracking
CREATE TABLE IF NOT EXISTS data_growth_stats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name TEXT NOT NULL,
    row_count BIGINT,
    size_bytes BIGINT,
    growth_rate_daily DECIMAL(10,2),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_growth_stats_table ON data_growth_stats(table_name);
CREATE INDEX idx_growth_stats_recorded ON data_growth_stats(recorded_at DESC);

-- ============================================
-- ROW LEVEL SECURITY POLICIES
-- ============================================

-- Enable RLS on all tables
ALTER TABLE vcs_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE crawl_data ENABLE ROW LEVEL SECURITY;
ALTER TABLE subprocessors ENABLE ROW LEVEL SECURITY;
ALTER TABLE compliance_records ENABLE ROW LEVEL SECURITY;

-- Create policies (customize based on your auth setup)
CREATE POLICY "Allow all" ON vcs_snapshots FOR ALL USING (true);
CREATE POLICY "Allow all" ON crawl_data FOR ALL USING (true);
CREATE POLICY "Allow all" ON subprocessors FOR ALL USING (true);
CREATE POLICY "Allow all" ON compliance_records FOR ALL USING (true);

-- ============================================
-- FUNCTIONS & TRIGGERS
-- ============================================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to tables with updated_at
CREATE TRIGGER update_subprocessors_updated_at BEFORE UPDATE ON subprocessors
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_processing_activities_updated_at BEFORE UPDATE ON data_processing_activities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_data_transfers_updated_at BEFORE UPDATE ON data_transfers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
CREATE TRIGGER update_risk_assessments_updated_at BEFORE UPDATE ON risk_assessments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to calculate data growth
CREATE OR REPLACE FUNCTION calculate_data_growth()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN 
        SELECT 
            schemaname,
            tablename,
            pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
        FROM pg_tables 
        WHERE schemaname = 'public'
        AND tablename IN ('vcs_snapshots', 'crawl_data', 'compliance_records', 'spider_sessions')
    LOOP
        INSERT INTO data_growth_stats (table_name, row_count, size_bytes)
        SELECT 
            rec.tablename,
            COUNT(*),
            rec.size_bytes
        FROM pg_tables 
        WHERE tablename = rec.tablename;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================
-- VIEWS FOR GRAFANA DASHBOARDS
-- ============================================

-- VCS Activity Summary
CREATE OR REPLACE VIEW vcs_activity_summary AS
SELECT 
    DATE_TRUNC('hour', created_at) as hour,
    COUNT(*) as snapshot_count,
    SUM(data_size_bytes) as total_data_size,
    COUNT(DISTINCT commit_hash) as unique_commits
FROM vcs_snapshots
GROUP BY DATE_TRUNC('hour', created_at)
ORDER BY hour DESC;

-- Spider Crawl Metrics
CREATE OR REPLACE VIEW spider_crawl_metrics AS
SELECT 
    s.id as session_id,
    s.start_time,
    s.end_time,
    s.pages_crawled,
    s.pages_failed,
    s.status,
    s.total_time_seconds,
    COUNT(c.id) as actual_pages,
    AVG(c.content_length) as avg_content_length
FROM spider_sessions s
LEFT JOIN crawl_data c ON c.spider_session_id = s.id
GROUP BY s.id, s.start_time, s.end_time, s.pages_crawled, s.pages_failed, s.status, s.total_time_seconds
ORDER BY s.start_time DESC;

-- Compliance Status Overview
CREATE OR REPLACE VIEW compliance_status_overview AS
SELECT 
    jurisdiction,
    COUNT(*) as total_subprocessors,
    SUM(CASE WHEN dpf_certified THEN 1 ELSE 0 END) as dpf_certified_count,
    SUM(CASE WHEN tia_completed THEN 1 ELSE 0 END) as tia_completed_count,
    AVG(risk_score) as avg_risk_score,
    COUNT(CASE WHEN risk_score > 70 THEN 1 END) as high_risk_count
FROM subprocessors
GROUP BY jurisdiction;

-- Data Growth Trend
CREATE OR REPLACE VIEW data_growth_trend AS
SELECT 
    table_name,
    DATE_TRUNC('day', recorded_at) as day,
    AVG(size_bytes) as avg_size_bytes,
    AVG(growth_rate_daily) as avg_growth_rate
FROM data_growth_stats
GROUP BY table_name, DATE_TRUNC('day', recorded_at)
ORDER BY day DESC;

-- ============================================
-- INITIAL DATA (Optional)
-- ============================================

-- Insert sample legal frameworks
INSERT INTO legal_frameworks (jurisdiction, framework_name, description, risk_level) VALUES
('United States', 'FISA Section 702', 'Foreign Intelligence Surveillance Act Section 702 allows surveillance of non-US persons', 'high'),
('United States', 'Executive Order 12333', 'US intelligence activities authorization', 'high'),
('United States', 'Executive Order 14086', 'Enhancing Safeguards for US Signals Intelligence', 'medium'),
('Singapore', 'PDPA', 'Personal Data Protection Act 2012', 'medium'),
('Singapore', 'CPC', 'Criminal Procedure Code', 'medium'),
('European Union', 'GDPR', 'General Data Protection Regulation', 'low'),
('United Kingdom', 'UK GDPR', 'UK General Data Protection Regulation', 'low')
ON CONFLICT DO NOTHING;

COMMENT ON TABLE vcs_snapshots IS 'Stores Hybrid VCS state snapshots with partitioning by date';
COMMENT ON TABLE crawl_data IS 'Web crawl data from Spider Entity with full-text search support';
COMMENT ON TABLE subprocessors IS 'Compliance subprocessor inventory with risk scoring';
COMMENT ON TABLE compliance_records IS 'Generated compliance documents (TIA, DPIA, etc.)';
