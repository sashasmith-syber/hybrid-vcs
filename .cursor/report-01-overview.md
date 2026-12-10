# Project Overview Report - Hybrid VCS + Comet Extension

_Regenerated after recovery (branch `recovery`). Reflects the actual working tree._

## Backend Architecture Overview

**Location:** Repository root (`/`)
**Language:** Python 3.8+
**Type:** Version control system with SQLite state management + compliance platform

### Core Components

- **`hybrid_vcs/`** - Main package
  - `core.py` - Main HybridVCS class with save/load operations
  - `git_manager.py` - Git operations and LFS support
  - `database_manager.py` - SQLite connection pooling (thread-safe, Row factory)
  - `compression.py` - Zstandard compression utilities
  - `web_server.py` - REST API server for the extension (port 8081)
  - `config.py`, `cli.py`, `__init__.py`

### Compliance Platform (recreated during recovery)

- `hybrid_vcs/compliance_database.py` - SQLite compliance store + master data
- `hybrid_vcs/tia_importer.py` - Supabase TIA template / JSON / CSV importers
- `hybrid_vcs/compliance_reports.py` - TIA generator (json/markdown/html), dashboard, gap analysis
- `hybrid_vcs/compliance_cli.py` - `python -m hybrid_vcs.compliance_cli`
- `hybrid_vcs/compliance_web.py` - Dashboard/API server (port 8082)
- `examples/compliance_demo.py` - End-to-end demo

### Entry Points

- **`app.py`** - Main server startup (localhost:8081)
- **`run_local.py`** - Dev server with `.env` loading (`HYBRID_VCS_HOST`/`HYBRID_VCS_PORT`)
- **`hybrid_vcs/cli.py`** - `hybrid-vcs` / `hvcs` console commands

### Additional Subsystems (newer local work, not in origin/master)

- **Spider/crawler:** `spider_entity.py`, `deploy_spider.py`, `spider_config.json` (ports 8080/9090)
- **Supabase integration:** `database/` (schema + sync service), `scripts/migrate_to_supabase.py`, `docker-compose.supabase.yml`
- **Monitoring:** `monitoring/` Grafana dashboard + datasource
- **Prototype:** `hybrid_vcs_original.py` (monolithic predecessor of the package)

### Tests & Examples

- **`tests/`** - Pytest suite (25 tests, all passing)
- **`examples/`** - basic_usage.py, advanced_usage.py, compliance_demo.py

## Extension Architecture Overview

**Location:** `comet-browser-extension/`
**Type:** Chrome Manifest V3 extension
**Purpose:** Browser-based web content versioning

- `manifest.json`, `background.js`, `content.js`, `popup.html/js`, `history.html/js`
- `icons/`, `generate_icons.py`, plus audit/security reports and README

## Backend-Extension Integration Points

- **Base URL:** `http://localhost:8081`
- `GET /health`, `POST /api/save-page`, `POST /api/save-selection`, `POST /api/save-link`,
  `GET /api/history`, `GET /api/versions/{commit}` - all verified working (smoke-tested)

## Resolved Issues (recovery)

1. `hybrid_vcs/`, `tests/`, `examples/`, `comet-browser-extension/`, `slides/` restored from `origin/master`
2. Compliance modules recreated from `compliance_data.db` schema/data (were never committed)
3. Windows cp1252 emoji crashes fixed in `app.py`, `run_local.py`, `test_compliance.py`
4. `DatabaseManager` thread-safety (lock + `check_same_thread=False` + `sqlite3.Row`)
5. `GitManager` unborn-HEAD handling in `get_current_branch` / `get_commit_history`
6. Git `safe.directory` exceptions added for this drive
7. `test_compression.py` CRLF fixture fixed (`newline=""`)

## Known Inconsistencies (remaining)

- **Extension manifest** references `http://localhost:8080/*` while backend runs on 8081
- **mypy**: 90+ pre-existing errors in legacy modules (new compliance modules are clean)
- **`hybrid-vcs/`** (separate Azure-scaffolded project dir) is untracked and unrelated
- Old GitHub remote `sashasmith-syber/hybrid-vcs-core-` is deleted; repo needs recreation
