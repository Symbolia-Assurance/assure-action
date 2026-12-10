# Assure GitHub Action

Assure brings formal verification to pull requests and AI coding agents — returning machine-checked `HOLDS`, `DISPROVEN`, or `NOT ESTABLISHED` verdicts on every run. Every deterministic decision is backed by the Apache-2.0 OpenPremise Rust kernel (`https://github.com/OpenPremise/openpremise`) and Lean 4.35.0 proofs.

**Agent skill:** Give your coding agent `skills/assure/SKILL.md` for guided repository setup and remediation.

## GitHub Actions quickstart

Use GitHub OIDC (`id-token: write`, `$5` starter credit with no API key) or pass `ASSURE_API_KEY` for Hosted Pro continuous formalisation (`formalise: auto` runs automatically when `requirements.md` is present):

```yaml
on:
  push:
  pull_request:

concurrency:
  group: assure-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  assure:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
      pull-requests: write
    steps:
      - uses: actions/checkout@<full commit sha of the release you trust>
      - uses: actions/setup-python@<full commit sha of the release you trust>
        with:
          python-version: "3.14"
      - uses: Symbolia-Assurance/assure-action@v0
        with:
          api-key: ${{ secrets.ASSURE_API_KEY }}
          formalise: auto
```

Pin `@v0` to follow releases automatically, or freeze a 40-hex commit SHA (`gh api repos/Symbolia-Assurance/assure-action/commits/v0 -q .sha`).

## Remote and Local MCP

**Remote MCP (Streamable HTTP):** connect any MCP client directly to `https://mcp.openpremise.com/mcp`.

**Local MCP (`assure-mcp.pyz`):** download the latest standalone archive and checksum, verify, sign in once across all projects, and register with your agent:

```sh
curl -fsSLO https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz
curl -fsSLO https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz.sha256
shasum -a 256 -c assure-mcp.pyz.sha256
python3 assure-mcp.pyz login
claude mcp add assure -- python3.14 -I -B "$ASSURE_MCP_ARCHIVE" --repo "$ASSURE_REPO_ROOT" --api-url https://api.openpremise.com
```

Optional local pre-commit hook to catch `DISPROVEN` before `git push`:

```sh
printf '#!/bin/sh\npython3.14 -I -B assure-mcp.pyz check --diff HEAD --repo . --api-url https://api.openpremise.com\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

## Supported stacks

| Stack | Profile or Pack | What is checked |
|---|---|---|
| Python (Flask, Django, FastAPI, stdlib HTTP) | `python-auth-declared-model` | Route guards, session and auth invariants against your declaration (Flask auto-drafts in a PR) |
| JavaScript and TypeScript (Express, Next.js) | `typescript-express-declared-model`, `typescript-nextjs-declared-model` | Express route guards and Next.js App Router handlers (requires qualified OpenPremise reader) |
| PostgreSQL (14 to 18) | `postgresql-observed-baseline`, `postgresql-declared-model` | Live catalog and config facts against pinned baselines or `raw/declaration.json` |
| MySQL (8.0 and 8.4) | `mysql-declared-model` | Connection and `raw/submission.json` security invariants across 7 machines |
| HTTP endpoints | `http-observed-baseline` | Captured response headers, TLS and security headers offline with scope binding |
| Post-Quantum Cryptography (11 packs) | 11 PQC `.oppack` packs | Quantum-resistant key exchange, signatures, cipher suites and migration readiness |
| Custom `requirements.md` (Hosted Pro) | `formalise: auto` | Continuous shadow formalisation of natural-language requirements with `$0.00` caching on unchanged commits |

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Green — nothing examined was disproven within the reported bounds (or `fail-on` excluded it). |
| `1` | Red — at least one obligation is `DISPROVEN` (or a prove-class or `fail-on` status triggered). |
| `2` | Red — invalid input, missing or revoked API key, or missing `id-token: write` permission. |
| `3` | Yellow — nothing could be established, a typed refusal stopped the run, or `mode: lint` ran on a pull request. |

A `fails` reading on a read machine is red whatever `fail-on` says. A status you name in `fail-on` also turns the reading red and sets the exit.

## Documentation and Links

- [Full Technical Reference](docs/REFERENCE.md) — all inputs, outputs, privacy and withholding guarantees, free modes, per-profile file caps, and job-log format contracts
- Guides: [Quickstart](docs/QUICKSTART-ACTION.md), [One-page first run](docs/FIRST-RUN-ACTION.md), [MCP setup](docs/MCP.md), [Beta tester brief](docs/BETA-TESTER-BRIEF.md)
- Reference pages: [Reading verdicts](docs/VERDICTS.md), [Scope and claims](docs/SCOPE.md), [Data and privacy](docs/DATA.md), [Known issues](docs/KNOWN-ISSUES.md)
- Website and API: `https://openpremise.com` (`https://api.openpremise.com`)
- Open-source kernel and proofs (Apache-2.0): `https://github.com/OpenPremise/openpremise`
- Dataset and benchmarks: `https://huggingface.co/datasets/OpenPremise/openpremise`

## Licence

Elastic License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
