- `compression.py` - zstd compression utilities

# Project Overview Report - Hybrid VCS + Comet Extension

## Backend Architecture Overview

**Location:** Repository root (`/`)
**Language:** Python 3.8+
**Type:** Version control system with SQLite state management

### Core Components

- **`hybrid_vcs/`** - Main package with core VCS functionality
  - `core.py` - Main HybridVCS class with save/load operations
  - `git_manager.py` - Git operations and LFS support
  - `database_manager.py` - SQLite connection pooling
  - `compression.py` - Zstandard compression utilities
  - `web_server.py` - REST API server for extension
  - `__init__.py` - Package exports

### Entry Points

- **`app.py`** - Main server startup script
- **`run_local.py`** - Development server with env loading
- **`hybrid_vcs/cli.py`** - Command-line interface (`hybrid-vcs` command)

### Configuration & Environment

- **`.env.example`** - Environment template
- **`pyproject.toml`** - Build and dependency config
- **`requirements.txt`** - Core dependencies
- **`Makefile`** - Development tasks

### Tests & Examples

- **`tests/`** - Pytest test suite (25 tests)
- **`examples/`** - Usage demonstrations

## Extension Architecture Overview

**Location:** `comet-browser-extension/`
**Type:** Chrome Manifest V3 extension
**Purpose:** Browser-based web content versioning

### Core Components

- **`manifest.json`** - Extension manifest and permissions
- **`background.js`** - Service worker handling API communication
- **`content.js`** - Content script for page interaction
- **`popup.html/js`** - Extension popup interface
- **`history.html/js`** - History viewer interface
- **`config.js`** - Configuration management

### Assets & Build

- **`icons/`** - PNG icons (16x16, 32x32, 48x48, 128x128)
- **`generate_icons.py`** - Icon generation script
- **`icon.svg`** - Source SVG icon

### Documentation

- **`README.md`** - Extension setup and usage
- **Audit/Test reports** - Various analysis documents

## Backend-Extension Integration Points

### API Communication

- **Base URL:** `http://localhost:8081`
- **Endpoints:**
  - `GET /health` - Health check
  - `POST /api/save-page` - Save webpage content
  - `POST /api/save-selection` - Save text selection
  - `POST /api/save-link` - Save link
  - `GET /api/history` - Get content history
  - `GET /api/versions/{commit}` - Get version details

### Data Flow

1. **User action** in browser (click extension, select text)
2. **Content script** extracts page/selection data
3. **Background script** sends to backend API
4. **Backend** processes and stores in Hybrid VCS
5. **Response** sent back with commit hash

### Configuration Sync

- **Backend:** Environment variables (`HYBRID_VCS_HOST`, `HYBRID_VCS_PORT`)
- **Extension:** Chrome storage API (environment, API endpoint)

## Inconsistencies Noted

### Port Configuration

- **Manifest.json:** References `http://localhost:8080/*`
- **Background.js:** Uses `http://localhost:8081`
- **app.py:** Defaults to port 8081
- **run_local.py:** Uses port 8081

**Issue:** Manifest has outdated port reference

### Environment Handling

- **Backend:** Uses `.env` file loading in `run_local.py`
- **Extension:** No environment file support
- **Issue:** Inconsistent configuration mechanisms

### Documentation

- **Backend README:** Comprehensive but verbose
- **Extension README:** Technical but lacks user onboarding
- **Issue:** Different documentation styles and completeness

### Development Workflow

- **Backend:** Has Makefile with comprehensive targets
- **Extension:** No build/test automation
- **Issue:** Asymmetric development tooling
