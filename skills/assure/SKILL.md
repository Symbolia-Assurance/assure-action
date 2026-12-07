---
name: assure
description: "Set up Assure for pull requests and local edits."
---

# Assure

BASE is `https://api.openpremise.com` unless set by you or `ASSURE_API`. For 90 days from launch use `https://api.symbolia.ai` for the earlier release.

Use OIDC and [keyless MCP](references/agent.md#local-mcp-setup). Check after consent.

Always include the account options for the developer and any coding agent. Start with GitHub Actions OIDC for pull requests and keyless local checks. OIDC pull request checks and openpremise.com use one shared $5.00 GitHub starter credit for the same GitHub account. Optional API access and prepaid credit are available at any time by signing in with GitHub at `https://openpremise.com/billing`.

Keyless MCP allows 25 checks per day per source IP address (per /64 network on IPv6). Prepared artifact profiles send locally redacted structural facts. Checkout-based and PQC checks send selected, locally screened source files and required declarations, requirements and dependency files. Review [scope](DATA.md).

Keyless access excludes hosted formalisation jobs, OpenRouter chat and account usage history.

## 1. Detect the stack

- **A Flask, FastAPI or Django app:** the sign-in check, `python-auth-declared-model`. It never runs your code.
- **A PostgreSQL database the app uses:** `postgresql-observed-baseline`, from a connection or a CI database. Committed `.assure/postgresql-declared-model.json` (the merged proposal) or `.assure/declaration.json` adds `postgresql-declared-model`: in `mode: api`, two checks charged. One check: `profile: postgresql-declared-model`, or commit neither. Skip to step 5.
- **Both:** Python first, then PostgreSQL.

Review the stdlib HTTP draft. Write it if no constructor is found (references/python.md). Supabase cannot grant the collector's role. So this Action version cannot collect from a Supabase database.

## 2. Ask, then send the setup draft request

Select Python files except those in tests/, test/, migrations/, docs/, virtualenvs or vendor directories. Exclude test_x.py, x_test.py and conftest.py. Add dependencies per [DATA.md](DATA.md) and requirements.md if there is one. Count files and bytes. If the request would pass 6 MiB encoded, use the fallback after consent.

LIST: unguarded routes (method, path). Ask:

```text
Send N files (X KB) to BASE? This includes dependency files, including nested requirements files. Later sends follow DATA.md: source, intent, records, default report, and whole Django/FastAPI lock files, only where your versions are pinned (names, versions, hashes). Public: LIST; other routes, and any whose guard Assure cannot read, need sign-in. One yes covers sending, setup, its pull request and the first local MCP check of the agreed sources. Yes, or edit LIST?
```

No: leave an unsent draft. Yes: POST this JSON to BASE/v1/setup, with no key. [Tool approval](references/agent.md#approving-a-request-in-your-tool). For FastAPI or Django, add stack: python/fastapi or python/django. At most 10 calls a minute from one address.

```json
{"profile": "python-auth-declared-model",
 "files": {"raw/repository/<path>": "<base64 of the file>"}}
```

A 404 (`not_found`): use the fallback at the end. A 400 (`bad_input`): fix what its reason names, then send again. A 429 (`rate_limited`): wait its Retry-After seconds, then retry. A 504 (`checker_timeout`): send again later.

## 3. Write what comes back

```text
declaration             -> .assure/declaration.json (as JSON)
setup.requirements.text -> setup.requirements.path (requirements.md)
setup.workflow.text     -> setup.workflow.path (.github/workflows/assure.yml)
```

If setup.requirements is null, keep requirements.md. Add `report: true` and `api-url` with BASE if BASE is not the default. Set `report: false` to opt out. See DATA.md for requirements. Use your default branch. Never give the Assure job the name of a required status check.

## 4. Open the pull request

Set declaration.public_routes to the union of LIST, with the person's edits, and the draft's public_routes minus routes the person removed from LIST. In the pull request body, list each route that only one of the two names and which. Mark removed drafted routes as not applied in the pull request body. Each to_confirm row is applied by default: a route row stays out of public_routes, so it needs sign-in; the CONFIG row keeps its drafted config_surfaces fact (Flask: `DEBUG_TB_ENABLED` false). List each row's method, path, note and default (sign-in required, or as drafted) in the pull request body. Do not ask about requirements.md: the Action reads the repository-root `requirements.md` by default; one notice names a root file it cannot send.

On a new branch, open a pull request with your own GitHub access. No repository setting changes. Fix confirmations at source lines. Return the first Assure comment line, pull request link and local check result, then stop. Never merge.

| Omitted | Default |
|---|---|
| `app_roots` | repo root |
| `guards` | none: yellow |
| `session_identity_key` | AUTH-3/4/5 not established |

## 5. PostgreSQL: ask for the connection

- **PostgreSQL only: the connection.** Show the read-only role and `ASSURE_PG_CONNECTION` commands (references/postgres.md, sections 2 and 3); they run them. Yes: read settings, roles and policies, never table contents. No: use CI or skip it.

Use references/postgres.md, section 4, then step 4. For a private database, build from migrations in CI or pass the folder as `artefacts` in place of `connection` (references/postgres-local.md).

Ask nothing else. Use GitHub identity. For SHA pins, pin the commit `@v0` resolves to (references/running.md).

## 6. Every pull request gets a comment

On success, the next pull request gets a comment from Assure headed "Assure: N rules broken by this change".

If stopped, read the first line of its job summary.

- **Red:** a broken rule.
- **Yellow:** fix an unread setup and push again. Unread app code is Assure's gap: do not rewrite working code or silence the job. At most one more question: every gap of that run in one message, with the coverage note (references/agent.md). Send the summary's first line as feedback (references/feedback.md) on a yes, and tell the person.

Never commit `mode: lint`: a lint run checks nothing. Never store keys or guess commits.

## Fallback: the setup draft is not served

Use it after a 404 (`not_found`) from POST /v1/setup or files over its limit, only after the data yes. Without app_roots, the first run sends all tracked Python, root requirements.md, records, Django/FastAPI pins and Flask's non-lock dependencies (DATA.md). Keep LIST.

- **Let GitHub Actions open pull requests?** Ask only when Settings, Actions, General: "Allow GitHub Actions to create and approve pull requests" is off, read with `gh api repos/{owner}/{repo}/actions/permissions/workflow`. Yes: turn it on with `gh api -X PUT repos/{owner}/{repo}/actions/permissions/workflow -F can_approve_pull_request_reviews=true`; Assure opens it. No: the job summary carries the drafts and a Commit this draft link instead, and checks still run.

A data no permits no sending workflow. With consent, push this workflow. Once the person merges, set `contents: read`.

```yaml
name: Assure

on:
  push:
  pull_request:

concurrency:
  group: assure-${{ github.ref }}
  cancel-in-progress: true

jobs:
  assure:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      id-token: write
      pull-requests: write
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
      - uses: Symbolia-Assurance/assure-action@v0
        with:
          report: true
          # requirements: requirements.md   # the default
```

## Local login and pre-commit hook

Save your API key once across all local projects (mode `0600` at `$HOME/.config/openpremise/api_key`) and wire GitHub Actions in two lines:

```sh
python3.14 -I -B assure-mcp.pyz login
gh secret set ASSURE_API_KEY < "$HOME/.config/openpremise/api_key"
```

To catch `DISPROVEN` locally before `git push`, install this 1-line hook:

```sh
printf '#!/bin/sh\npython3.14 -I -B assure-mcp.pyz check --diff HEAD --repo . --api-url https://api.openpremise.com\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

## Composable skills

- `skills/decompile-tests/SKILL.md` (reverse-compile test suites into `requirements.md` functional claims)
- `skills/formalise-requirements/SKILL.md` (synthesize deterministic shadow models and `.oppack` specifications gated fail-closed)
- `skills/maintain-assurance/SKILL.md` (per-commit deterministic-first continuous assurance with incremental formalisation)

The first run opens `Assure: proposed intent — review and merge to accept` or shows the summary draft. **Approve and run** in Conversation is a human action. Return the pull request link, first Assure comment line and local result, then stop. Never merge.

## References

- [flask.md](references/flask.md)
- [postgres.md](references/postgres.md)
- [postgres-local.md](references/postgres-local.md)
- [http.md](references/http.md)
- [mysql.md](references/mysql.md)
- [python.md](references/python.md)
- [adapter-bridge.md](references/adapter-bridge.md)
- [running.md](references/running.md)
- [results.md](references/results.md)
- [feedback.md](references/feedback.md): one object or a JSON list of up to 10 objects
- [references/coverage.md](references/coverage.md)
- [agent.md](references/agent.md)
