# Assure GitHub Action

Assure checks the software your code runs on. From your own GitHub Actions workflow it reads your PostgreSQL server or your site's HTTP responses and tells you, obligation by obligation, what holds, what is disproven, and what it could not establish and why. The check reads green only when nothing it examined is disproven, and the first line of every result says how much it could see.

The Action collects facts in your runner. The check runs on Symbolia's server at `api.openpremise.com`. The verdict comes back into your runner and, on a pull request, onto the pull request as annotations.

**Install.** Give this to your agent: `skills/assure/SKILL.md`. It knows the supported routes, what the Action needs from your repository, and where it stops.

Assure returns information. What to change is your call; your agents can act on the result directly — every reading carries the obligation, the machine, the evidence and the reason.

**Served today:** seven profiles. `postgresql-observed-baseline`: intent-free, from a connection or an artefacts directory. `postgresql-declared-model`: an artefacts directory (`raw/declaration.json`) or a connection with `.assure/declaration.json`. `http-observed-baseline`: an artefacts folder holding an endpoint manifest and captured response heads; the Action produces the scope binding and passes the identity key by pipe. `mysql-declared-model`: a MySQL server, from a mysql:// connection plus your declaration file (`declaration`), or an artefacts directory holding `raw/submission.json`. `python-auth-declared-model`: a Python (Flask) repository, from the checkout in one step; the Action proposes a drafted declaration in a pull request the merge accepts; FastAPI, Django and standard-library http.server repositories with your declaration. **Requires reader qualification:** `typescript-express-declared-model`: Express route guards from a JavaScript or TypeScript checkout. Checks require a matching, admitted OpenPremise reader. Without one, the check is refused: report the check id to Symbolia. **Requires reader qualification:** `typescript-nextjs-declared-model`: App Router handler checks require a qualified Next.js OpenPremise reader.

Known-vulnerability scanners check your code against a list of what has broken before. Assure checks the requirements supported by the selected profile against the files and observations you submit.

Assure is the check that reads green only when nothing it examined is disproven. For each requirement examined, read the result alongside its evidence and open premises. Requirements outside the submitted scope receive no assurance from that run.

- `postgresql-observed-baseline`: your server against what is observed and pinned public baselines; you declare nothing. From a connection, or from an artefacts directory the collector wrote.
- `postgresql-declared-model`: your server against a declaration you write (`raw/declaration.json`). When the check carried your `requirements.md`, the verdict also carries `requirements`: one row per requirement line, with its `id`, its `sentence` as you wrote it, and one of three states.
- `http-observed-baseline`: the response heads you captured for the endpoints you select, offline; the Action produces the scope binding itself.
- `mysql-declared-model`: a MySQL server, from a `mysql://` connection and your declaration file (`declaration`), or an artefacts directory holding `raw/submission.json`. Seven machines read it, M1 to M4, M6, M7 and M8, and the check contacts no server. Its report is written as for every served profile.

PostgreSQL majors 14 to 18 are supported. Real-run evidence exists for PostgreSQL 17 and 18.

## Local MCP setup

Set up both surfaces in this session. Keep GitHub Actions on OIDC with `id-token: write` and leave the `api-key` input unset. Register `assure` in the current coding agent's local MCP configuration. Open the v0.2.0 release page at `https://github.com/Symbolia-Assurance/assure-action/releases/tag/v0.2.0`. Download `https://github.com/Symbolia-Assurance/assure-action/releases/download/v0.2.0/assure-mcp.pyz` and its SHA-256 checksum `https://github.com/Symbolia-Assurance/assure-action/releases/download/v0.2.0/assure-mcp.pyz.sha256` into the same directory. Run `shasum -a 256 -c assure-mcp.pyz.sha256` and continue when it prints `assure-mcp.pyz: OK`. For local setup, see [`docs/MCP.md`](docs/MCP.md). Resolve `ASSURE_MCP_ARCHIVE` and `ASSURE_REPO_ROOT` to the actual absolute paths before registering. With Claude Code, run:

```sh
claude mcp add assure -- python3.14 -I -B "$ASSURE_MCP_ARCHIVE" --repo "$ASSURE_REPO_ROOT" --keyless --api-url https://api.openpremise.com
```

Use the same stdio command in another agent's MCP configuration. Pass the same explicit `--api-url` to that command. Use keyless mode for initial setup and leave GitHub identity in the Actions runner. Keep local MCP registration out of the pull request. If the archive is unavailable, finish the pull request and report the file needed to complete local setup.

After the data yes and before handing back, use the registered MCP server to run `assure_check` for the agreed source scope. If the agent cannot reload its MCP configuration in this session, run the archive with `start` and the same local repository and endpoint arguments. Apply the same path selection with `--only` when consent covers a subset. Use `assure_check_diff` after edits. Report the first local result with the pull request result. If MCP returns `billing_url` and `next_step`, relay them to the developer.

MCP excludes `.env` and credential files, refuses recognized GitHub tokens and private keys in inputs, and never uses GitHub CLI credentials. GitHub Actions OIDC stays in the runner.

To use these account endpoints, sign in with GitHub and use your account's API access. Eligible charges can draw from the shared starter credit. Add prepaid credit when needed. To persist your key once across all local projects (MCP and pre-commit) and wire any GitHub repository in two lines:

```sh
python3.14 -I -B "$ASSURE_MCP_ARCHIVE" login
gh secret set ASSURE_API_KEY < "$HOME/.config/openpremise/api_key"
```

You can also pass `ASSURE_API_KEY` directly in your local agent environment.

## What a check claims

A green check claims this: within the bounds its first line states, nothing the rules Symbolia holds could check was disproven; every obligation that could not be established is named with what would establish it. The claim covers those rules and those observations, and nothing beyond them. It does not say the database is fit for its purpose.

A run that read nothing never goes green: it is yellow and exits 3. When no obligation on the machines read holds, the first line says "nothing could be established". It never means "no issues".

[SCOPE.md](docs/SCOPE.md) states the claim and its limits in full.

## What leaves your runner

The Action sends catalog facts (roles, memberships, object ACLs, policies, functions, schemas, settings and similar) and, when the runner can read them, your configuration files. Before anything is sent, the collector withholds every secret-bearing value whole, every comment in your configuration files is replaced with `# <withheld comment>`, and every string literal in a policy expression is replaced with `'<withheld literal N>'` (except a setting name written as a standard-quoted `'name'` directly after `current_setting(`, which is sent as written). The collector never reads table contents, password hashes, key material or other sessions' statements. Your connection string and password stay in your runner. The Action sends only the files the profile reads, each within its size limit. The server deletes the collected facts when the check ends and keeps the verdict for 30 days; on Assure Pro a sealed copy of the collected facts is kept beside the verdict for the paid formalisation, which alone reads it, and no API route returns it (see [DATA.md](docs/DATA.md)). The report is on by default in `mode: api`: after a verdict the Action asks for it, which sends the verdict record (never your files) through OpenRouter to a model, asking for zero data retention, and `report: false` turns it off; the Action reads the repository-root `requirements.md` by default and sends its text, your own promises; name another file in the `requirements` input, or set `requirements: none` to send none in that separate request field; by default, on every plan, a line of that text that does not match one of the profile's statements word for word also goes to Claude Haiku through OpenRouter, unless an earlier reading of it is kept, drawn from your account's `formalisation` line (with no balance left there, none is sent), and `compile-requirements: false` keeps those lines from it. In `mode: api` the Action sends that text (within 65536 bytes, 256 lines and 8192 bytes per line, from a regular file; a root file that is a symbolic link or beyond them is not sent, and one notice says why), your repository name and the commit (on a pull request, its head commit); the server keeps them with the check for 30 days. Setting `requirements` to `none` stops the separate requirements text and goal-map fields only: the repository and the commit are still sent and kept with the check for 30 days. On the Python profile it does not remove a tracked root `requirements.md` from `raw/repository/requirements.md`; that raw file is still sent to the first declaration proposal and to lint/check submissions under the Python file-selection rules. Naming a different requirements input does not remove that root copy either. [DATA.md](docs/DATA.md) lists every item.

## Quickstart

You need:

- the permission `id-token: write` on the job that runs Assure, so the Action signs in with your workflow's GitHub identity and you store no key; or, instead,
- an Assure API key from Symbolia (it starts with `asr_`), stored as the repository secret `ASSURE_API_KEY`;
- outbound HTTPS from the runner to `api.openpremise.com` (port 443);
- Python 3.14 on the runner and, to collect over a connection, the PostgreSQL client (`psql`);
- a collection role with read access to settings and statistics only, if you collect over a connection.

Rotate a stored key with `POST /v1/keys/rotate` during its rotation window; a GitHub sign-in key lasts at most an hour and never rotates, and you can revoke stored keys on your account page.

The smallest job, for files you collected and committed in `collected/`, running continuously on every push and pull request (with in-flight runs cancelled per ref and one sticky pull request summary comment); put this in `.github/workflows/assure.yml`:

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
      - name: Check out the repository
        uses: actions/checkout@<full commit sha of the release you trust>

      - name: Set up Python 3.14
        uses: actions/setup-python@<full commit sha of the release you trust>
        with:
          python-version: "3.14"

      - name: Assure check
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          artefacts: collected
```

To catch `DISPROVEN` locally before `git push`, add a 1-line `pre-commit` hook:

```sh
printf '#!/bin/sh\npython3.14 -I -B assure-mcp.pyz check --diff HEAD --repo . --api-url https://api.openpremise.com\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

When `ASSURE_API_KEY` (`api-key`) and `requirements.md` are present on a Pro account, the Action automatically runs continuous shadow formalisation against `requirements.md` using your unified prepaid balance (no separate formalisation budget is needed), caches unchanged relevant commits at `$0.00`, and surfaces shadow verdicts with a 1-line status footer in the Check Run and pull request comment. If prepaid credit is exhausted (`402 credit_exhausted`), deterministic checks still report cleanly and the footer links to `https://openpremise.com/billing`; on free accounts (`403 tier_required`), deterministic checks succeed cleanly with no error.

Keep `contents: read` beside `id-token: write`: naming one permission sets the others to none. Your Assure account is your GitHub owner, on the Free plan the first time it signs in, and each run gets a key that lives for that run only.

On a `pull_request` event the Action also posts the result as one comment on the pull request, "Assure: N rules broken by this change", with what is broken and the fix, what still holds, and what was not checked yet. Its lines are rendered from the verdict with no model, except the report's: when the report is written, the paragraph under the comment's heading and the full report folded below it are a language model's text, written from the verdict's record ([QUICKSTART-ACTION.md](docs/QUICKSTART-ACTION.md#the-report), "The report"). Each later run of the same job and profile updates that comment; two jobs, or two profiles, on one pull request each keep a comment of their own. The first run after you move your pin from an earlier release posts one new comment and marks the earlier one superseded, with its reading kept folded underneath. The Action posts it with the workflow's own token, so the job needs `pull-requests: write` under `permissions:` (keep `contents: read` beside it); the jobs on this page grant it. Without that permission the comment is not posted, the job log carries one notice naming the line to add, and the verdict, the job summary and the exit code are unchanged.

With an API key instead, pass it from a secret. The declared profile reads collected files. Put the collector's output in a directory that holds `raw/`, add your declaration as `raw/declaration.json`, commit the directory, then add these steps. The checkout step puts the directory on the runner; for a directory made by an earlier job, fetch it with `actions/download-artifact` instead.

```yaml
      - name: Check out the repository
        uses: actions/checkout@<full commit sha of the release you trust>

      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          api-key: ${{ secrets.ASSURE_API_KEY }}
          profile: postgresql-declared-model
          artefacts: collected
          fail-on: fails
```

Use `@v0` on the `Symbolia-Assurance/assure-action` line. It moves to each new release when Symbolia publishes, so you get fixes without editing your workflow. A moving ref runs what Symbolia last published; every release is first served by production and reviewed before merge, and each release also has an immutable tag `v0.1.N`. If your repository admits only actions pinned to a commit SHA, set `tag` to the release tag you selected. Then `git ls-remote https://github.com/Symbolia-Assurance/assure-action "refs/tags/$tag" "refs/tags/$tag^{}"` prints the release's commit SHA (on the `^{}` line when the tag is annotated, else on its only line), and each release's notes print the line to copy. Write the `uses:` line as `Symbolia-Assurance/assure-action@<40-hex sha> # <selected release tag>`, so the comment names the release the SHA belongs to, and move both together to a newer release.

To freeze, pin a full 40-character commit SHA of `Symbolia-Assurance/assure-action` in place of `@v0`; in a clone, `git -C assure-action rev-parse HEAD` prints it. If your repository requires SHA pins, pin the commit that `@v0` resolves to; `gh api repos/Symbolia-Assurance/assure-action/commits/v0 -q .sha` prints it. Pin every third-party action to the full commit SHA of the release you trust. The `source:` line of `skills/assure/VERSION` names another commit: the Assure source commit the Action was built from. It is not a commit of the Action repository, so it never goes in a `uses:` line. The `pin:` line of `skills/assure/VERSION` says the same: the build cannot know which Action commit you pin, so it names none.

`SOURCE-CONTRACT.json` at the top of this repository records the digest of the Assure source the tree was built from, the files that built it and the digest of every file it ships, with its details in `SOURCE-CONTRACT-DETAIL.json`; `DIST-MANIFEST.json` lists each shipped file with its digest and the reason it ships.

The [full quickstart](docs/QUICKSTART-ACTION.md) covers the collection role, collecting over a connection, managed PostgreSQL, running the collector yourself, complete workflow files that run on pull requests and on pushes to your default branch, the HTTP captures, and every typed outcome.

## Inputs

| Input | Default | Meaning |
|---|---|---|
| `api-key` | none | Your Assure API key. Pass it from a secret. Leave it out when the job has `id-token: write` under `permissions:`: the Action then signs in with the workflow's GitHub identity. |
| `api-url` | `https://api.openpremise.com` | Set this to `https://api.symbolia.ai` to use the earlier release during the 90-day rollover. The published API is `https://` only. Plain `http://` is accepted only for a loopback host (`127.0.0.1`, `::1` or `localhost`), for a local test server. |
| `mode` | `api` | `api`: the check runs on the Assure API. `feedback`: no check runs; the Action signs in, sends only the notes in the `feedback` input, and charges nothing; a note not confirmed fails the run with its typed outcome. |
| `profile` | `postgresql-observed-baseline` | The checker profile to run. |
| `connection` | none | A libpq connection string or URI. Pass it from a secret. |
| `artefacts` | none | A directory of collected files. Use this or `connection`, never both. |
| `collection-role` | the user in `connection` | The role's name inside the database. Set it when a connection pooler's login name differs. |
| `collection-privileges` | `pg_read_all_settings,pg_read_all_stats` | The roles you granted to the collection role. |
| `data-dir` | none | Where the runner can read the server's data directory. Used with `connection`. |
| `config-dirs` | none | Directories outside the data directory that hold configuration files. Used with `connection`. |
| `fail-on` | `fails` | Which statuses fail the job, or `never`. |
| `requirements` | unset | A requirements file to send with the check as a separate request field. Unset, the Action reads the repository-root `requirements.md` by default and sends its text; with no such file it sends none and says nothing, and a root file it cannot send (a symbolic link, beyond the bounds, not UTF-8 text) is not sent: the check runs and one notice says why. A file you name that cannot be sent stops the run with exit 2. `none` sends no text in this request field and prints no notice (a file named `none` is then reached as `./none`). Only `none` in lower case is the sentinel: `NONE` names a file, and on a file system that ignores case, such as the default on macOS, a file named `none` answers to it. `mode: local` does not read requirements. The repository and the commit (on a pull request, its head commit) go with it, with `none` too. Sent in API and lint uploads; lint creates no stored check. Independently, the Python bundle includes tracked root `requirements.md` as `raw/repository/requirements.md`, including with `requirements: none`; see DATA.md. |
| `report` | unset | The report is on by default in `mode: api`: unset or `report: true` asks for it; `report: false` turns it off. Local mode never asks for one. Reports are written for every served profile; a report that states anything the verdict's record does not hold is withheld. |
| `feedback` | `''` | A deliberate feedback note: one JSON object, or a JSON list of up to 10 objects, as a string or the path of a JSON file your workflow wrote. Each note is sent once, in order: in `mode: api` after the check, or in `mode: feedback` with no check run. `mode: local` and `mode: lint` send none. The accepted receipt ids are set as the `feedback-ids` output, how many notes the API confirmed as `feedback-confirmed`, and the path of the receipts file as `feedback-receipts`. |
| `output` | `assure-verdict.json` | Where to write the verdict file. |
| `python` | `python3` | The Python interpreter the Action runs on: 3.11 or later outside `mode: local`. In `mode: local` the Action provisions Python 3.14 with `actions/setup-python` (your job's `PATH` is unchanged) and runs the check on it; when 3.14 cannot be provisioned, the run stops with exit 2 (`bad_input`) naming the Python it found. |

An agent without an API key can post a feedback note too, on `POST /v1/feedback/keyless` with no key header.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Green: nothing disproven within the bounds the first line states; or red with exit 0 because your `fail-on` leaves the disproven status out (or is `never`, which still exits 1 on a prove-class obligation that is not proven), and the first line says so. |
| 1 | Red: something is disproven and your `fail-on` stops on it, a prove-class obligation is not proven, a status you chose to stop on was read, or under strict (`fail-on: unresolved-security`) an obligation marked `security: true` is unresolved. |
| 2 | Red: bad input, or an API key that is missing, unknown or revoked. Fix the inputs, the files or the key. With no key, the job needs `id-token: write` under `permissions:`. |
| 3 | Yellow: nothing could be read at all, or a typed outcome stopped the check. The failure file holds the reason and what to do. Also `mode: lint` on a pull request: no check ran there; remove `mode: lint` from that workflow. |

The colour is green, red or yellow. A `fails` reading on a read machine is red whatever `fail-on` says. A status you name in `fail-on` also turns the reading red and sets the exit. `fail-on: unresolved-security` is the strict preset; it is never the default, and while a profile marks no obligation it changes nothing ("strict: no obligations marked").

The Action sets these outputs: `verdict-path`, `outcome`, `exit-code`, `colour`, `not-established` (how many obligations could not be established), and with the report on also `report-status`, `report-url`, `report-cost-usd`, `report-charge-usd` and `report-allowance-remaining`. On `postgresql-observed-baseline`, when the Action writes `assure-requirements-draft.md`, it also sets `requirements-draft`, that file's path (empty when nothing was drafted). In `mode: api` with the `feedback` input set, and in `mode: feedback`, it also sets `feedback-ids` (the accepted feedback receipt ids, comma-separated in send order; empty when none was accepted), `feedback-confirmed` (how many notes the API confirmed with a receipt; 0 when none was) and `feedback-receipts` (the path of `<output>.feedback.json`, written beside the verdict file with each accepted receipt's `id`, `duplicate` and `kind` and never the note text; empty when the file could not be written). `mode: feedback` sets the same three outputs, and `outcome` is `feedback` when every note is confirmed (exit 0, colour green). `mode: local`, `mode: lint` and `mode: api` with an empty `feedback` set none of the three.

## What is never charged

Three modes of the Action charge nothing. `mode: lint` collects and checks your files in the runner, then sends them to `POST /v1/lint`, which lists the problems it finds; nothing is charged, but it counts against your rate limits. `mode: local` runs the checker in the runner and sends nothing; it runs only from the Assure source tree, and this published Action refuses it with `bad_input`. It runs on CPython 3.14: started by another Python, it runs again under the Python 3.14 the Action provisioned, or else the first `python3.14` on `PATH`, and with neither it stops with exit 2 naming the Python it found. From the source tree it also runs as one command, with no `INPUT_*` variables set: `python3 -m action.entry --mode local --artefacts DIR --profile P [--fail-on ...] [--out FILE]`. Each `--<input> VALUE` (or `--<input>=VALUE`) sets the input of that name (`--out` is `output`); an unknown flag, or one with no value, stops with exit 2 naming its `INPUT_` form, and `api-key`, `connection` and `identity-key` are read from the environment only. `mode: feedback` runs no check and charges nothing: it sends only the notes in the `feedback` input, signing in with `api-key` or, when the job has `id-token: write` under `permissions:`, the workflow's GitHub identity, and it needs no `artefacts`, `connection` or `api-key`. From the source tree it also runs as one command: `python3 -m action.entry --mode feedback --feedback notes.json`, with `INPUT_API_KEY` read from the environment only (or the OIDC environment on a runner). Deliberate feedback (the `feedback` input) is free on every plan. A check in `mode: api` and its report can be charged: what a check costs is in [Plans and usage](docs/QUICKSTART-ACTION.md#starter-credit-and-prepaid-usage), and what a report costs in [The report](docs/QUICKSTART-ACTION.md#the-report).

## Where the verdict goes

- **The verdict file:** JSON at the `output` path, schema `assure.serve.verdict/v1`, with every reading and its premises. [VERDICTS.md](docs/VERDICTS.md) explains how to read it.
- **The job summary:** the first line (colour, coverage, bounds, finding), one sentence on what it means, then counts by status and one line per obligation (on `postgresql-observed-baseline`, an M6 `deviates` line is followed by the functions it read, one entry per function with its login roles), on the run page. In `mode: api`, after the check the Action reads `GET /v1/usage` (free) and prints one log line naming your plan, for example "Assure: plan Free (free)". On a plan other than Free the job summary and the pull request comment's footer add the plan line, such as "Plan: Pro (pro).", and a checks line; on Pro it says what `charged: true` means there: the check is counted in your account's checks, except on a Symbolia internal account, whose checks are not counted there, and the free check credit does not limit checks (at zero, checks still run). On another agreement (`usage`, `enterprise`, `internal`) the checks line gives the count alone, "Checks: N on this account." On the free plan the log line is followed by "Assure: Checks: N on this account; check credit USD C of USD S left.", the pull request comment's footer adds the plan line, "Plan: Free (free).", and that check credit line, and the job summary is unchanged (a free API run's summary still equals the local one). These lines are not in the verdict file, so an API verdict still equals the local one; a server whose usage document names no `tier` adds none of them.
- **Annotations:** the first line is the first notice; each `fails` reading is an error and each `deviates` reading is a warning, up to 50.
- **The ignored line:** one notice, "N name(s) not read by profile P: ...", lists the names under `artefacts` the profile does not read. A file that matches only an optional input and is over that input's byte cap is left out of the bundle and listed there as "NAME: over CAP bytes (optional input)" (a sidecar beside `raw/` as "NAME beside raw/: ..."); the check then runs on the rest, and what comes back depends on the profile. `postgresql-observed-baseline`: a dropped `raw/pg_hba.conf` (cap 1 MiB) gives a verdict, charged, whose first line counts the refused machines; M2, M3 and M4 read `representation: pg_hba.conf absent from raw`, so nothing about authentication rules is established. `postgresql-declared-model`: after a dropped `raw/pg_hba.conf`, the check still runs on the rest against your declaration with no observed HBA rules; M4 and M8 name the missing source in their `source_not_visible` gaps and read `missing_premise`, while the final `verdict` or `no_verdict` and any charge follow the remaining inputs and normal outcome policy. `http-observed-baseline`: a dropped `raw/response-heads/endpoint-NNN.txt` (cap 64 KiB) that the sidecar still lists is refused as an input fault (`UNEXPECTED-ARTEFACT`), not read around. `python-auth-declared-model`: a supplied `raw/REPOSITORY.json` is kept unchanged. If it still lists a dropped repository file, the step stops with `profile_refused` (`input_pin_differs`: `file_absent`, naming the file; exit 3, not charged), and the ignored line is not printed because no verdict came back. Removing its file row without recomputing that supplied manifest's tree does not repair its pin. When no manifest is supplied in `mode: api`, the generated manifest lists only the retained files, so the checked repository excludes the dropped file; the remaining repository and declaration decide the outcome and exit under normal charge policy, and a returned verdict prints the ignored notice. Keep each repository file under the profile's cap (512 KiB for python-auth) or out of the repository you declare. `mysql-declared-model` has no optional input. `typescript-express-declared-model` and `typescript-nextjs-declared-model` omit files excluded by their repository input patterns and refuse an incomplete source inventory. A required input over its cap still stops the run with `oversize_input` (exit 2).

When the Action cannot produce a verdict, it writes a failure file at the `output` path instead, with the outcome, the reason and what to do.

## Lines the Action prints

Four lines the Action prints to the job log, with their placeholders, so a workflow step or a test can match them without reading the source. `action/entry.py` exports each format as the constant named in the first column.

| Line | Format | Placeholders |
|---|---|---|
| Names not read (`NOTICE_LINE`) | `::notice title=Assure::<count> name(s) not read by profile <profile>: <names>` | `<count>` is how many collected names the profile does not read; `<profile>` is your `profile` input; `<names>` is the first 20 of them, comma separated, then ` and N more` when there are more. Printed only when at least one name was not read. |
| Lint summary (`LINT_LINE`) | `Assure: lint: <reading>; <findings> finding(s); nothing was charged; policy exit <exit>; <output>` | `<reading>` is `ready for a check` or `fix these before a check`; `<findings>` is the number of findings; `<exit>` is 0 or 2, or 3 on a pull request; `<output>` is the `output` path the lint record was written to. The last line of a `mode: lint` run. |
| Withheld (`WITHHELD_LINE`) | `Assure: <withheld>` | `<withheld>` is the sentence of counts starting `Withheld in the runner before anything was sent:`, followed by one more sentence starting ` Also:` when expressions, unparseable lines or not-observed lines were also withheld; the same text as the job summary's "Withheld in the runner" section. Printed before anything is sent. |
| Feedback sent (`FEEDBACK_LINE`) | `Assure: feedback: <confirmed> of <notes> notes confirmed; exit <exit>` | `<confirmed>` is how many notes the API confirmed; `<notes>` is how many notes the `feedback` input holds; `<exit>` is 0. The last line of a `mode: feedback` run in which every note was confirmed. |

The order each mode prints these lines in, as `entry.ORDER` in `action/entry.py` names them (`tests/serving/test_issue_1960_accept.py` pins it against a run in each mode). Each is printed only when its condition above holds; other lines, such as the masks, the annotations and the verdict line, can come before, between and after them.

- `mode: api`: `WITHHELD_LINE`, `NOTICE_LINE`
- `mode: local`: `WITHHELD_LINE`, `NOTICE_LINE`
- `mode: lint`: `WITHHELD_LINE`, `NOTICE_LINE`, `LINT_LINE`

The text after `title=Assure::` in the notice and the `<output>` path in the lint summary are printed as workflow-command data: a `%` in them is printed as `%25` and a newline as `%0A`, and the notice's text is cut to 300 characters ending in `…` when a long name list exceeds that. An error annotation's reason is cut the same way at 300 characters.

## Read more

- [Beta tester brief: one page for your first run](docs/BETA-TESTER-BRIEF.md)
- [One-page first run](docs/FIRST-RUN-ACTION.md)
- [Full quickstart](docs/QUICKSTART-ACTION.md)
- [What a verdict claims](docs/SCOPE.md)
- [Known issues](docs/KNOWN-ISSUES.md)
- [Reading a verdict](docs/VERDICTS.md)
- [What is collected and where it goes](docs/DATA.md)

## Licence

Elastic License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
