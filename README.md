# Hybrid VCS

**Local-first version control for web content and development artifacts.** Hybrid VCS combines Git's reliability with SQLite's flexibility to create a powerful versioning system that works seamlessly across your development workflow and web browsing activities.

**Built for developers, researchers, and self-hosted enthusiasts** who need robust version control without cloud dependencies. Whether you're tracking ML experiments, documenting research findings, or preserving web content locally, Hybrid VCS provides the tools you need with the Comet browser extension bringing versioning directly to your browser.

**Transform your browser into a content versioning powerhouse** - capture web pages, text selections, and links with full metadata preservation, all synchronized to your local Hybrid VCS repository.

## Quickstart in 60 Seconds

Get Hybrid VCS running locally in under a minute:

```bash
# 1. Clone and setup
git clone https://github.com/sashasmith-syber/hybrid-vcs-core-.git
cd hybrid-vcs-project

# 2. Create environment and install
make init

# 3. Start the backend server
make run-local

# 4. Verify it's working
curl http://localhost:8081/health
# {"status": "healthy", "connected": true}
```

**That's it!** Your local Hybrid VCS server is now running and ready to version content.

## End-to-End Example

See the full workflow in action:

```bash
# 1. Backend is running (from quickstart above)

# 2. Load Comet extension in Chrome
#   - Open chrome://extensions/
#   - Enable "Developer mode"
#   - Click "Load unpacked"
#   - Select comet-browser-extension/ folder

# 3. Capture some content
#   - Visit any webpage (try https://example.com)
#   - Click the ☄️ Comet VCS icon
#   - Click "💾 Save Current Page"
#   - Select some text and click "📝 Save Selection"

# 4. View your captures
python examples/list_recent_captures.py
# Shows your saved pages and selections!
```

## Screenshots

*Visual proof of Hybrid VCS in action:*

- **Comet popup interface** - Clean, modern UI for saving web content
  ![Comet popup](docs/img/comet-popup.png)

- **Backend health check** - JSON response confirming server status
  ![Backend health](docs/img/backend-health.png)

- **Recent captures display** - Terminal output showing saved content
  ![Recent captures](docs/img/recent-captures.png)

*To generate these screenshots for documentation:*
- Open Chrome with Comet extension loaded, capture the popup UI
- Use browser dev tools or curl output for health endpoint
- Run the list_recent_captures.py script and capture terminal output

## Known Limitations

- **Platform-specific line ending handling**: Windows CRLF vs Unix LF normalization may affect compression test results (cosmetic only)
- **Git hook compatibility**: Post-commit hooks may fail on Windows with WSL/bash issues (operations still succeed)
- **SPA/dynamic content capture**: Limited support for Single Page Applications with lazy-loaded content
- **Full-text search**: No built-in search UI over captured page content yet
- **Content tagging/labels**: No categorization system in extension UI
- **Advanced history filtering**: Basic chronological view only, no rich querying