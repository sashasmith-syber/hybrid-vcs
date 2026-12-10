# Cursor Tasks for Hybrid VCS Development

## Setup Tasks

### Setup Environment
**Command:**
```bash
make init
```
**Description:** Initialize Python virtual environment, install dependencies, and set up development environment.
**Expected Output:** Virtual environment created with all packages installed.
**Follow-up:** Run `source .venv/bin/activate` to activate the environment.

### Reset Database
**Command:**
```bash
make reset-db
```
**Description:** Reset the development database to clean state.
**Expected Output:** Database file removed and data directory created.
**Follow-up:** Server will recreate database on next start-up.

## Development Tasks

### Run Backend Server
**Command:**
```bash
make run-local
```
**Description:** Start the Hybrid VCS backend server in development mode with hot reload.
**Expected Output:** Server starts on localhost:8081 with debug logging.
**Follow-up:** Open http://localhost:8081/health to verify.

### Run Tests
**Command:**
```bash
make test
```
**Description:** Run the full test suite with verbose output.
**Expected Output:** Test results with pass/fail counts.
**Follow-up:** Use `make test-cov` for coverage reports.

### Code Quality
**Command:**
```bash
make format && make lint
```
**Description:** Format code with Black and lint with flake8/mypy.
**Expected Output:** Code formatted and linted without errors.
**Follow-up:** Fix any reported issues.

### Serve Slides
**Command:**
```bash
make serve-slides
```
**Description:** Start local web server for Reveal.js presentation slides.
**Expected Output:** Slides available at http://localhost:4173.
**Follow-up:** Open in browser to view presentation.

## Integration Tasks

### Load Browser Extension
**Manual Steps:**
1. Open Chrome → `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select `comet-browser-extension/` folder
5. Verify ☄️ Comet VCS appears in toolbar

**Description:** Load the Comet browser extension for testing.
**Expected Result:** Extension icon visible, popup functional.

### End-to-End Test
**Command:**
```bash
# Terminal 1: Start backend
make run-local

# Terminal 2: Test API
curl http://localhost:8081/health

# Browser: Test extension
# 1. Visit any webpage
# 2. Click extension icon
# 3. Try "Save Current Page"
# 4. Check history viewer
```

**Description:** Complete end-to-end test of backend + extension integration.
**Expected Result:** Full workflow working from browser to database.

## Debug Tasks

### Backend Debug Logs
**Command:**
```bash
HYBRID_VCS_DEBUG=true make run-local
```
**Description:** Start server with verbose debug logging.
**Expected Output:** Detailed request/response logs.

### Extension Debug Console
**Manual Steps:**
1. Right-click extension icon → "Inspect popup"
2. Or: `chrome://extensions/` → Comet VCS → "background page"
3. Check Console tab for errors

**Description:** Access browser extension debug console.
**Expected Result:** JavaScript console with extension logs.

### Database Inspection
**Command:**
```bash
sqlite3 ./data/hybrid_vcs.db ".tables" ".schema"
```
**Description:** Inspect database structure and content.
**Expected Output:** Table schemas and data overview.

## Deployment Tasks

### Build Distribution
**Command:**
```bash
make build
```
**Description:** Create Python distribution packages.
**Expected Output:** `dist/` folder with wheel and source packages.

### Upload to PyPI
**Command:**
```bash
make upload
```
**Description:** Upload built packages to PyPI (requires credentials).
**Expected Output:** Packages published to PyPI.

### Extension Packaging
**Manual Steps:**
1. Zip `comet-browser-extension/` folder
2. Remove development files (logs, etc.)
3. Upload to Chrome Web Store or share zip

**Description:** Prepare extension for distribution.
**Expected Result:** Ready-to-install extension package.