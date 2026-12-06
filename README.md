# Everyday — local meal & grocery assistant

A local-first application for research-backed conversations, practical meal planning,
pantry tracking, and store-grouped groceries. React/TypeScript + FastAPI + PostgreSQL/pgvector + Ollama.

## Start on this computer

Open Docker Desktop and make sure Ollama is running. From PowerShell in this folder:

```powershell
.\scripts\start.ps1
```

Open **http://127.0.0.1:5173**. API documentation: **http://127.0.0.1:8000/docs**.

Only PostgreSQL runs in Docker. Ollama, the Python API, and Vite run natively. Startup
uses hidden background processes; logs and process identifiers are under `.local/`.
Run `.\scripts\stop.ps1` to stop the app and database without removing data or models.

For a new checkout, use Python 3.13, Node 24, Docker Desktop (Linux containers), and
Ollama. Run `.\scripts\setup.ps1`, then start. Dependencies and models need internet
access during setup. Python dependencies are pinned in `backend/requirements.lock.txt`;
JavaScript dependencies are pinned in `frontend/package-lock.json`.

## First use

1. In **My Profile**, enter your allergies, intolerances, preferences, household size,
   cooking time, and exact store addresses/numbers. Review and confirm restrictions.
2. In **Kitchen & Shopping**, enter current pantry quantities. Quantities use grams,
   milliliters, or counts; rice and other dry ingredients are explicitly named.
3. In **Today**, create a three-day plan. The app combines recipe requirements and
   subtracts pantry stock without consuming it.
4. Try chat: **“I bought 12 eggs”**, **“How many eggs are at home?”**, or
   **“Assign all shopping to Walmart Neighborhood Market.”** For a meal change,
   specify its day and meal, e.g. **“Change tomorrow’s dinner to a 10-minute meal.”**
5. **Mark cooked** deducts ingredients once; it requires enough recorded inventory.
   **Log as eaten** records an already cooked meal without deducting again. Use the
   food journal for meals eaten elsewhere.
6. Use **Refresh sources** in My Profile before asking research questions on a fresh
   installation. Source status and publication/retrieval dates are visible.

Saving a profile clears unprepared meals so a stale plan cannot silently ignore new
restrictions. A newly generated plan retains cooked, uneaten meals. Latest-action
undo restores the previous consistent workspace. Creating a new plan replaces the
unprepared plan; it does not maintain multiple simultaneous weekly plans.

## What is implemented

- Four responsive screens: Today, Chat, Kitchen & Shopping, and My Profile.
- A catalog of 20 editable recipes and 26 normalized ingredients, with servings,
  time, basic equipment, ingredient quantities, and known allergen categories.
- Persistent meal plans, preparation checklists, meal logs, pantry, purchases,
  preferred stores, and exact-product aisle records.
- A bounded local agent: schema-constrained action selection, one mutation per user
  message, and one argument-repair attempt. Pydantic validates arguments; Python
  performs calculations and writes. Only committed operations produce success receipts.
- Atomic plan/pantry/shopping updates, optimistic revision checks, idempotent
  requests, action receipts, and undo of the latest compatible action.
- Eleven approved research sources: NIDDK, CDC, NHS, and PubMed abstracts, including
  systematic reviews. PubMed ingestion uses NCBI's E-utilities API. Abstracts are
  labeled as abstracts; the app does not claim access to full papers.
- Local `nomic-embed-text:v1.5` embeddings, 768 dimensions, with task-specific query
  and document prefixes. Approximately 1,600-character passages with 200-character
  overlap. Exact cosine-distance search in pgvector; top five passages with a
  permissive relevance cutoff. Scores measure similarity, not scientific quality.
- `qwen3:4b-instruct` through Ollama, 8K context, low-temperature calls, no cloud fallback.
  Use this explicit instruction variant: the generic `qwen3:4b` tag resolves to a
  thinking-focused model and caused looping on this machine. The adapter strips
  reasoning tags and withholds truncated answers.
  Pantry questions use a read-only tool that formats actual stored quantities in Python.

Research content is downloaded directly by the application, never generated as a
fake source. Refresh replaces each source only after extraction and embedding
succeed. Failed sources retain their previous content. Refreshing a source does not
discover newly published papers or guarantee that this library represents consensus.

## Architecture and extension points

`backend/app/` separates schemas, domain rules, recipe catalog, transactional storage,
local model calls, research ingestion, and the agent. API endpoints are under
`/api/v1`: `state`, `catalog`, `actions`, `chat`, `research`, `research/refresh`, `health`.
The `actions` endpoint accepts a request identifier, expected revision, operation,
and validated arguments. Every write uses the same service from UI and chat.

The prototype stores each user's domain state as one versioned JSONB aggregate.
This deliberately makes shopping recomputation, rollback, and snapshots atomic.
Action history and chat are separate tables; research sources and vectors are shared.
Before large-scale use, normalize high-volume records and introduce snapshot retention.
Ownership is resolved server-side; the local user ID is never accepted from a browser.

Alembic manages schema migrations. `frontend/src/generated-api.ts` is generated from
FastAPI OpenAPI with `npm run types:api`; UI domain types are in `src/types.ts`.
The model adapter can be replaced without changing inventory and planning logic.
LangChain, LangGraph, PydanticAI, and MCP are not dependencies.

Copy `.env.example` to `.env` to override the database connection or model names.
`models.lock.json` records the downloaded model digests used during implementation.
`LOCAL_USER_ID` is a development-only server-side identity override, used by browser
tests. It is not authentication. Changing the embedding model requires reindexing;
models with dimensions other than 768 require a schema migration first.

## Verification

Start the database and run migrations using the startup script, then:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend\pytest.ini backend\tests
Push-Location frontend
npm.cmd run build
Pop-Location
.\scripts\start.ps1 -TestInstance
Push-Location frontend
npx.cmd playwright install chromium
npm.cmd run test:e2e
Pop-Location
.\.venv\Scripts\python.exe scripts\smoke_model.py
```

Transaction tests create isolated users inside rolled-back database transactions.
Browser and live-model checks use the isolated test identity on port 8001, not your
personal profile. They exercise real application APIs. Browser screenshots are
written under `frontend/test-results/`. The live-model smoke script changes test
inventory and prints model responses; it is intentionally separate from deterministic tests.

## Backup and restore

The Docker volume `weight-loss_assisant_meal_data` holds the database. Never run
`docker compose down -v` unless you intend to delete it. Use container-side files
to avoid PowerShell corrupting a binary archive:

```powershell
docker compose exec -T db pg_dump -U meal_local -d meal_assistant -Fc -f /tmp/meal-backup.dump
docker compose cp db:/tmp/meal-backup.dump .local/meal-backup.dump
```

To verify a restore without replacing your live database:

```powershell
docker compose exec -T db createdb -U meal_local meal_restore_check
docker compose cp .local/meal-backup.dump db:/tmp/meal-restore.dump
docker compose exec -T db pg_restore -U meal_local -d meal_restore_check /tmp/meal-restore.dump
```

## Limits and future production work

This is a local prototype with a production-oriented stack, not a publicly deployable
health service. It binds to localhost and has no login. Before public deployment add
authentication, enforced account isolation, TLS, secrets management, rate limits,
managed backups, monitoring, and durable jobs for long research refreshes. Stop/restart
interrupts in-progress refreshes; rerun refresh to complete them.

The app does not calculate clinical calorie targets or certify diets as nutritionally
complete. Unknown allergy labels block automatic planning. Free-text clinician
constraints also block it because this prototype cannot validate them reliably.
The recipe catalog cannot certify packaged-food labels or cross-contact: verify those
yourself. Household servings are logged as a whole meal, not individual-person portions.
Equipment is filtered by recorded appliance names; if blank, no equipment filter is applied.

Store grouping follows preferences. There are no live retailer stock, pricing, aisle,
cart, or checkout integrations. Saved aisles require an exact branch, product, source,
and verification date. Pantry amounts are user-maintained estimates; unsupported
unit conversions require clarification. Notifications and autonomous background
planning are deferred. Research downloads are the only runtime external requests;
personal context, embeddings, and inference stay local.
