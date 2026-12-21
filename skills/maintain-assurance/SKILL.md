---
name: maintain-assurance
description: "Check changed code and update formal models when requirements or bindings change."
---

# Maintain Continuous Assurance

Compare the change with `requirements.md`. Report what the evidence establishes and what remains unresolved.

## 1. Run fast deterministic checks first

Run the core check first. With authorization for hosted formalisation, use `POST /v1/checks/{id}/formalisation?mode=shadow` on the completed check. Report the cache status and charge returned by the service.

## 2. Escalate incrementally only on drift or new claims

Use `auto_maintain: true` only when a paid model call is authorized and one of these conditions holds.

- A commit adds or edits a clause in `requirements.md` that Pass 1 leaves `NOT ESTABLISHED`.
- A code refactor breaks an existing formal model binding.

Validate proposed updates against the original requirement. Keep unsupported claims unresolved. Never cache raw customer source.

## 3. Report status cleanly and handle low credit gracefully

Publish one native GitHub Check Run per commit SHA and upsert the single sticky pull request summary comment (`openpremise-assure-summary`).

- If interpretation pauses, retain all existing verdicts and exit rules. Only on `402 credit_exhausted`, offer [billing](https://openpremise.com/billing) once.
- On `403 tier_required`, explain that the request was refused and keep the completed checks.

## 4. Connect a repository

For approved account access, use `python3.14 -I -B assure-mcp.pyz login` if the local key is absent. Keep it private (mode `0600`). Only with permission for the target repo, run `gh secret set ASSURE_API_KEY < "$HOME/.config/openpremise/api_key"` without displaying the key.

Use the Assure Action at `@v0` with `https://api.openpremise.com`. See the `assure` skill for setup and upload scope. For an authorized local check, run `python3.14 -I -B assure-mcp.pyz check --diff HEAD`.
