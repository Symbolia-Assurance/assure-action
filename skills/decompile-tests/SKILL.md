---
name: decompile-tests
description: "Reverse-compile a repository test suite into concise functional property claims in requirements.md."
---

# Decompile Tests into Requirements

Use this skill to extract durable, human-readable functional invariants from an existing test suite into `requirements.md` before formalisation.

## 1. Collect test files without running them

Scan `tests/`, `test/`, `spec/`, and `*_test.*` files read-only. Ignore snapshots, generated fixtures, and mock-only wiring assertions.

## 2. Separate real invariants from test scaffolding

Keep only behavioral, security, authorization, boundary, and state-transition promises the system must hold in production:

- Route authentication, role, and tenant isolation rules.
- Input size bounds, schema validation, and fail-closed refusals.
- Cryptographic, TLS, token expiry, and rotation invariants.
- Persistence, idempotency, and audit/redaction rules.

Discard brittle assertions tied to internal mock call counts, private helper names, or exact error prose.

## 3. Write concise claims to `requirements.md`

Write one clear Markdown bullet per functional claim in repository-root `requirements.md`, grouping by domain. Cite the source tests only in commit or PR notes, keeping `requirements.md` plain natural language.

```text
- Every protected route requires a valid session or bearer token before handler execution.
- Stored records are keyed by account identifier and never scan across tenant directories.
- Requests above the plan upload ceiling are rejected before body reads complete.
```

## 4. Validate locally with `assure-mcp`

Run `python3.14 -I -B assure-mcp.pyz status --repo . --api-url https://api.openpremise.com` and hand `requirements.md` to the `formalise-requirements` skill.
