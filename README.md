# Assure GitHub Action

Assure checks a pull request against the requirements you give it. Read each result with its evidence and any assumptions. A check can return `HOLDS`, `DISPROVEN` or `NOT ESTABLISHED`. A green job alone does not establish every requirement. The pull request comment shows the counts for disproven requirements, those that hold and those still open. Start with the counterexamples and follow the Proof Tree link to review each result, source location and assumption.

## Check a pull request

This example checks post-quantum cryptography (PQC). It sends screened, tracked source and configuration files to Assure. Review [what leaves the runner](docs/DATA.md) before enabling uploads. For a web app or database, use the [stack guide](docs/QUICKSTART-ACTION.md).

Put this requirement in one root file named `REQUIREMENTS.md`.

```text
- All encryption and cryptographic connections across our stack must use post-quantum cryptography.
```

Save the workflow as `.github/workflows/assure.yml`. GitHub OIDC supplies the identity for the run.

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
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09
      - uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1
        with:
          python-version: "3.14"
      - uses: Symbolia-Assurance/assure-action@v0
        with:
          profile: pqc-all-boundaries
          send-pqc-files: "true"
```

`@v0` follows releases. For a fixed version, replace `v0` with the commit from `gh api repos/Symbolia-Assurance/assure-action/commits/v0 -q .sha`.

A PQC check needs matching declarations. It exits successfully only when the result holds at the chosen floor. Read the open premises before relying on it. To check a deployed service, you also need evidence of its active configuration.

## Use Assure in an editor

With Assure v1, run `/assure` in your coding agent. Review selected files before sending them and approve changes before installation. The commands below describe v0.3.0. Connect a remote MCP client to `https://mcp.openpremise.com/mcp`. Call `list_profiles` to see the supported inputs. For guided setup, give your agent `skills/assure/SKILL.md`.

For a local checkout, run these commands from the repository root with Python 3.14 and Git installed. The client reads files locally and sends the selected evidence to the hosted API.

```sh
set -e
curl -fsSLO https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz
curl -fsSLO https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz.sha256
shasum -a 256 -c assure-mcp.pyz.sha256
python3.14 -I -B assure-mcp.pyz status --repo .
claude mcp add assure -- python3.14 -I -B "$PWD/assure-mcp.pyz" --repo "$PWD"
```

Start without a key. To use account credit, run `python3.14 -I -B assure-mcp.pyz login`. [MCP setup](docs/MCP.md) explains permissions, limits and the inputs each check sends.

For a local application check before committing, run `python3.14 -I -B assure-mcp.pyz check --diff HEAD`. If you automate this in `.git/hooks/pre-commit`, preserve any existing checks and review which files will be sent.

## Supported stacks

| Stack | Profile or Pack | What is checked |
|---|---|---|
| Python (Flask, Django, FastAPI, stdlib HTTP) | `python-auth-declared-model` | Route guards, session and auth invariants against your declaration (Flask auto-drafts in a PR) |
| JavaScript and TypeScript (Express, Next.js) | `typescript-express-declared-model`, `typescript-nextjs-declared-model` | Express route guards and Next.js App Router handlers (requires qualified OpenPremise reader) |
| PostgreSQL (14 to 18) | `postgresql-observed-baseline`, `postgresql-declared-model` | Live catalog and config facts against pinned baselines or `raw/declaration.json` |
| MySQL (8.0 and 8.4) | `mysql-declared-model` | Connection settings and declarations in `raw/submission.json` |
| HTTP endpoints | `http-observed-baseline` | Captured response headers, TLS and security headers offline with scope binding |
| Post-Quantum Cryptography (11 packs) | `pqc-all-boundaries` | Quantum-resistant key exchange, signatures, cipher suites and migration readiness |
| Custom `requirements.md` | `formalise: auto` | Requests additional analysis for unresolved requirements when available. New analysis can incur charges. Set `formalise: false` to opt out. |

## Application and database exit codes

| Code | Meaning |
|---|---|
| `0` | No blocking result within the reported scope. |
| `1` | A requirement failed or the configured policy blocked the check. |
| `2` | Invalid input, missing or revoked API key, or missing `id-token: write` permission. |
| `3` | Nothing could be established, a typed refusal stopped the run, or `mode: lint` ran on a pull request. |

A `fails` reading on a read machine is red whatever `fail-on` says. A status you name in `fail-on` also turns the reading red and sets the exit.

## Documentation

- [Full Technical Reference](docs/REFERENCE.md) — all inputs, outputs, privacy and withholding guarantees, modes without charges, per-profile file caps, and job-log format contracts
- Guides: [Quickstart](docs/QUICKSTART-ACTION.md), [One-page first run](docs/FIRST-RUN-ACTION.md), [MCP setup](docs/MCP.md), [First evaluation](docs/BETA-TESTER-BRIEF.md)
- Reference pages: [Reading verdicts](docs/VERDICTS.md), [Scope and claims](docs/SCOPE.md), [Data and privacy](docs/DATA.md), [Known issues](docs/KNOWN-ISSUES.md)
- Website and API: `https://openpremise.com` (`https://api.openpremise.com`)
- Open-source kernel and Lean 4.35.0 models (Apache-2.0) `https://github.com/OpenPremise/openpremise`
- Dataset and benchmarks: `https://huggingface.co/datasets/OpenPremise/openpremise`

## Licence

Elastic License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
