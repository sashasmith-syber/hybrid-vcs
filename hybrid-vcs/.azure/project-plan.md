# Project Plan

**Status**: Awaiting Integration
**Created**: 2026-12-10
**Mode**: NEW

---

## 1. Project Overview

**Goal**: Run the existing Python Hybrid VCS (Git-style versioning with zstd-compressed binary blobs, SHA-256 content addressing, and state/feedback/file-commit tracking) strictly on Azure as an Azure Functions HTTP API. Compressed `.zst` blobs live in Blob Storage, and the former SQLite tables (state, feedback, file_commits, plus commit/branch metadata) move to PostgreSQL. The project is designed so that every module is independently testable.

**App Type**: API only

**API Login**: Yes

**Mode**: NEW

**Deployment Plan**: No deployment plan found

---

## 2. Backend - Azure Functions

| Component | Technology |
|-----------|-----------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | Azure Functions |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | <venv-python> -m pytest |
| **Orchestration** | docker-compose |

---

## 3. Services Required

| Azure Service | Role in App | Environment Variable | Default Value (Local) | Classification |
|---------------|------------|---------------------|----------------------|----------------|
| Blob Storage | Store zstd-compressed, content-addressed file blobs; also the Functions host storage account | STORAGE_CONNECTION_STRING | UseDevelopmentStorage=true | Essential |
| PostgreSQL | Commits, branches, saved state, feedback, and file-to-commit tracking | DATABASE_URL | postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@localhost:5432/hybridvcs | Essential |

---

## 4. Prerequisites

### Run

| Tool | Service(s) | Installed | Version |
|------|-----------|-----------|---------|
| Python | hybrid-vcs-api | ✅ | 3.13.15 |
| pip | hybrid-vcs-api | ✅ | 26.3 |
| Azure Functions Core Tools | hybrid-vcs-api | ❓ | — |

### Debug

| Tool | Service(s) | Installed | Version |
|------|-----------|-----------|---------|
| Podman | hybrid-vcs-api | ✅ | 6.1.4 |
| Podman Compose | hybrid-vcs-api | ✅ | 5.8.1 |
| ms-azuretools.vscode-azurefunctions | hybrid-vcs-api | ✅ | 1.23.0 |
| ms-python.python | hybrid-vcs-api | ✅ | 2026.15.2026120801 |
| ms-python.debugpy | hybrid-vcs-api | ✅ | 2026.6.0 |

---

## 5. Project Structure

```
hybrid-vcs-azure/
├── .env.example
├── .gitignore
├── docker-compose.yml              ← Azurite + PostgreSQL emulators
├── services/
│   └── hybrid-vcs-api/             ← Azure Functions (Python)
│       ├── host.json
│       ├── local.settings.json
│       ├── requirements.txt
│       ├── function_app.py         ← Function registrations
│       ├── src/
│       │   ├── functions/          ← One handler per file
│       │   │   ├── health.py
│       │   │   ├── versions.py
│       │   │   ├── branches.py
│       │   │   ├── state.py
│       │   │   └── feedback.py
│       │   ├── services/
│       │   │   ├── interfaces/     ← BlobStore, MetadataStore contracts
│       │   │   ├── blob_store.py   ← Azure Blob adapter
│       │   │   ├── metadata_store.py ← PostgreSQL adapter
│       │   │   ├── compression.py  ← Parallel zstd + SHA-256 hashing
│       │   │   ├── config.py       ← Config loader + validation
│       │   │   └── registry.py     ← Service factory / DI
│       │   ├── errors/             ← Error types and response mapping
│       │   └── middleware/         ← API authentication
│       ├── migrations/             ← PostgreSQL schema migrations
│       └── tests/
│           ├── fixtures/
│           ├── mocks/
│           ├── services/
│           └── functions/
```

---

## 6. Route Definitions

| # | Method | Path | Description | Request Body | Response Body | Status Codes |
|---|--------|------|-------------|-------------|--------------|-------------|
| 1 | GET | `/api/health` | Health check | — | `{ status, services }` | 200, 503 |
| 2 | POST | `/api/versions` | Save a version of multiple binary files (parallel zstd compression, SHA-256 addressing, size limits) | multipart/form-data: `files[]`, `message`, `branch` | `{ commitId, branch, files: [{ path, sha256, size, compressedSize }] }` | 201, 400, 401, 413, 422 |
| 3 | GET | `/api/versions` | List commits, optionally filtered by branch | — (query: `branch`, `limit`) | `{ commits: [{ commitId, message, branch, createdAt }] }` | 200, 401 |
| 4 | GET | `/api/versions/{commitId}` | Retrieve and decompress the files of a version | — | multipart or ZIP stream of decompressed files | 200, 401, 404 |
| 5 | GET | `/api/branches` | List branches and the current branch | — | `{ current, branches: [{ name, headCommitId }] }` | 200, 401 |
| 6 | POST | `/api/branches` | Create a branch | `{ name, fromCommitId? }` | `{ name, headCommitId }` | 201, 401, 409, 422 |
| 7 | PUT | `/api/branches/current` | Switch the current branch | `{ name }` | `{ current }` | 200, 401, 404, 422 |
| 8 | PUT | `/api/state/{key}` | Save JSON configuration state | JSON object | `{ key, updatedAt }` | 200, 401, 422 |
| 9 | GET | `/api/state/{key}` | Load JSON configuration state | — | `{ key, value, updatedAt }` | 200, 401, 404 |
| 10 | POST | `/api/feedback` | Record feedback/telemetry linked to a commit | `{ commitId, rating?, metrics?, comment? }` | `{ id, commitId, createdAt }` | 201, 401, 404, 422 |
| 11 | GET | `/api/feedback` | List feedback for a commit | — (query: `commitId`) | `{ items: [{ id, commitId, rating, metrics, comment, createdAt }] }` | 200, 401, 422 |

---

## 7. Next Steps

1. Run **azure-project-scaffold** to execute this plan
2. Run **azure-project-integrate** to wire the frontend to live data, smoke-test the backend, and create the migrations
3. Run **azure-debug-plan** → **azure-debug-generate** for Docker emulators and VS Code debugging
4. Run the **azure-deploy** agent when ready; it uses **azure-app-onboard** for architecture, cost estimation, IaC generation, provisioning, and health verification
