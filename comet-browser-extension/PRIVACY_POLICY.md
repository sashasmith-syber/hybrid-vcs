# Privacy Policy — Comet Browser VCS Extension

**Effective Date:** 2026-12-19

## Overview

Comet Browser VCS Extension ("the Extension") is a developer tool for versioning web page content, text selections, and links using a **local** Hybrid VCS backend server running on your own machine (`http://localhost:8081`).

## Local-Backend Requirement

- The Extension requires a locally running Hybrid VCS backend (`http://localhost:8081`) to store and retrieve versioned captures.
- **No external or cloud servers are contacted by the Extension.** Network permissions are restricted strictly to `http://localhost:8081/*`.

## Data Collected and Captured

The Extension **does not** run background tracking, analytics, or automatic page scraping. Data is captured **only** when you explicitly trigger an action (via the extension popup, keyboard shortcut `Ctrl+Shift+S` / `Ctrl+Shift+V`, or context menu):

- **Full-Page Capture:** When you choose "Save Page to VCS", the Extension injects a read-only script into the active tab to extract the page URL, title, sanitized HTML, plain text, metadata, and link/image references (capped at 12 MB).
- **Text Selection / Link Capture:** When you choose "Save Selection to VCS" or "Save Link to VCS", only the selected text or link URL and page title/URL are captured.
- **Secret Redaction:** Before sending any capture to your local Hybrid VCS server, the Extension automatically redacts common secret patterns (e.g., AWS keys, GitHub tokens, Bearer tokens, and password/API-key assignments).

## Storage and Retention

- **Local VCS Storage:** Captured content is sent solely to your local Hybrid VCS server (`http://localhost:8081`) and stored in your local repository/database under your full control.
- **Browser Storage:** `chrome.storage.sync` is used only to store the local endpoint setting (`vcsEndpoint`, defaulting to `http://localhost:8081`).

## Third-Party Sharing

The Extension does not sell, rent, or transmit your browsing data or captured content to any third party.

## Contact

For privacy questions or security reports, please open an issue at:
https://github.com/sashasmith-syber/hybrid-vcs/issues
