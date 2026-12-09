---
name: maintain-assurance
description: "Run deterministic-first per-commit and per-PR continuous assurance, escalating to incremental formalisation only on requirements or binding drift."
---

# Maintain Continuous Assurance

Use this skill on every commit and pull request to keep `requirements.md` and formal models current with minimal latency and zero redundant spend.

## 1. Run fast deterministic checks first

Run the core deterministic check and `POST /v1/checks/{id}/formalisation?mode=shadow`:

- Doc-only or unchanged relevant commits hit the content-addressed ZDR cache at `$0.00` with zero model calls.
- Relevant code edits run the deterministic shadow graph in under one second at `$0.10` per million input tokens.

## 2. Escalate incrementally only on drift or new claims

Invoke hosted incremental formalisation (`auto_maintain: true` on `POST /v1/checks/{id}/formalisation?mode=shadow`, backed by Opus 5.5 `medium` over zero-retention endpoints billed at token cost plus 20% from the unified prepaid balance) only when:

- A commit adds or edits a clause in `requirements.md` that Pass 1 leaves `NOT ESTABLISHED`.
- A code refactor breaks an existing formal model binding.

Every returned update is validated deterministically fail-closed before caching the structured artifact (never raw customer source).

## 3. Report status cleanly and handle low credit gracefully

Publish one native GitHub Check Run per commit SHA and upsert the single sticky pull request summary comment (`openpremise-assure-summary`).

- On `402 credit_exhausted` (or `formalisation_paused: true`), keep deterministic check reporting intact at exit 0 and display the billing footer linking `https://openpremise.com/billing`.
- On free accounts (`403 tier_required`), finish deterministic checks cleanly with no error.

## 4. Local pre-commit guard and 1-step GitHub Actions setup

Authenticate once across all local repositories with `assure-mcp login` (persisted at `$HOME/.config/openpremise/api_key`, mode `0600`) and run `check --diff HEAD` before pushing.

For 1-step GitHub Actions Pro setup on a repository:

1. If `$HOME/.config/openpremise/api_key` is absent, run `assure-mcp login` once (saving mode `0600`).
2. Push the repository secret without echoing or printing the key via `gh secret set ASSURE_API_KEY < $HOME/.config/openpremise/api_key` (zero manual paste).
3. Write or upgrade `.github/workflows/assure.yml` to the published Assure GitHub Action at `@v0` (see the `assure` skill) targeting `https://api.openpremise.com` with Hosted Pro Pass-2 (`auto_maintain`) enabled.
