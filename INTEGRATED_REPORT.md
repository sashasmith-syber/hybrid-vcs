# Hybrid VCS & Supabase Grafana Integration Report

## Overview

This document outlines the integration between the **Hybrid VCS** project and the **Supabase Grafana Dashboard**. The integration combines local-first version control capabilities with comprehensive cloud infrastructure monitoring.

---

## Architecture Summary

### Hybrid VCS Components
- **Backend Server**: Python-based server running on port 8081
- **Comet Browser Extension**: Captures web content directly from browser
- **Local SQLite Database**: Stores versioned content locally
- **Supabase Integration**: Syncs data to cloud for cross-device access

### Supabase Grafana Components
- **Prometheus Metrics**: Collects ~200 metrics at 1-minute granularity
- **Grafana Dashboard**: Visualizes system and database performance
- **Docker-based Deployment**: Easy local setup via docker-compose

---

## Integrated Dashboard Configuration

### Data Sources

| Source | Type | Purpose |
|--------|------|---------|
| Supabase PostgreSQL | PostgreSQL | Hybrid VCS database, compliance data |
| Prometheus | Time Series | System metrics, CPU, memory, network |

### Combined Metrics Overview

#### 1. System Metrics (from Supabase Grafana)
- CPU usage (busy, system, user, iowait)
- Memory usage (RAM, swap, cache)
- Disk space and I/O
- Network traffic

#### 2. Database Metrics (from Supabase Grafana)
- PostgreSQL connection status
- Database size
- Query statistics
- Replication lag
- Transaction commit/rollback rates

#### 3. Hybrid VCS Specific Metrics
- VCS Snapshots - hourly activity
- Spider crawl sessions
- Compliance status by jurisdiction
- Data growth trends
- Table row counts

---

## Dashboard Panels Configuration

### Quick Stats Row
- CPU Busy (gauge)
- RAM Used (gauge)  
- Root FS Used (gauge)
- Database Size (gauge)

### VCS Activity Row
- VCS Snapshots - Hourly Activity (time series)
- Spider Crawl Sessions (table)
- Compliance Status by Jurisdiction (stat)

### Database Performance Row
- Query stats (time series)
- pg stats - transactions (time series)
- Client connections (time series)

### Storage & Growth Row
- Data Growth Trend (time series)
- Table Row Counts (bar gauge)
- Disk Space Used (time series)

### Compliance Row
- High Risk Subprocessors (table)
- Compliance Records Generated (time series)

---

## Deployment Instructions

### Prerequisites
1. Docker and Docker Compose installed
2. Supabase project with API keys
3. Python 3.9+ for Hybrid VCS backend

### Setup Steps

#### 1. Start Hybrid VCS Backend
```
bash
cd L:/A_DATASET/hybrid-vcs-project
make init
make run-local
```

#### 2. Start Supabase Grafana
```
bash
cd d:/supabase-grafana
docker compose up
```

#### 3. Import Integrated Dashboard
1. Open Grafana at http://localhost:8000
2. Login with admin credentials
3. Go to Dashboards → Import
4. Copy the JSON from `grafana_dashboard.json` (Hybrid VCS) or `dashboard.json` (Supabase)
5. Configure data sources:
   - Prometheus: http://localhost:9090
   - Supabase PostgreSQL: Your Supabase project URL

---

## Metric Collection Details

### Supabase Metrics (~200 metrics)
From: https://github.com/supabase-community/supabase-grafana

| Category | Metrics |
|----------|---------|
| CPU | utilization, load averages, context switches |
| Memory | total, available, used, cached, swap |
| Disk | space, I/O operations, read/write bytes |
| Network | receive/transmit bytes, errors, drops |
| PostgreSQL | connections, queries, transactions, replication |

### Hybrid VCS Metrics
From: monitoring/grafana_dashboard.json

| Category | Metrics |
|----------|---------|
| Snapshots | count, size, hourly activity |
| Crawler | sessions, pages crawled, failures |
| Compliance | jurisdiction status, risk scores, subprocessors |
| Database | table sizes, growth trends, row counts |

---

## Integration Benefits

1. **Unified Monitoring**: Single dashboard for both infrastructure and application metrics
2. **Cross-Platform Visibility**: See local VCS activity alongside cloud database performance
3. **Compliance Tracking**: Monitor data governance alongside system health
4. **Performance Correlation**: Identify how VCS operations impact database performance

---

## Files Reference

### Hybrid VCS Project
- `README.md` - Project overview
- `monitoring/grafana_dashboard.json` - VCS-specific dashboard
- `monitoring/datasource.yaml` - Data source configuration
- `database/supabase_schema.sql` - Database schema

### Supabase Grafana Project  
- `dashboard.json` - Main dashboard (6700+ lines)
- `grafana/dashboard.yml` - Dashboard configuration
- `docker-compose.yml` - Deployment config
- `docs/metrics.md` - Complete metrics reference

---

## Conclusion

The integration of Grafana Dashboard with Hybrid VCS provides comprehensive observability for the version control system. By combining system-level metrics from Supabase with application-specific metrics from Hybrid VCS, users can monitor entire stack performance from a single dashboard.

---

*Generated: Integration Report*
*Project: Hybrid VCS + Supabase Grafana*
