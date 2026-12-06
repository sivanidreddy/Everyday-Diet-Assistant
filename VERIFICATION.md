# Implementation verification — 6 December 2026

- 28 pytest checks passed: inventory accounting, restrictions, equipment, atomic
  transactions, idempotency, undo, source parsing, invalid actions, citations, and
  deterministic pantry answers.
- React TypeScript compilation and Vite production build passed.
- Playwright browser acceptance passed: profile → pantry → plan → replan → purchase
  → undo. Desktop and 390px mobile screenshots inspected; no horizontal page overflow.
- All 11 research sources indexed successfully, including PubMed abstracts retrieved
  through NCBI E-utilities.
- Live `qwen3:4b-instruct` checks passed against an isolated test profile:
  purchase (2.1s), pantry lookup (0.7s), plan creation (0.7s), dinner replacement
  (3.7s), and a research answer with valid source citations (12.9s).
  These are single observed runs, not performance guarantees or clinical validation.
- Personal workspace left unconfigured at revision 0; test data uses a separate
  server-selected identity. The test server was stopped after verification.

The final model uses the explicit instruction variant. The generic `qwen3:4b` tag
resolved to a thinking-focused model that looped on some requests. An attempted
Ollama runtime upgrade was cancelled because the installer download stalled; the
final application was verified with the existing Ollama 0.7 runtime and the explicit
instruction model. No cloud model was used.

Still outside this local MVP: live retailer stock/prices/aisles, automatic purchases,
public authentication, automatic discovery of new studies, and clinical diet planning.
