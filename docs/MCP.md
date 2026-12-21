# Assure over MCP

With Assure v1, run `/assure` in your coding agent. Review selected files before sending them and approve changes before installation. The commands below describe v0.3.0.

Assure v1 targets 25 free keyless checks per hour per IP without an account. GitHub sign-in and Actions OIDC share $5 in free credit for 50 million uncached input tokens. Use it on every commit and while editing in your coding agent. Then prepay $0.10 per million uncached input tokens. Ring-1 cache hits cost $0.00, with no seat fees.

For remote checks, connect a Streamable HTTP client to `https://mcp.openpremise.com/mcp`. Start with `list_profiles`. Send selected files with `check_code` or `check_pqc`. A named PQC pack checks matching declarations only. Use `pqc-all-boundaries` to include dependency manifests.

For local checks, the stdio client reads your working tree and calls the Assure API. It reports the requirement, the supporting evidence, any open assumptions and the next step. [VERDICTS.md](VERDICTS.md) explains each result.

## First five minutes

Download `https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz` and its SHA-256 checksum `https://github.com/Symbolia-Assurance/assure-action/releases/latest/download/assure-mcp.pyz.sha256` into the same directory. Run `shasum -a 256 -c assure-mcp.pyz.sha256` and continue when it prints `assure-mcp.pyz: OK`.

Point the archive at your repository:

```sh
python3.14 -I -B assure-mcp.pyz start --repo . --api-url https://api.openpremise.com
```

`start` reads the checkout locally before any request. It names the web stack (Flask, FastAPI, Django, standard-library http.server, Express or Next.js App Router) and any PostgreSQL or MySQL driver in the dependency files, and picks the served profile for that stack (a profile is the set of rules Assure checks for one kind of system; `GET /v1/profiles` lists them). It then checks the whole working tree once. When the checkout holds no `.assure/declaration.json`, the declaration is drafted from your code for that run, and nothing is written to the repository. It prints each rule's result, the fact each rule that is not established is missing, and one next step per rule. `--json` prints the same result as one document for an agent. The exit code is the service's policy exit (0, 1 or 2), and 2 when no check ran.

A first run on a small Flask app whose `GET /health` the draft does not yet list as public, against a local deployment of the API (output shortened to four of its six rules):

```text
Assure | Flask | http://127.0.0.1:18080
python-auth-declared-model | check 19f094901717a1b2d01f9523bc52a4ca | 2139.2 ms | declaration drafted from your code
  DISPROVEN  AUTH-1
    next: At app.py:8 (GET /health): breaks "Every private route needs sign-in"; add the guard or, if GET /health is public by design, list it in public_routes in .assure/declaration.json; then rerun the check.
  REPRESENTATION  AUTH-3
    missing: a faithful input: the declaration leaves out identity_writers (declaration.json#/identity_writers), which AUTH-3 reads
    next: Declare identity_writers (where the signed-in user is set) in .assure/declaration.json, naming your own helper or wrapper if the app uses one; assure_propose_declaration drafts the file. Then rerun the check.
  HOLDS  AUTH-4
  MISSING METHOD  AUTH-6
    missing: a method for this input shape
    next: No source change closes AUTH-6: Symbolia owns the missing method or baseline. Keep the result as reported, or send assure_feedback with the check_id and obligation.
-> After an edit, check only what changed: python3 -B -m assure_mcp check --diff HEAD --profile python-auth-declared-model
-> Give your agent the same loop: claude mcp add assure -- python3 -B -m assure_mcp --repo /path/to/repository --api-url https://api.openpremise.com
```

A database driver is named with its profile. PostgreSQL and MySQL profiles read the server itself, so connect a read-only role through the GitHub Action ([QUICKSTART-ACTION.md](QUICKSTART-ACTION.md)). A deployment without anonymous checks requires a key to list profiles. `start` still names the stack and the profile. To use an account, sign in with GitHub at `https://openpremise.com`, create a key on your account page, and set `ASSURE_API_KEY` to that key.

`HOLDS` means the rule holds on the evidence Assure read. `HOLDS (proved under named premises)` means a theorem or genesis premise supports the rule under the conditions shown. `HOLDS (under named premises)` marks a conditional reading without that proof claim. Open the proof tree with `assure_tree` and the check ID to see what supports the result. For `DISPROVEN`, read the file and line before applying the suggested change. For `NOT ESTABLISHED`, follow the next step for the missing fact.

### A rule that is not established

Every row of a check's `remediation` list whose rule does not read holds carries:

| Field | What it holds |
|---|---|
| `missing` | The fact the service named as missing, in its own words. |
| `missing_at` | The file and line, or the declaration pointer, where it was looked for. |
| `owner` | Who closes it: `agent`, `operator` or `symbolia`. |
| `next_step` | One sentence to act on now, ending with the rerun. |
| `explain` | The exact `assure_explain_gap` arguments for the row. |

A reason that names `declaration.json#/<field>` is closed by declaring that field in `.assure/declaration.json`. A custom decorator, login helper or wrapper is declared by its own name under `guards` (what requires sign-in before a route runs) or `identity_writers` (where the signed-in user is set); [DECLARATIONS.md](DECLARATIONS.md) lists the fields. An `operator` row asks for the intended rule as one sentence in `requirements.md`. A `symbolia` row asks for no source change. Any other row names its `assure_explain_gap` call.

### The agent loop

1. `claude mcp add assure -- python3 -B -m assure_mcp --repo /path/to/repository --api-url https://api.openpremise.com`
2. The agent edits a route and drops its guard. `assure_check_diff` returns `fails` with the route, file and line.
3. The agent restores the guard. `assure_check_diff` returns `holds` for the rule. When the server's answer to `GET /v1/profiles` carries an `Assure-Check-Authority` header (a digest of its build and your account's settings, sent to a request with a key), the same bytes sent again are answered from the local cache.
4. `assure_explain_gap` with a row's `explain` reads its evidence and closing action. `assure_tree` with the `check_id` reads the proof tree.
5. With the checkout restored, `assure_check_diff` reports `no_changes`.

## Install

For one agent-led setup, give your coding agent the Assure skill with the request "Set up Assure on this repository for GitHub pull requests and local edits." The skill opens the setup pull request with the GitHub Actions OIDC workflow and registers the local stdio server against the same repository. On a host with anonymous checks enabled, the agent can check agreed sources locally in the same session. [Action quickstart](QUICKSTART-ACTION.md)

From the Assure checkout, with Python 3.14 and Git available:

```sh
claude mcp add assure -- python3 -B -m assure_mcp
```

For another repository, give the agent the absolute path of `assure-mcp.pyz`, after verifying its checksum.

```sh
claude mcp add assure -- python3.14 -I -B /path/to/assure-mcp.pyz --repo /path/to/repository --api-url https://api.openpremise.com
```

The default repository is the process working directory. `--only app.py --only routes.py` limits the session to those sources. A tool call can narrow the selection. `python3 -B -m assure_mcp --selftest` prints the tool list and the configured endpoint without sending a request.

## Account and endpoint

The API defaults to `https://api.openpremise.com`. For another endpoint, set `ASSURE_API_URL` or pass `--api-url`. Existing `ASSURE_API` configurations still work. HTTP is accepted on loopback. Set `ASSURE_ACCOUNT_URL` or `--account-url` to change the account site from `https://openpremise.com`.

On a deployment with anonymous checks enabled, the client starts keyless if no Assure key is configured. Pass `--keyless` to force that mode. The session can read its own result. To use an account, remove `--keyless` from the local registration and set `ASSURE_API_KEY` in its environment. The client also accepts the file `ASSURE_KEY_FILE` names or the default file at `~/.config/openpremise/credentials`. Use a user-owned regular file with mode 0600 holding the key or a JSON object with an `api_key` field. A missing file explicitly named by `ASSURE_KEY_FILE` stops the request.

In Assure v0.3.0, the default keyless allowance is 25 checks per source IP each day (IPv6 uses a /64). GitHub sign-in and Actions OIDC share one $5 starter credit. Ordinary checks cost $0.10 per million processed input tokens. Forwarded model work, including reports, requirement translation and proof work, costs the model's token price plus 20%. Review the quote and [data handling](DATA.md) before enabling these features.

Prepared profiles send locally redacted structural facts. Checkout and PQC checks send selected, screened source files and required declarations, requirements and dependencies. In v0.3.0, additional model jobs, chat and account usage history require authentication. On a limit response, wait for the indicated reset or approve the agent's suggested connection. Review an exhausted balance at `https://openpremise.com/billing`.

MCP excludes `.env` and credential files, refuses recognized GitHub tokens and private keys in inputs, and never uses GitHub CLI credentials for API access.

`assure_connect` starts sign-in. Where the MCP environment names a device issuer (a sign-in service on the API's own address that issues an Assure key once a person approves; Hosting settings, below), it returns the public user code, verification URL and poll interval; after the human approves, call the tool again with `advance: true` in the same process. With no device issuer named, open the account site returned in `connect_url`. To use account credit, sign in with GitHub at `https://openpremise.com`, create a key on your account page, and set `ASSURE_API_KEY` to that key. A credit refusal or anonymous trial cap includes `billing_url` and `next_step` for the agent to pass to the developer. The human decides whether to connect or buy credit.

## Tools

| Tool | Route or source | Result |
|---|---|---|
| `assure_profiles` | `GET /v1/profiles` | Served profile IDs, inputs and byte limits. |
| `assure_propose_declaration` | `POST /v1/declaration-proposal` | A proposed declaration and fields to confirm, using eligible sources selected by the profile and optional `only`. |
| `assure_check` | `POST /v1/checks` or `POST /v1/check` for PQC | Supply `profile` and optionally `only`, a list of relative file names. An explicit `files` map submits prepared text artifacts. Eligible modifications and new nonignored files participate in checkout checks. |
| `assure_explain_gap` | Session result or `GET /v1/checks/{id}/tree` | Supply `check_id`, `obligation` (the rule's id, such as `AUTH-3`) and optionally `machine` (the part of the check that reads the rule, as the result names it). Read the matching evidence and closing action. |
| `assure_connect` | Device authorization or browser sign-in | Public sign-in instructions and session progress. |
| `assure_check_diff` | Local Git diff and `POST /v1/checks` | Checks dirty, staged and untracked inputs or a named local base, reports included scope, actionable rows and cache status. |
| `assure_status` | Local cache and `GET /v1/profiles` | Endpoint, key mode, detected profiles and numeric allowance headers received. |
| `assure_usage` | `GET /v1/usage` | Account credit and usage. |
| `assure_feedback` | `POST /v1/feedback` | Send a deliberate note and receive a receipt. |
| `assure_tree` | `GET /v1/checks/{id}/tree` | The account's authorized proof tree. |

A checkout check reports the paths selected and whether it used a declaration draft. Where a row carries `kernel_word`, it is the core's own answer for the rule (`holds`, `disproven` or `not_established`); read it beside `status`. A rule that holds on a named premise, an assumption the check did not read, lists that premise and, where there is one, the step that would close it; keep both with the result. A witness locator identifies the file and line the checker returned. A limited checkout describes only the submitted files. For Next.js App Router, use `assure_check` with the full configured checkout so the server receives the app and pages root observations.

Keyless `assure_check` covers the served web stacks and prepared artifacts for PostgreSQL declared and observed, MySQL declared, and HTTP observed. For `http-observed-baseline`, pass the collector's prepared `files`, selected endpoint IDs in `scope`, and the corresponding `scope_binding` with `endpoint_tokens` and `identity_binding`. The Action quickstart describes collection for live databases and HTTP endpoints. [Action profile roster](QUICKSTART-ACTION.md#11-profiles)

For a PQC checkout check, put the following line in the root `REQUIREMENTS.md`.

> - All encryption and cryptographic connections across our stack must use post-quantum cryptography.

Call `assure_check` with `{"profile":"pqc-all-boundaries","send_files":true}` to send the requirement and the screened tracked inputs to `POST /v1/check`. The proof tree names the cryptographic boundaries, dependency leaves and open premises. Set `"floor":"enterprise"` to require those premises to be closed.

Run the same PQC checkout check from the terminal with `assure-mcp.pyz start --profile pqc-all-boundaries --send-files` through Python 3.14. On hosts with anonymous checks enabled, PQC and ordinary checks share the keyless quota.

The stdio server waits up to 1.45 seconds for a check, then returns a session-local `request_id` if work continues. Call `assure_check` with that ID alone to read it without another submission. Keep the server running until the result arrives. Different inputs produce different idempotency keys. The live API determines completion time.

The Action's manifest and withholding logic runs before either a proposal or a check sends source. Eligible source is uploaded to the configured endpoint. The collector excludes private paths and refuses recognized embedded secrets, ambiguous links and inputs outside its limits. Review the proposed scope before sharing proprietary code. See the [data policy](DATA.md).

## Hosting settings

Set `ASSURE_ANONYMOUS_CHECKS=1` on the API process to enable keyless access in v0.3.0. The installation admits up to 1,000,000 checks and 5,000 proposals per day, with at most 25 of each per source address (an IPv6 /64 network counts as one address; source addresses inside verified cloud-connector CIDRs admit up to 5,000 checks per day per IP or /64, configurable via `ASSURE_KEYLESS_CLOUD_CIDRS`). Reads are limited to 120 per minute per address and 2,400 per minute per installation. Quotas survive a restart. The existing access controls apply to other routes.

For an existing device issuer on the API origin, set `ASSURE_DEVICE_AUTHORIZATION_PATH`, `ASSURE_DEVICE_TOKEN_PATH` and `ASSURE_DEVICE_CLIENT_ID` in the MCP environment. The token endpoint must return an Assure account key. The MCP connection keeps that key in process. Running the CLI with `--connect` waits for device approval and saves the resulting key in the file `ASSURE_KEY_FILE` names, or else in `~/.config/openpremise/credentials`.

## Check an edit

Run `python3 -m assure_mcp check --diff HEAD --profile python-auth-declared-model` in the Assure checkout. For another repository, pass `--repo`. The standalone archive accepts `--check-diff` with the same optional local revision. The CLI waits for a completed verdict and returns the service's policy exit code when present. Over MCP, a check still running returns a `request_id`: call the same tool with that `request_id` alone, in the same session, to read it.

`floor` (`general` or `strict`) asks for a premise floor: on `general` a rule can read as holding on a named premise; on `strict` such premises must be closed, and those left open are reported as gaps. An unavailable or unconfirmed floor stops the reading. A cache hit is a previously completed result for the same screened inputs, profile, account, options and freshly validated service authority. Unversioned deployments still run checks. Review the scope, witness and named premise before editing, then rerun using the same base.
