# Hybrid VCS Database Project

**Enterprise-grade database architecture with Supabase PostgreSQL and Grafana monitoring**

This project extends Hybrid VCS with a scalable database layer using Supabase (PostgreSQL) and Grafana dashboards for comprehensive monitoring and analytics.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    HYBRID VCS DATABASE PROJECT                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐    │
│  │  Local VCS   │     │ Spider Entity │     │  Compliance  │    │
│  │   (Git+SQL)  │     │  (Crawler)   │     │  (TIA/DPF)   │    │
│  └──────┬───────┘     └──────┬───────┘     └──────┬───────┘    │
│         │                    │                    │            │
│         └────────────────────┼────────────────────┘            │
│                              │                                 │
│                    ┌─────────▼─────────┐                      │
│                    │  Sync Service        │                      │
│                    │  (database/sync_)    │                      │
│                    └─────────┬─────────┘                      │
│                              │                                 │
│         ┌────────────────────┼────────────────────┐          │
│         │                    │                    │          │
│  ┌──────▼───────┐     ┌──────▼───────┐     ┌──────▼───────┐   │
│  │   Supabase   │     │   Grafana    │     │  Prometheus  │   │
│  │  (PostgreSQL)│     │  (Dashboard) │     │  (Metrics)   │   │
│  └──────────────┘     └──────────────┘     └──────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
hybrid-vcs-project/
├── config/
│   └── supabase_config.json          # Supabase connection settings
├── database/
│   ├── supabase_schema.sql           # PostgreSQL schema with partitioning
│   └── sync_service.py               # Bidirectional sync service
├── monitoring/
│   ├── grafana_dashboard.json        # Pre-configured Grafana dashboards
│   └── datasource.yaml               # Grafana data source config
├── scripts/
│   ├── setup_grafana.py              # Grafana setup (Disk D support)
│   └── migrate_to_supabase.py        # SQLite → PostgreSQL migration
├── docker-compose.supabase.yml       # Local Supabase stack
└── DATABASE_PROJECT_README.md        # This file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start Local Supabase Stack

```bash
# Start all services (Supabase, Grafana, Prometheus)
docker-compose -f docker-compose.supabase.yml up -d

# Services will be available at:
# - Supabase Studio: http://localhost:54323
# - Supabase REST API: http://localhost:54321
# - Grafana: http://localhost:3000 (admin/admin)
# - Prometheus: http://localhost:9090
```

### 3. Setup Grafana (Disk D)

```bash
# Run Grafana setup script (detects Disk D installation)
python scripts/setup_grafana.py

# Or specify custom path
python scripts/setup_grafana.py --grafana-path "D:/Grafana"

# Start Grafana with the generated script
D:/Grafana/start_grafana.bat
```

### 4. Migrate Existing Data

```bash
# Migrate all SQLite data to Supabase
python scripts/migrate_to_supabase.py

# Verify migration
python scripts/migrate_to_supabase.py --verify

# Dry run (see what would be migrated)
python scripts/migrate_to_supabase.py --dry-run
```

### 5. Start Sync Service

```bash
# One-time sync
python database/sync_service.py --mode once

# Continuous sync (every 5 minutes)
python database/sync_service.py --mode continuous

# Sync specific table
python database/sync_service.py --table vcs_snapshots --mode once
```

## 📊 Database Schema

### Core Tables

| Table | Description | Partitioning |
|-------|-------------|--------------|
| `vcs_snapshots` | VCS state data | By date (yearly) |
| `file_commits` | Git commit mappings | - |
| `crawl_data` | Spider crawl results | By date (yearly) |
| `spider_sessions` | Crawl session metadata | By date (yearly) |
| `subprocessors` | Compliance subprocessor inventory | - |
| `compliance_records` | Generated TIA/DPIA documents | By date (yearly) |
| `system_metrics` | Performance metrics for Grafana | By date (yearly) |

### Views for Grafana

- `vcs_activity_summary` - Hourly VCS activity metrics
- `spider_crawl_metrics` - Crawl session statistics
- `compliance_status_overview` - Compliance status by jurisdiction
- `data_growth_trend` - Storage growth tracking

## 📈 Grafana Dashboards

### Available Dashboards

1. **VCS Activity Dashboard**
   - Hourly snapshot counts
   - Data size trends
   - Commit activity

2. **Spider Metrics Dashboard**
   - Pages crawled per session
   - Crawl success/failure rates
   - Average content size

3. **Compliance Status Dashboard**
   - Subprocessor risk scores
   - DPF certification status
   - TIA completion tracking

4. **Data Growth Dashboard**
   - Table size trends
   - Growth rate predictions
   - Storage utilization

## 🔧 Configuration

### Supabase Configuration

Edit `config/supabase_config.json`:

```json
{
  "supabase": {
    "url": "https://your-project.supabase.co",
    "service_role_key": "your-service-role-key"
  },
  "sync_settings": {
    "batch_size": 1000,
    "sync_interval_seconds": 300,
    "tables_to_sync": [
      "vcs_snapshots",
      "crawl_data",
      "compliance_records"
    ]
  }
}
```

### Environment Variables

```bash
# Supabase
export SUPABASE_URL="https://your-project.supabase.co"
export SUPABASE_SERVICE_ROLE_KEY="your-service-role-key"
export SUPABASE_DB_PASSWORD="your-db-password"

# Local paths
export HYBRID_VCS="./hybrid_repo"
export SPIDER_DB="./spider_data.db"
export COMPLIANCE_DB="./compliance.db"
```

## 🔄 Data Synchronization

### Sync Modes

- **One-time**: Single sync operation
- **Continuous**: Background sync every 5 minutes (configurable)
- **Metrics only**: Just record system metrics

### Conflict Resolution

- `timestamp_wins`: Most recent update wins (default)
- `local_wins`: Local SQLite data takes precedence
- `remote_wins`: Supabase data takes precedence

## 📊 Monitoring & Alerting

### System Metrics Tracked

- Database sizes (SQLite and PostgreSQL)
- Table row counts
- Sync operation counts
- Error rates
- Data growth rates

### Prometheus Integration

Metrics are exposed for Prometheus scraping at `http://localhost:9090/metrics`

### Alerting Rules (Example)

```yaml
# High data growth alert
- alert: HighDataGrowth
  expr: data_growth_rate > 100  # MB per day
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High data growth detected"

# Sync failure alert
- alert: SyncFailure
  expr: sync_errors > 0
  for: 1m
  labels:
    severity: critical
```

## 🌱 Scalability Features

### Table Partitioning

Large tables are partitioned by date for optimal query performance:

```sql
-- Automatic partition creation
CREATE TABLE vcs_snapshots_2024 PARTITION OF vcs_snapshots
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### Data Retention

Configure automatic archival of old data:

```python
# In sync_service.py
ARCHIVE_AFTER_DAYS = 90  # Archive data older than 90 days
```

### Caching Strategy

- LRU cache for frequently accessed state data
- Connection pooling for database efficiency
- Batch operations for bulk inserts

## 🔒 Security

### Row-Level Security (RLS)

All tables have RLS policies enabled. Customize in `supabase_schema.sql`:

```sql
CREATE POLICY "Allow authenticated" ON vcs_snapshots
    FOR ALL USING (auth.role() = 'authenticated');
```

### Data Encryption

- At-rest: PostgreSQL native encryption
- In-transit: SSL/TLS required
- Backups: Encrypted storage buckets

## 🛠️ Troubleshooting

### Common Issues

**Sync service fails to connect**
```bash
# Check Supabase credentials
python database/sync_service.py --mode once --direction to_supabase
```

**Grafana not showing data**
```bash
# Verify data source
python scripts/setup_grafana.py --check-only

# Test connection
curl http://localhost:54321/health
```

**Migration errors**
```bash
# Check SQLite database integrity
sqlite3 hybrid_repo/state.db "PRAGMA integrity_check;"

# Verbose migration
python scripts/migrate_to_supabase.py --verify
```

## 📚 API Reference

### Sync Service API

```python
from database.sync_service import SupabaseSyncService, SyncConfig

config = SyncConfig(
    supabase_url="https://...",
    supabase_key="...",
    sync_interval_seconds=300
)

service = SupabaseSyncService(config)

# Sync all tables
results = service.sync_all("bidirectional")

# Sync specific table
results = service.sync_table("vcs_snapshots", "to_supabase")

# Start continuous sync
await service.start_continuous_sync()
```

### Migration API

```python
from scripts.migrate_to_supabase import MigrationManager

migrator = MigrationManager(
    sqlite_paths={
        'vcs': './hybrid_repo/state.db',
        'spider': './spider_data.db',
        'compliance': './compliance.db'
    },
    supabase_url="https://...",
    supabase_key="..."
)

# Run full migration
results = migrator.run_full_migration()

# Verify
verification = migrator.verify_migration()
```

## 🤝 Integration with Existing Hybrid VCS

The database project is designed to work seamlessly with existing Hybrid VCS installations:

1. **No data loss**: Original SQLite databases remain functional
2. **Gradual migration**: Sync data incrementally
3. **Fallback support**: Local-first operation continues if Supabase is unavailable
4. **Hybrid mode**: Use both local SQLite and cloud PostgreSQL simultaneously

## 📈 Future Enhancements

- [ ] Multi-region Supabase deployment
- [ ] Real-time WebSocket subscriptions
- [ ] Machine learning analytics pipeline
- [ ] Automated backup to S3-compatible storage
- [ ] GraphQL API layer
- [ ] Mobile app for monitoring

## 📄 License

This database project is part of Hybrid VCS and follows the same license terms.

## 🆘 Support

For issues or questions:
- Check the [troubleshooting section](#troubleshooting)
- Review logs in `grafana/logs/` and `hybrid_repo/logs/`
- Open an issue with logs and configuration details
