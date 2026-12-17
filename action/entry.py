"""The Assure Action's entry point, run by `action.yml` in the customer's own runner (DIRECTOR-DIRECTION-SERVE-003;
SERVE-001 U2).

    "$ASSURE_PYTHON" -I -B "$GITHUB_ACTION_PATH/entry.py"

Every input arrives as an environment variable (INPUT_MODE, INPUT_API_KEY, INPUT_API_URL, INPUT_PROFILE,
INPUT_ARTEFACTS, INPUT_CONNECTION, INPUT_COLLECTION_ROLE, INPUT_COLLECTION_PRIVILEGES, INPUT_DATA_DIR, INPUT_CONFIG_DIRS,
INPUT_FAIL_ON, INPUT_ALLOW_PARTIAL, INPUT_SCOPE, INPUT_SCOPE_BINDING, INPUT_ACCEPTED_SCOPE_REF, INPUT_IDENTITY_KEY,
INPUT_REPORT, INPUT_FEEDBACK, INPUT_ALLOW_OVERAGE, INPUT_REQUIREMENTS, INPUT_FORMALISE, INPUT_COMPILE_REQUIREMENTS, INPUT_FRESH_CHECK,
INPUT_OUTPUT, INPUT_DECLARATION, INPUT_SEND_LOCK_FILES), with
GITHUB_STEP_SUMMARY, GITHUB_OUTPUT and RUNNER_TEMP, and (serve-019) GITHUB_WORKSPACE, GITHUB_REPOSITORY and GITHUB_SHA
for `requirements_upload`. Issue #1953: run from the source tree as `python3 -m action.entry --mode local --artefacts DIR
--profile P [--fail-on ...] [--out FILE]`, each `--<input> VALUE` sets its INPUT_* name (`--out` is INPUT_OUTPUT) before
any input is read; an unknown flag is `bad_input` naming its INPUT_ form, and the API key, the connection and the
identity key are never read from a flag. Before anything else is printed,
the API key and the connection are masked with `::add-mask::`. When run as a script, the process environment is then cut
to a short list (PATH, locale, temporary directory, proxy and CA settings), so no child process inherits a key, the
connection or a runner token.

`mode: api` (the default) is the thin client. The check runs on Symbolia's server:
  the inputs -> the API's profile list (`GET /v1/profiles`: each profile's input allow-list and the global limits) ->
  the frozen collector in the runner (or the `artefacts` directory) under those bounds, so an unlisted or oversize file
  never leaves the runner -> `POST /v1/checks?fail_on=...[&allow_partial=1]` over TLS with the key -> poll while 202 -> the returned
  envelope is written to the output path -> the job summary and annotations are rendered here from it -> the exit code
  is the envelope's `policy.exit` (never derived here). A failure envelope gives its outcome's exit code. `fail-on` is
  sent in its canonical form (serve-035); the server checks it against the profile; `unresolved-security` is the strict preset. `allow-partial`
  is `true` or `false` (default false; any other word is `bad_input`) and no longer changes the exit (serve-016).
  `scope` (a JSON file holding the list of selected ids), `scope-binding` (a JSON file holding the whole binding
  object, {<map>: {id: token}[, <record>: {...}]}, serve-010) and `accepted-scope-ref` (a string) are sent as
  request-body fields, never as files and never read from the collected bundle. The binding's keys must be exactly the
  map and records the API's profile list gives (a profile it lists without a map takes no `scope-binding`, and a
  profile it lists without a `scope` takes no `scope`: `bad_input` before anything is collected or sent). A non-empty `accepted-scope-ref` is refused in both modes before anything is read, collected
  or sent, with the API's own reason: no accepted scope record can be resolved yet (serve-007 F2). Unset, nothing is
  sent (serve-006 gap 1).
  A profile whose listing names the `identity_binding` record (http-observed-baseline; serve-012) with no
  `scope-binding` file reads `artefacts` as the caller's endpoint manifest directory (manifest.json and the response
  heads it names) and takes no connection: the Action makes the binding itself. Before anything is collected it runs
  the HTTP identity producer with a fresh per-job key on a pipe, then the collector with the same key
  (`action.http_identity`); the producer's record is sent as the wrapped `scope_binding` and its ids as `scope` (a
  `scope` input must list exactly them). With a `scope-binding` file (a caller who bound and collected the bundle with
  a key of their own), `artefacts` is that bundle and the wrapper is sent as written, as for any bound profile. `identity-key` takes only `pipe` (the default); any other value is masked first and refused (`bad_input`)
  before anything is read. The key is never printed, never in an environment variable or a file, and nothing persists
  between runs.
  `report` (serve-014, DD-103: `true` or `false`; unset is on in api mode and off in local mode; any other word is `bad_input` before anything is read): after
  a verdict envelope comes back, the Action asks for its claim-tree report (`Client.report`: POST, then GET while 202,
  bounded). The job summary keeps the complete deterministic reading, then the written body, appendix and the line
  naming the report page; for a withheld report, or one the API refused (`tier_excludes`, a delivery failure), it
  carries the deterministic summary and "The report was withheld: <reason>." (`serve.render.report_withheld_line`), with the page
  line when a record came back. A refused report is one `::warning`, never an error. The verdict file, the exit code
  and the `outcome` output are the verdict's whatever the report did; the outputs add `report-status` (written,
  withheld, refused, or running when the poll ran out while the report was written: serve-015, with the page line)
  and `report-url` (the page, `<api-url>/v1/checks/<id>/report.html`, opened with the key). The
  verdict file is the envelope byte for byte, so the page is named in the summary and the outputs, never inside it.
  `mode: local` refuses `report: true` (`bad_input`) before anything is read: the report runs on the API only.
  `feedback` is separately off by default. One deliberate JSON object, a JSON list of up to 10 objects (issue #5569),
  or a workflow-written file path holding either sends each note in order only in api mode, after the primary file,
  outputs and summary. The actual server check id overrides each note's id. Each note's bounded, single-attempt
  request adds only a validated receipt or a known typed outcome to the summary, and the first note not confirmed
  stops the rest; a list adds one closing count line. A refused input adds a bounded error annotation with a repair
  step; an unconfirmed delivery adds a warning. No note
  text, path, server reason or exception message is displayed. A feedback fault never changes the check result.
  serve-015: `allow-overage` (`true` or `false`, default false; any other word is `bad_input` before anything is
  read) sends `allow_overage: true` with the report request, so a report beyond the account's monthly allowance runs
  and its overage is charged. The summary adds one line from the record, "Report: cost USD x.xxx, charged USD y.yyy,
  allowance remaining USD z.zz" (`serve.render.report_cost_line`), or, for `allowance_exhausted` past a monthly
  allowance, "Report: allowance exhausted: USD q needed; set allow-overage or top up", or, when the account has no overage budget
  and allow-overage cannot admit the report, "...; top up, or set an overage budget with PATCH /v1/account (or ask your
  agent to)" (serve-039 R1; issue #3078: the customer sets the budget;
  serve-030: past the free
  report balance, which no top-up or overage admits, the refusal's own sentence alone, as for `job_ceiling`, DD-079
  Decision 10); the outputs add `report-cost-usd`, `report-charge-usd` and
  `report-allowance-remaining` (empty when the record carries none).
  serve-023: the check's `Idempotency-Key` is derived from the request's content (`action.client.check_key`: the
  bundle digest of the files sent, the profile, the scope fields, the requirements text's digest with the repository,
  commit and provenance sent beside it (serve-025 merge), and the query), so one check is made per distinct request:
  a later run that sends the same request gets the stored verdict back from the server, not charged again.
  serve-035 (DD-094 §7 (3) and (4)): `fail-on` is sent in one canonical form (`action.client.canonical_fail_on`) and
  is never part of the key: it is applied at render on the stored verdict, so a run under another fail-on gets the
  same check, not charged again, decided under its own fail-on.
  `fresh-check` (`true` or `false`, default false; any other word is `bad_input` before anything is read) sends a
  random key instead, for a deliberate re-check. In `mode: local` it changes nothing.
  serve-035 (DD-094 §7 (2)): the API marks a verdict it served from its store `replay: true` with `first_checked_at`;
  the job summary's first lines and the log then say "Stored verdict for the same request, first checked <time>;
  nothing was charged this run." (`serve.render.replay_line`; issue #8272: " by engine <first 12 hex>" follows <time>
  when the stored verdict names its engine), and a stored report (`replay: true` on the report
  answer) sets `report-charge-usd` to 0 with the line "Report: cost USD x.xxx, charged USD y.yyy on the first check
  <time>; nothing was charged this run" (`serve.render.report_replay_line`).
`mode: lint` (serve-043) runs the same local steps as `mode: api` up to and including the local file check, then sends the
upload to `POST /v1/lint` instead of `POST /v1/checks` (never `Client.submit`): nothing is charged and no check runs.
The lint record is written to the output path; the findings go to the job summary and as `::warning` annotations; the
outputs are `outcome` (`lint`), `exit-code` (0 when nothing was found, else 2) and `lint-findings` (the count).
Issue #3168: every lint run says LINT_PREFLIGHT (a pre-flight, no check ran, remove `mode: lint`) as the job
summary's first line and one notice, and on a pull request as the one Assure comment.
`mode: local` runs the check in the runner with the engine this tree vendors. Its code is `action/local_mode.py`,
imported only in that branch; the public Action tree does not ship it, and there `mode: local` is `bad_input`. No
engine byte runs before the engine pin is verified (`serve.pin`, which imports no engine module).
Issue #6818: local mode runs on CPython 3.14 (`ENGINE_PYTHON`), the Python the adapters' parser pins name. In local
mode `action.yml` provisions it (actions/setup-python, python-version 3.14, without changing the job's PATH) and hands
its path over as ASSURE_ENGINE_PYTHON; run as a script on another Python, the entry runs again on that interpreter, or
else on the `python3.14` on PATH (`engine_rerun`), and with none that runs 3.14 the run is `bad_input` naming the Python
it found (`ENGINE_PYTHON_REASON`).

The last stdout line reads `Assure: <the verdict line>; <outcome>; policy exit <n>; <path>` (serve-016: the verdict
line is `serve.render.verdict_line`, the job summary's headline and the first `::notice`), for example `Assure: green: 5
of 8 machines read, 3 refused; declared premises: 0; version pins: major 18; nothing disproven; not established: 4;
verdict; policy exit 0; assure-verdict.json`. An envelope without `colour`, from an older server, gives the coverage
phrase there instead (`serve.render.first_line`), or nothing for one without `machines`. The step outputs add `colour`
(green, red or yellow) and `not-established` (how many obligations were not established); a failure gives `colour` red
for exit 2 and yellow otherwise, and an empty `not-established`. serve-019: a verdict that carries requirement rows adds
`requirements-not-established` and `requirements-disproven` (counts of those rows); the summary and the annotations
carry the rows (`serve.render`).

Exit codes: 0 nothing disproven (or fail-on never), 1 something disproven, 2 bad input, 3 could not look (the
input-integrity gate stopped the check, or nothing could be read), a typed refusal or a delivery failure
(`api_unreachable`, `api_error`); an outcome with no exit code of its own (for example `rate_limited`) exits 3.
`unauthenticated` exits 2, red, as DD-073's table puts auth and key failures (serve-016, REFUTATION-028 F5); so does
`key_expired` (issue #1262).
`allow-partial` is still accepted and changes no exit (serve-016). Every failure writes the failure envelope at the output path, its
summary and one `::error` line. The summary names a check only when the check reached the server: the server's check id
is kept in `detail.check_id` (from its failure envelope, or from a verdict that came back and then could not be used);
a refusal the API answered says which request it refused (`detail.answered`, set by the client): the profile list
(`GET /v1/profiles`, before anything is collected: nothing was sent), the upload (the files were sent and not kept) or
a poll (the check was sent; the failure file carries the id from the 202); a refusal in the runner reads "No check was
sent." (`serve.render.check_line`). The key, the connection, its password and the collector's raw output are never printed,
and customer text reaches stdout only escaped as workflow-command data.

Before anything is checked or sent, `action.withhold` withholds every configuration comment and every string literal in
the policy expressions but a `current_setting(` setting name (issue #2551), in every mode and for a connection or an artefacts directory alike (the customer's directory is
never changed); the counts are printed and added to the job summary. First, `action.withhold.apply` checks that the
collector's REDACTION-MANIFEST.json (read beside raw/, never uploaded) binds its sidecar to the bytes as collected
(refutation 005, WH-4). When the collector's sidecar records the session facts (the collector this Action ships
does), the job summary states them in two plain lines: whether the collection session was read-only, and TLS to the
server as the server reported it (`serve.markers.session_lines`). In api mode the verdict's shape is checked before it
is rendered: a malformed verdict is `api_error` (exit 3), with the failure file and the step outputs written.

Issue #1186 part 2: on a `postgresql-observed-baseline` verdict (api and local mode alike), after the verdict file is
written, the Action drafts a declaration from the bundle it already collected and withheld in the runner
(`draft_proposal`: raw/catalog_snapshot.json and the server major in raw/COLLECTION-SIDECAR.json) and writes two files
beside the verdict file: assure-declaration-proposal.json (the proposal record, `assure.declare_proposal.propose`) and
assure-requirements-draft.md (`requirements_draft`), with its typed companion assure-requirements-typed.json
(`typed_companion`; in api mode `typed_requirements` sends each unchanged drafted sentence as its typed row). The job summary adds one short section naming the leaves proposed,
the keys to confirm and the rows that need intent (`proposal_markdown`). Nothing new is sent to the API: the drafter
reads only the withheld bytes, so the proposal holds no literal the withholding pass replaced. With no snapshot, no
readable server major, or a major outside 14..18, nothing is drafted and nothing is said; a write fault is one
`::warning`. The verdict file and the exit never change; the one output it adds is `requirements-draft`, the draft's
path, which action.yml's next step uploads with `continue-on-error`, so a failed upload leaves the exit as it was. The
drafter is imported only there (`_proposal_module`): action/declare_proposal.py in the public tree,
assure/declare_proposal.py in this checkout. Issue #3267: when the section came back (the run drafted requirements),
the job summary's first line, the `::notice` lines and the last stdout line that carry "top action: state it in
requirements.md" read "top action: review the drafted requirements in Assure's proposal pull request (or the
assure-requirements-draft artifact)" instead (`drafted_top_action`); the verdict file keeps the entries' own actions.

Issue #2435: in api mode, with a PostgreSQL connection and profile `postgresql-declared-model`, the Action collects as
for the observed baseline and places the checkout's `.assure/postgresql-declared-model.json`, else
`.assure/declaration.json` (issue #2927; under GITHUB_WORKSPACE; a link, a
linked `.assure/`, a file that is not regular or cannot be read is `bad_input`; issue #3861: a `.assure/declaration.json`
of another schema than POSTGRESQL_DECLARATION_SCHEMAS is passed over, named in one FOREIGN_DECLARATION_LINE) in the collector's raw/ as
raw/declaration.json (`checkout_declaration`, `action.collect._gather` `declare`), before the bundle limits and the one
withholding pass, so its `declared_predicate` literals are numbered with the snapshot's. With no such file it drafts
one from the collected snapshot before that pass (`draft_proposal`; the draft holds the customer's own literals, so the
merged draft reads as the draft did), checks on it, writes the proposal record (assure-declaration-proposal.json)
beside the verdict file and proposes it in Assure's own pull request (`action.declaration_draft.propose`, as for
python-auth): the run says `declaration=unaccepted-draft`. When nothing can be drafted the missing file is refused as
before. On a pull request, a checkout declaration not yet on the base branch bounds the run the same way. The
`declaration` input stays refused with a PostgreSQL connection.

Issue #2189: on a pull_request event with GITHUB_TOKEN set, after the job summary is written, the verdict is also
posted as one pull request comment (`post_pr_comment`, the body `serve.render.pr_comment_markdown`, decided from the
summary's own red findings), found again by its marker and updated in place on each later run. F10 (#4994): on the
setup run (`setup_run`: the pull request's base branch has no `.github/workflows/assure.yml`) the comment says what
Assure found in your code, not what the change does. A 403 (the job's token
lacks `pull-requests: write`) is one `::notice` naming the line to add; any other GitHub refusal is one `::warning`; the
verdict file, the outputs and the exit never change.

This module imports, at its top, the standard library and modules that never import the engine: `action.client`,
`action.declaration_draft` (python-auth's declaration drafted and proposed in Assure's own pull request through
`action.client.GitHub` with the workflow token GITHUB_TOKEN, never printed; serve-102 r2),
`action.repository_manifest` (python-auth's raw/REPOSITORY.json, serve-099), `action.withhold`, `serve` (flags), `serve.bundle`, `serve.markers`, `serve.outcomes` and `serve.render`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import datetime
import shutil
import stat
import sys
import tempfile
import urllib.parse
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__' and __spec__ is None:
    # Start by module name with an explicit source root and keep the caller's directory.
    _env = {name: value for name, value in os.environ.items() if not name.startswith('PYTHON')}
    _env['PYTHONPATH'] = str(_ROOT)
    os.execve(sys.executable, [sys.executable, '-s', '-P', '-B', '-m', 'action.entry', *sys.argv[1:]], _env)

from action import client as client_mod, declaration_draft, http_identity, pqc, repository_manifest, withhold  # noqa: E402
from action.client import CHECK_ID_RE, DEFAULT_URL, FEEDBACK_BODY_BYTES, FEEDBACK_LIMITS, LINT_SCHEMA, VERDICT_SCHEMA, Client, GitHub, allow_list, canonical_fail_on  # noqa: E402
from action.client import STDLIB_PROFILE  # noqa: E402
from serve import FLAGS, bundle, is_development, markers, proof_tree, render  # noqa: E402
from serve.outcomes import OUTCOMES, Refusal, identity_declared_stack, identity_required_step, malformation  # noqa: E402
FEEDBACK_LIST_NOTES = 10                         # issue #5569: the most notes one feedback input may hold

DEFAULT_PROFILE = 'postgresql-observed-baseline'
# BURDEN-CUTS-D-1: with `profile:` left out, the checkout names none (no committed declaration of a stack and no one
# application stack in its files: none found, or two); one sentence, the line to add and the values it takes.
PROFILE_UNTOLD = ('Assure could not tell the profile; set profile: under with: to '
                  'python-auth-declared-model, '
                  'typescript-express-declared-model, typescript-nextjs-declared-model, '
                  'or (with connection or artefacts) '
                  'postgresql-observed-baseline, postgresql-declared-model, mysql-declared-model, '
                  'http-observed-baseline.')
DEFAULT_OUTPUT = 'assure-verdict.json'
FAILURE_SCHEMA = 'assure.serve.failure/v1'
MODES = ('api', 'lint', 'local', 'feedback')       # issue #6269: feedback sends notes and runs no check
# Issue #6818: `mode: local` runs the engine on CPython 3.14, the Python the adapters' parser pins name (they take the
# version from the running interpreter), whatever the runner's python3 is: run as a script on another Python, the
# entry re-runs itself on the interpreter action.yml's setup-python step provisioned (ASSURE_ENGINE_PYTHON), else on the
# `python3.14` on PATH, and with neither the run is refused by name, never checked on the runner's interpreter. Api and lint modes run where they are (the engine runs on the server).
ENGINE_PYTHON = (3, 14)
ENGINE_PYTHON_NAME = 'python3.14'
ENGINE_PYTHON_PATH = 'ASSURE_ENGINE_PYTHON'          # action.yml: the python-path setup-python 3.14 provisioned, or ''
ENGINE_PYTHON_SEEN = 'ASSURE_ENGINE_PYTHON_RERUN'    # set on the re-run, so a python3.14 that is not 3.14 runs once
ENGINE_PYTHON_REASON = ('local mode needs CPython 3.14 to run the engine; found Python %s (%s), and no Python 3.14 '
                        'could be provisioned by actions/setup-python or found as python3.14 on PATH: check the '
                        'Action\'s setup-python step in the job log, or set the python input to a Python 3.14 '
                        'interpreter')
MAX_INPUT = 4096
MAX_SCOPE_FILE = 65536
# serve-007 F2: the API's own reason (serve.profiles.SCOPE_REF_REASON; a test holds the two equal). The server refuses
# every accepted-scope-ref, so the Action refuses it before anything is collected, read or sent.
SCOPE_REF_REASON = ('no accepted scope record can be resolved for this account and profile yet; omit '
                    'accepted_scope_ref for a first-run comparison')
MAX_NOTICE_NAMES = 20
# Issue #397: the lines the Action prints, exported so docs/customer/README-ACTION.md ("Lines the Action prints") can
# show each with its placeholders and the docs test can render them; each `%(name)s` is the README's `<name>`.
NOTICE_LINE = '::notice title=Assure::%(count)d name(s) not read by profile %(profile)s: %(names)s'
LINT_LINE = 'Assure: lint: %(reading)s; %(findings)d finding(s); nothing was charged; policy exit %(exit)d; %(output)s'
FEEDBACK_LINE = 'Assure: feedback: %(confirmed)d of %(notes)d notes confirmed; exit %(exit)d'     # issue #6269
FEEDBACK_MODE_NO_INPUT = 'feedback mode needs the feedback input'                                # issue #6269
WITHHELD_LINE = 'Assure: %(withheld)s'
# Issue #1960: the order each mode prints the lines above in, each only when its condition holds; README-ACTION.md
# lists the same order under its table and tests/serving/test_issue_1960_accept.py pins it against a run in each mode.
ORDER = {'api': ('WITHHELD_LINE', 'NOTICE_LINE'),
         'local': ('WITHHELD_LINE', 'NOTICE_LINE'),
         'lint': ('WITHHELD_LINE', 'NOTICE_LINE', 'LINT_LINE')}
# issue #1263 (GitHub OIDC sign-in): with no api-key the Action signs in with the job's GitHub OIDC token; with neither,
# it stops before anything is collected or sent and names the one workflow line to add
NO_CREDENTIAL_REASON = ('Assure needs this workflow\'s GitHub identity or an api-key. Add `permissions: id-token: write` '
                        'to the job that runs Assure (keep `contents: read` beside it), or pass api-key from a secret.')
OIDC_LINE = 'Assure: signed in with this workflow\'s GitHub identity as account %s; the key for this run expires at %s'
MAX_LINT_LINES = 50
# Issue #3168: a workflow left on `mode: lint` ran on every pull request for days and never checked anything, and a
# clean lint exits 0. Every lint run says so first: the job summary's first line, one notice and, on a pull request,
# the one Assure comment (`post_pr_comment` with `body`).
LINT_PREFLIGHT = ('This was a pre-flight: no check ran. '
                  'Remove `mode: lint` from your workflow to check every pull request.')
# The Director, 25 Oct 2026 (chief 5971, lint part c): `mode: lint` on a pull request checks nothing, so it never exits
# green there: exit LINT_ON_PR_EXIT (3, the exit table's "no check ran" yellow; 2 stays a lint finding or a bad input)
# with one error line saying so. By hand (`workflow_dispatch`) or on any other event the exit stays 0 clean, 2 findings.
LINT_ON_PR_EXIT = 3
LINT_ON_PR = 'mode: lint ran on a pull request, so no check ran. Remove `mode: lint` from your pull request workflow.'
# Issue #1186 part 2: on the observed PostgreSQL profile the Action drafts a declaration beside the verdict file,
# from the catalog snapshot it already collected and withheld (`draft_proposal`). serve/envelope.py PROPOSAL_FILE
# names the same file.
PROPOSAL_PROFILE = 'postgresql-observed-baseline'
DECLARED_PROFILE = 'postgresql-declared-model'      # issue #2435: run on a connection with the checkout's declaration
DECLARED_TITLE = declaration_draft.TITLE        # issue #2927: one proposal pull request, one title for every profile
DECLARED_CHECKOUT_PATH = '.assure/postgresql-declared-model.json'   # issue #2927: PostgreSQL's draft, at its own path
POSTGRESQL_DECLARATION_SCHEMAS = ('assure.postgresql.declaration/v1',)   # issue #3861: assure.declare.SCHEMA (a test holds them equal)
FOREIGN_DECLARATION_LINE = ('::notice title=Assure::%(rel)s is not read as PostgreSQL intent: its schema is `%(schema)s`, '
                            'not `%(pg)s`; it is left to its own profile')
DECLARED_SOURCE = 'the collected catalog snapshot'
PROPOSAL_FILE = 'assure-declaration-proposal.json'
REQUIREMENTS_DRAFT_FILE = 'assure-requirements-draft.md'
FEEDBACK_RECEIPTS_SUFFIX = '.feedback.json'           # issue #6268: <output>.feedback.json
FEEDBACK_RECEIPTS_SCHEMA = 'assure.action.feedback-receipts/v1'
# Issue #1186 (coordination 7588): the draft's typed companion, written beside it; read beside the requirements file
# that is sent (`typed_requirements`)
REQUIREMENTS_TYPED_FILE = 'assure-requirements-typed.json'
# Issue #2651: the check's proof tree, written beside the verdict for every account (`write_proof_tree`); the pull
# request comment links the API's page for it only when the verdict carries a `tree_url` (every plan, PLAN-GATES-OUT-1)
PROOF_TREE_HTML = 'assure-proof-tree.html'
PROOF_TREE_JSON = 'assure-proof-tree.json'
MAX_TYPED_BYTES = 256 * 1024
PROPOSAL_SNAPSHOT = 'raw/catalog_snapshot.json'
PROPOSAL_SIDECAR = 'raw/COLLECTION-SIDECAR.json'
PROPOSAL_MAJOR_SOURCE = 'COLLECTION-SIDECAR.json#/server/server_version_num'
PROPOSAL_LINE = ('Assure drafted a declaration from your database: %(leaves)d leaves proposed, '
                 '%(confirm)d to confirm — commit it as .assure/declaration.json (with a connection; '
                 'raw/declaration.json in an artefacts directory) and run postgresql-declared-model '
                 'to decide %(rows)d rows that need intent.')
PROPOSAL_FILES_LINE = ('The draft is %(proposal)s (commit its `declaration` object after you confirm each key its '
                       '`confirm` list names), with %(draft)s beside it. A proposal changes no reading.')
# Issue #2934: once Assure's pull request is open; the observed run reads the merged file (issue #2928 declared_reading)
PROPOSED_LINE = ('Assure drafted a declaration from your database: %(leaves)d leaves proposed, %(confirm)d to confirm '
                 '— merge Assure\'s proposal pull request; the next check then also reads postgresql-declared-model '
                 'beside this reading, to decide %(rows)d rows that need intent.')
PROPOSAL_NO_READING = ' A proposal changes no reading.'    # PROPOSAL_FILES_LINE's end; issue #2934: dropped once
# the pull request exists
PROPOSAL_UNCHANGED = ' The verdict, its file and the exit never change; the pull request adds no output.'
# Issue #2934: the observed profile's pull request body leads with what merging it decides, never "bounded by"
OBSERVED_LEAD = ('Assure drafted `%(rel)s` from %(source)s. Merging it commits the declaration; the next check then '
                 'also reads `postgresql-declared-model` beside this reading, to decide the %(rows)d rows that need '
                 'intent.')
# A committed declaration is the customer's (outside beta report fb-20261018-9bc45347fb999865): the observed run proposes
# only the fields the committed file lacks, as additions, and lists every committed value that differs from this run's
# reading under "Fields to confirm" by field and place, never by value, kept as written. A drafted default (source
# `default:`) is not a reading.
ADDITIONS_LEAD = ('Assure adds the fields it read from %(source)s that your committed `%(rel)s` does not have yet; every '
                  'value you committed is kept as written. Merging it commits the additions; the next check then also '
                  'reads `postgresql-declared-model` beside this reading, to decide the %(rows)d rows that need intent.')
KEPT_HEAD = ('Fields to confirm: your committed `%s` is kept as written. This run read a different value for %d '
             'field(s); Assure keeps yours. Change a field only if this run read it right.')
KEPT_SCALAR_CAP = 64
# issue #2892: action.yml's upload-artifact step ships the draft under this name; the section links the run's artifacts
REQUIREMENTS_DRAFT_ARTIFACT = 'assure-requirements-draft'
PROPOSAL_ARTIFACT_LINE = 'This run uploads %(draft)s as its %(artifact)s artifact: <%(url)s>.'
# issue #3267: the top action of a run that drafted requirements names the draft, not a file to write from nothing
DRAFTED_TOP_ACTION = ("review the drafted requirements in Assure's proposal pull request (or the %s artifact)"
                      % REQUIREMENTS_DRAFT_ARTIFACT)
_NEEDS_INTENT_TOP = ' — top action: ' + render.CLASS_ACTIONS['needs_intent']
_RUN_SERVER = re.compile(r'https?://[A-Za-z0-9.-]{1,253}(?::[0-9]{1,5})?')
_RUN_REPOSITORY = re.compile(r'[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}')
_RUN_ID = re.compile(r'[0-9]{1,20}')
_CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')
_FAIL_ON_SHAPE = re.compile(r'[A-Za-z0-9_, -]{0,100}')     # serve-016: '-' for unresolved-security
_OUTCOME_SHAPE = re.compile(r'[a-z_]{1,40}')
_FROZEN = object()
# The variables a child process of the Action may still see (ACTION-06): no input, key, connection or runner token.
KEEP_ENV = ('PATH', 'LANG', 'LC_ALL', 'LC_CTYPE', 'TMPDIR', 'TZ', 'SYSTEMROOT', 'HTTPS_PROXY', 'https_proxy',
            'NO_PROXY', 'no_proxy', 'SSL_CERT_FILE', 'SSL_CERT_DIR')



def subset_line(subset, tier):
    """The plan's app subset (the Director, 19 Oct 2026): what was collected, of how much, and what the plan reads."""
    mib = bundle.MIB
    tier = tier if tier in bundle.PLAN_INPUT_BYTES else 'free'
    s = 'Collected your app (%.1f MiB of %.1f MiB). Your %s plan reads up to %d MiB' % (
        subset['sent_bytes'] / mib, subset['whole_bytes'] / mib, bundle.PLAN_NAMES[tier],
        bundle.plan_input_bytes(tier) // mib)
    nxt = bundle.plan_next(tier)
    if nxt is not None:
        return s + '; %s reads your whole repository up to %d MiB.' % (bundle.PLAN_NAMES[nxt],
                                                                      bundle.plan_input_bytes(nxt) // mib)
    if tier not in bundle.PLAN_TOP:
        return s + '; beyond %d MiB, talk to us about Enterprise.' % (bundle.plan_input_bytes(tier) // mib)
    return s + '.'


def with_lead(body, line):
    """A PR comment `body` (the marker line first) with `line` as its first paragraph; `body` itself without one."""
    if not line:
        return body
    marker, sep, rest = body.partition('\n')
    if not sep:
        return body
    if rest.startswith(render.CREDIT_HEADERS):            # issue #6045: the credit header stays first
        head, _, rest = rest.partition('\n\n')
        return '%s\n%s\n\n%s\n\n%s' % (marker, head, line, rest)
    return '%s\n%s\n\n%s' % (marker, line, rest)


def with_plan_line(refusal, plan):
    """The per-plan input limits (the Director, 19 Oct 2026): an `oversize_input` on the whole upload (`measure:
    total`) that the server did not already word for the plan carries the plan's sentence (`bundle.plan_sentence`):
    the plan and its limit, app_roots (not for a declared factory, `factory` in the detail, issue #4748), and the plan
    that reads more. Anything else, or no published plan, unchanged."""
    if (refusal.outcome != 'oversize_input' or refusal.detail.get('measure') != 'total' or 'plan' in refusal.detail
            or not isinstance(plan, dict) or not isinstance(plan.get('tier'), str)):
        return refusal
    sentence = bundle.plan_sentence(plan['tier'], declaration_draft.CHECKOUT_PATH)
    if refusal.detail.get('factory'):
        # issue #4748: app_roots narrows nothing for a declared factory (`repository_manifest.bound_of`)
        sentence = sentence.replace(': ' + bundle.APP_ROOTS_STEP % declaration_draft.CHECKOUT_PATH, '', 1)
    return Refusal(refusal.outcome, '%s; %s' % (refusal.reason, sentence), **dict(refusal.detail, plan=plan['tier']))

def _cmd_data(value, cap=300):
    s = '' if value is None else str(value)
    s = s if cap is None or len(s) <= cap else s[:cap - 1] + '…'
    return s.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def _cmd_prop(value):
    return _cmd_data(value).replace(':', '%3A').replace(',', '%2C')


def _notice_line(ignored, profile):
    """NOTICE_LINE for the names the profile does not read: the first MAX_NOTICE_NAMES, then ` and N more`."""
    names = ignored[:MAX_NOTICE_NAMES]
    more = len(ignored) - len(names)
    line = NOTICE_LINE % {'count': len(ignored), 'profile': profile,
                          'names': ', '.join(names) + ((' and %d more' % more) if more else '')}
    head, sep, data = line.partition('title=Assure::')       # the data part escaped and capped as one, as before
    return head + sep + _cmd_data(data)


def _mask(value):
    """One `::add-mask::` line; the value is escaped as workflow-command data, never truncated."""
    return '::add-mask::' + str(value).replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def scrub_process_env(environ):
    """Cut `environ` (os.environ when run as a script) to KEEP_ENV, so no child inherits a secret."""
    for k in list(environ):
        if k not in KEEP_ENV:
            del environ[k]


# issue #1953: the inputs a command-line flag may set (`--fail-on` is INPUT_FAIL_ON; `--out` is `--output`). A secret
# on a command line is visible to every process on the host, so the three secret inputs are read from the environment only.
FLAG_INPUTS = ('MODE', 'API_URL', 'PROFILE', 'ARTEFACTS', 'DECLARATION', 'COLLECTION_ROLE', 'COLLECTION_PRIVILEGES',
               'DATA_DIR', 'CONFIG_DIRS', 'FAIL_ON', 'ALLOW_PARTIAL', 'SCOPE', 'SCOPE_BINDING', 'ACCEPTED_SCOPE_REF',
               'REPORT', 'FEEDBACK', 'ALLOW_OVERAGE', 'REQUIREMENTS', 'FORMALISE', 'COMPILE_REQUIREMENTS', 'FRESH_CHECK', 'OUTPUT', 'SEND_PQC_FILES', 'PQC_FLOOR')
SECRET_INPUTS = ('API_KEY', 'CONNECTION', 'IDENTITY_KEY')


def argv_inputs(argv):
    """issue #1953: `--<input> VALUE` or `--<input>=VALUE` as {INPUT_<INPUT>: VALUE}, or (inputs read so far,
    `bad_input` Refusal naming the INPUT_ form) for an unknown flag, a secret flag or a flag with no value."""
    inputs, args = {}, list(argv)
    while args:
        arg = str(args.pop(0))
        flag, eq, value = arg.partition('=')
        name = flag[2:].upper().replace('-', '_') if flag.startswith('--') else ''
        name = 'OUTPUT' if name == 'OUT' else name
        if name in SECRET_INPUTS:
            return inputs, Refusal('bad_input', '--%s is not a flag: set INPUT_%s in the environment'
                                   % (flag[2:].lower(), name))
        if name not in FLAG_INPUTS:
            shown = 'INPUT_%s' % name if name and len(name) <= 64 and name.replace('_', '').isalnum() else 'an INPUT_ name'
            return inputs, Refusal('bad_input', 'unknown flag: %s names no input (%s)'
                                   % (_cmd_data(flag[:66]) if name else 'an argument', shown))
        if not eq:
            if not args:
                return inputs, Refusal('bad_input', '%s needs a value (INPUT_%s)' % (flag, name))
            value = str(args.pop(0))
        inputs['INPUT_' + name] = value
    return inputs, None


def _plain(env, name, default=''):
    """An input as stripped text; `bad_input` when it is too long or holds a control character."""
    v = env.get(name)
    v = default if v is None else str(v)
    if len(v) > MAX_INPUT or _CONTROL.search(v):
        raise Refusal('bad_input', '%s is longer than %d characters or holds a control character'
                      % (name[len('INPUT_'):].lower().replace('_', '-'), MAX_INPUT))
    return v.strip()


def _output_path(env, cwd):
    """(text as given, absolute Path, deferred Refusal or None). A bad path falls back to the default name."""
    text = env.get('INPUT_OUTPUT')
    text = DEFAULT_OUTPUT if text is None or not str(text).strip() else str(text).strip()
    if len(text) > MAX_INPUT or _CONTROL.search(text):
        return DEFAULT_OUTPUT, Path(cwd) / DEFAULT_OUTPUT, Refusal('bad_input', 'output is too long or holds a '
                                                                   'control character')
    p = Path(text)
    return text, (p if p.is_absolute() else Path(cwd) / p), None


def _write_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name('.%s.%s.tmp' % (path.name, secrets.token_hex(4)))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o644)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)
    os.replace(tmp, path)


def _append(path_text, text):
    if path_text:
        with open(path_text, 'a', encoding='utf-8') as fh:
            fh.write(text)


NO_RAW_REASON = 'no raw/ directory under the artefacts path'


def _with_layout(e, allow, art):
    """Issue #274: the no-raw/ refusal carries what the renderer needs to name the expected layout per profile: the
    profile id, the listing's required raw/ paths, and whether manifest.json sits where raw/ was looked for (an endpoint
    manifest given with the wrong profile, or with a scope-binding file). The reason text is unchanged."""
    if e.outcome != 'bad_input' or e.reason != NO_RAW_REASON:
        return e
    try:
        manifest = stat.S_ISREG(os.lstat(Path(art) / 'manifest.json').st_mode)
    except OSError:
        manifest = False
    return Refusal(e.outcome, e.reason, profile=allow.id, layout=[r.path for r in allow.required], manifest=manifest,
                   **e.detail)


def failure_envelope(check_id, refusal, charged=False):
    """The failure envelope (`assure.serve.failure/v1`), the same object `serve.envelope.failure` builds. Its `charged`
    (issue #1103) is the one the server's failure envelope stated, else `charged`: False when nothing reached the
    server, None when a check did and the Action could not read its charge. Issue #4577: `upgrade` when the server's
    failure envelope carried one (`refusal.upgrade`, client `_typed`)."""
    doc = {'schema': FAILURE_SCHEMA, 'check_id': check_id}
    doc.update(refusal.to_dict())
    stated = doc['detail'].pop('server_charged', None)
    doc['charged'] = stated if isinstance(stated, bool) else charged
    upgrade = getattr(refusal, 'upgrade', None)
    if isinstance(upgrade, dict):    # issue #4577: the server's `upgrade` on a spent free balance's refusal, kept as sent
        doc['upgrade'] = dict(upgrade)
    return doc


def check_verdict(v):
    """The shape the Action renders, checked before anything is written (TC-3): a verdict envelope whose policy exit
    is an int in 0..125 and whose outcome is a short word; `counts` an object of status -> int; `rows` a list of
    objects; `vocabulary` an object whose `precedence` is a list of strings; `policy.fail_on` and `scope_notes` lists.
    Anything else is `api_error`."""
    def bad(what):
        return Refusal('api_error', 'the verdict from the API is malformed: %s' % what)
    if not isinstance(v, dict) or v.get('schema') != VERDICT_SCHEMA:
        raise bad('it is not a verdict envelope')
    if is_development(v):                              # serve-105: never rendered as a served verdict
        raise bad('it is a development verdict, which the API never serves')
    policy = v.get('policy')
    code = policy.get('exit') if isinstance(policy, dict) else None
    if type(code) is not int or not 0 <= code <= 125 or not isinstance(v.get('outcome'), str) \
            or not _OUTCOME_SHAPE.fullmatch(v['outcome']):
        raise Refusal('api_error', 'the verdict from the API carries no policy exit or outcome')
    if not isinstance(policy.get('fail_on', []), list):
        raise bad('policy.fail_on is not a list')
    counts = v.get('counts', {})
    if not isinstance(counts, dict) or not all(isinstance(k, str) and type(n) is int and n >= 0
                                               for k, n in counts.items()):
        raise bad('counts is not an object of status to count')
    rows = v.get('rows', [])
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise bad('rows is not a list of objects')
    vocab = v.get('vocabulary', {})
    if not isinstance(vocab, dict):
        raise bad('vocabulary is not an object')
    prec = vocab.get('precedence', [])
    if not isinstance(prec, list) or not all(isinstance(s, str) for s in prec):
        raise bad('vocabulary.precedence is not a list of words')
    if not isinstance(v.get('scope_notes', []), list):
        raise bad('scope_notes is not a list')
    return v


class _Scrub:
    """Removes every secret (the API key, the connection's secrets) from text the Action writes about a failure."""

    def __init__(self, values=()):
        self.values = []
        self.add(values)

    def add(self, values):
        self.values = sorted(set(self.values) | {v for v in values if v and len(v) >= 4}, key=len, reverse=True)

    def __call__(self, text):
        s = str(text)
        for v in self.values:
            s = s.replace(v, '***')
        return s

    def deep(self, value):
        """`value` (JSON) with every string in it scrubbed, keys too."""
        if isinstance(value, str):
            return self(value)
        if isinstance(value, list):
            return [self.deep(v) for v in value]
        if isinstance(value, dict):
            return {self(k): self.deep(v) for k, v in value.items()}
        return value

    def refusal(self, e):
        detail = {k: (self(v) if isinstance(v, str) and k != 'answered' else v) for k, v in e.detail.items()}
        if isinstance(detail.get('faults'), list):    # a declaration refusal's rows: each string scrubbed too
            detail['faults'] = [{k: (self(v) if isinstance(v, str) else v) for k, v in f.items()}
                                if isinstance(f, dict) else f for f in detail['faults']]
        for k in ('received', 'suggested_app_roots'):    # issue #3925 round 2: app_roots as declared, and suggested
            if k in detail:
                detail[k] = self.deep(detail[k])
        out = Refusal(e.outcome, self(e.reason), **detail)
        upgrade = getattr(e, 'upgrade', None)          # issue #4577: the server's upgrade line (client `_typed`)
        if isinstance(upgrade, dict):
            out.upgrade = {k: self(v) for k, v in upgrade.items() if isinstance(v, str)}
        return out


def load_collect():
    """`action.collect`, for a connection (it bounds the collected files with `serve.bundle`, as the server does)."""
    from action import collect
    return collect


def _mode(env):
    m = _plain(env, 'INPUT_MODE').lower() or 'api'
    if m not in MODES:
        raise Refusal('bad_input', 'mode must be api, lint, local or feedback')
    return m


def engine_python_reason(version=None, executable=None):
    """Issue #6818: the named refusal for local mode on an interpreter other than CPython 3.14."""
    v = sys.version_info if version is None else version
    return ENGINE_PYTHON_REASON % ('%d.%d.%d' % tuple(v[:3]), executable or sys.executable or 'unknown')


def engine_rerun(env, argv, version=None, which=shutil.which):
    """Issue #6818: the argv that re-runs this entry when the run is `mode: local` on another Python: on the interpreter
    action.yml provisioned (ASSURE_ENGINE_PYTHON), else on the PATH's python3.14; or None (another mode, already 3.14,
    already re-run once, or neither interpreter there: `main` then refuses by name)."""
    v = sys.version_info if version is None else version
    if tuple(v[:2]) == ENGINE_PYTHON or env.get(ENGINE_PYTHON_SEEN):
        return None
    flags, _ = argv_inputs(argv)
    if str({**env, **flags}.get('INPUT_MODE') or '').strip().lower() != 'local':
        return None
    provisioned = str(env.get(ENGINE_PYTHON_PATH) or '').strip()
    found = which(provisioned) if provisioned else None
    found = found or which(ENGINE_PYTHON_NAME, path=env.get('PATH') or os.defpath)
    return None if not found else [found, '-I', '-B', os.path.abspath(__file__), *argv]


def _json_input(env, name, kind, field, cwd):
    """serve-006 gap 1: the JSON value of the file an input names (relative to the working directory, a regular file of
    at most 64 KiB, never a link), or None when the input is unset. `bad_input` with the malformation `kind`
    otherwise; the file's text is never shown."""
    text = _plain(env, name)
    if not text:
        return None
    shown = name[len('INPUT_'):].lower().replace('_', '-')
    p = Path(text) if Path(text).is_absolute() else Path(cwd or os.getcwd()) / text
    try:
        data = bundle._read_capped(p, MAX_SCOPE_FILE)
        return bundle.parse_json(data)
    except (OSError, Refusal):
        raise Refusal('bad_input', '%s must name a readable JSON file of at most %d bytes' % (shown, MAX_SCOPE_FILE),
                      malformation=malformation(kind, field=field)) from None


REQUIREMENTS_FILE = 'requirements.md'
MAX_EVENT_BYTES = 16 * 2 ** 20
NONE_SENTINEL = 'none'        # REFUTATION-034-R2 N5: `requirements: none` sends no requirements text and prints no notice;
# compared exact-case (serve-025): `NONE` is a file name
_SILENCE = 'to keep it and silence this notice, set requirements to none.'
# REFUTATION-034-R2 N5: why a repository-root requirements.md was not sent, and the one way to send it (serve-025:
# one instruction for each case, then the way to silence the notice)
SKIPPED_HOW = {
    'link': ('it is a symbolic link', 'To send it, name the file it points to in the requirements input; '),
    'irregular': ('it is not a regular file', 'To send it, name a regular file in the requirements input; '),
    'unreadable': ('it could not be read', 'To send it, make it readable; '),
    'size': ('it is larger than %d bytes' % bundle.MAX_REQUIREMENTS_BYTES, 'To send it, shorten it to within the '
             'bounds; '),
    'encoding': ('it is not UTF-8 text', 'To send it, save it as UTF-8; '),
    'bounds': (None, 'To send it, shorten it to within the bounds; '),
}
# Issue #4395: on python-auth's checkout run, a `requirements` input naming the repository-root requirements.md that is
# not there yet sends no text and says so; the run goes on and drafts, and for a Flask repository (issue #5074: the
# starter is drafted on declaration_draft.STACK only) Assure's pull request proposes a starter.
NOT_YET_NOTICE = ('requirements.md is not in the repository yet, so this check sent no requirements. When Assure drafts '
                  'the declaration for a Flask repository, its pull request also proposes a starter requirements.md; once '
                  'it is merged, every check reads it.')
LOCAL_REQUIREMENTS_NOTICE = ('requirements are read in api mode only: local mode did not read or send requirements.md')


def skipped_notice(kind, why=None):
    """The one notice for a repository-root requirements.md that was not sent (SKIPPED_HOW)."""
    words, how = SKIPPED_HOW[kind]
    return 'requirements.md at the repository root was not sent (%s). %s%s' % (why or words, how, _SILENCE)


def _read_requirements(path):
    """The text of a requirements file, or Refusal('bad_input') naming why it cannot be sent, with `detail.kind` one
    of SKIPPED_HOW's keys (a link, not a regular file, unreadable, larger than the bound, not UTF-8, beyond the line
    bounds). Its content is never quoted."""
    def bad(why, kind):
        return Refusal('bad_input', 'requirements %s' % why, kind=kind,
                       malformation=malformation('requirements', field='requirements'))
    if os.path.islink(path):
        raise bad('is a symbolic link; name the file it points to', 'link')
    try:
        data = bundle._read_capped(path, bundle.MAX_REQUIREMENTS_BYTES)
    except Refusal as e:
        if e.outcome == 'oversize_input':           # REFUTATION-034-R2 N4: a directory or FIFO is not "too large"
            raise bad('is larger than %d bytes' % bundle.MAX_REQUIREMENTS_BYTES, 'size') from None
        raise bad('is not a regular file', 'irregular') from None
    except OSError:
        if os.path.exists(path) and not os.path.isfile(path):
            raise bad('is not a regular file', 'irregular') from None
        raise bad('must name a readable file', 'unreadable') from None
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise bad('is not UTF-8 text', 'encoding') from None
    try:
        return bundle.check_requirements(text)
    except Refusal as e:
        e.detail['kind'] = 'bounds'
        raise


def _head_commit(env):
    """REFUTATION-034 D2: the commit a check is about. On a pull_request event GITHUB_SHA is the synthetic merge
    commit, so the event's `pull_request.head.sha` (GITHUB_EVENT_PATH, bounded) is sent when it is a commit id; any
    other event, or an event file that cannot be read, sends GITHUB_SHA."""
    sha = str(env.get('GITHUB_SHA') or '').strip()
    path = str(env.get('GITHUB_EVENT_PATH') or '').strip()
    if path:
        try:
            doc = bundle.parse_json(bundle._read_capped(Path(path), MAX_EVENT_BYTES),
                                    bundle.Limits(body_bytes=MAX_EVENT_BYTES, json_depth=128))
            head = ((doc.get('pull_request') or {}).get('head') or {}).get('sha') if isinstance(doc, dict) else None
        except (OSError, Refusal, AttributeError):
            head = None
        if bundle.commit_ok(head):
            return head
    return sha


def _release_tag(env):
    """Issue #3850: the release tag the workflow run is on, or None. On a `release` event it is the event file's
    (GITHUB_EVENT_PATH, bounded as `_head_commit` reads it) `release.tag_name` when the event's action is `published`
    or `released`; on a `push` of a tag it is GITHUB_REF after `refs/tags/`. Either must be 1 to 255 printable
    characters (the API's bound); any other event, an unreadable event file or a name beyond it is None."""
    def fit(tag):
        return tag if isinstance(tag, str) and 0 < len(tag) <= 255 and tag.isprintable() else None
    event = str(env.get('GITHUB_EVENT_NAME') or '').strip()
    if event == 'push':
        ref = str(env.get('GITHUB_REF') or '').strip()
        return fit(ref[len('refs/tags/'):]) if ref.startswith('refs/tags/') else None
    if event != 'release':
        return None
    path = str(env.get('GITHUB_EVENT_PATH') or '').strip()
    if not path:
        return None
    try:
        doc = bundle.parse_json(bundle._read_capped(Path(path), MAX_EVENT_BYTES),
                                bundle.Limits(body_bytes=MAX_EVENT_BYTES, json_depth=128))
        if not isinstance(doc, dict) or doc.get('action') not in ('published', 'released'):
            return None
        return fit((doc.get('release') or {}).get('tag_name'))
    except (OSError, Refusal, AttributeError):
        return None


PR_EVENTS = ('pull_request',)              # the event the docs name for the comment
CHECK_RUN_EVENTS = ('push', 'check_suite', 'pull_request')
CHECK_RUN_NAME = 'OpenPremise Assure'
STICKY_SUMMARY_MARKER = '<!-- openpremise-assure-summary -->'
_ZERO_SHA = '0' * 40
_SHA40 = re.compile(r'^[0-9a-f]{40}$')
LINT_RED_EVENTS = ('pull_request', 'pull_request_target')
PR_COMMENT_NOTICE = ('the pull request comment was not posted: GitHub answered 403. To have it posted, add '
                     '`pull-requests: write` under the job\'s `permissions:` (keep `contents: read` beside it)')
PR_COMMENT_PAGES = 10                       # 100 comments a page: the marker is looked for in the first 1000


def _pull_number(env):
    """The pull request number from the event file (GITHUB_EVENT_PATH, bounded), or None."""
    path = str(env.get('GITHUB_EVENT_PATH') or '').strip()
    if not path:
        return None
    try:
        doc = bundle.parse_json(bundle._read_capped(Path(path), MAX_EVENT_BYTES),
                                bundle.Limits(body_bytes=MAX_EVENT_BYTES, json_depth=128))
        n = ((doc.get('pull_request') or {}).get('number') or doc.get('number')) if isinstance(doc, dict) else None
    except (OSError, Refusal, AttributeError):
        return None
    return n if type(n) is int and n > 0 else None


# F10 (#4994): the workflow file Assure's setup adds; a pull request whose base branch lacks it is the setup run
SETUP_WORKFLOW = '.github/workflows/assure.yml'


def setup_run(env, cwd):
    """F10: True when this pull request is Assure's setup run: its base branch's tree has no SETUP_WORKFLOW, so the
    pull request adds Assure's own workflow. False on any other run, and when the base cannot be read."""
    if not declaration_draft.is_pull_request(env):
        return False
    top = declaration_draft.toplevel(Path(env.get('GITHUB_WORKSPACE') or cwd), env)
    return top is not None and declaration_draft.base_has(top, SETUP_WORKFLOW, env) is False


def _pr_comment_marker(env, verdict):
    """#2566: stable ownership per profile/job, including refused and lint runs.

    Hash the tuple as data so neither field can become comment markup. A caller
    without job context retains a stable profile-only owner. Run/check/commit ids
    are deliberately absent so reruns update the same comment.
    """
    profile = verdict.get('profile') if isinstance(verdict, dict) else None
    if not isinstance(profile, str) or not profile.strip():
        profile = str(env.get('INPUT_PROFILE') or '').strip() or DEFAULT_PROFILE
    return render.pr_comment_owner(profile, env.get('GITHUB_JOB'))


def _with_owner(body, owner):
    """`body` (render.PR_COMMENT_MARKER its first line, unchanged) with `owner` on its own line just above the
    footer's `---` rule (the last such line), else just below the marker line (a body with no footer, a lint run's).
    Line 1, the header and opening lines (#6045, readable-report-001, #5083) and the footer from its rule to the
    final link (#3100, #4578, #6197, #6332) keep main's bytes. An HTML comment line renders as nothing, and before
    the rule it ends its own HTML block, so the rule stays a rule."""
    return render.pr_with_owner(body, owner)


def _owns(text, owner):
    """True when a comment body `text` is an Assure comment (render.PR_COMMENT_MARKER its first line) carrying
    exactly the line `owner`; a lookalike line, or the owner without the marker, is not this job's comment."""
    head, sep, rest = text.partition('\n')
    return head == render.PR_COMMENT_MARKER and bool(sep) and owner in rest.split('\n')


_OWNER_LINE = render.PR_COMMENT_OWNER_LINE


def _unowned_legacy(text):
    """True for an Assure comment no job owns (#5702): render.PR_COMMENT_MARKER its first line and no `_pr_comment_marker`
    owner line of any job in it, as an Action before #2566 wrote it. A comment another job owns carries its own owner
    line and is never this, so one job never supersedes another job's current reading."""
    head, sep, rest = text.partition('\n')
    return head == render.PR_COMMENT_MARKER and bool(sep) and not any(_OWNER_LINE.fullmatch(line)
                                                                         for line in rest.split('\n'))


def _superseded_pr_comment(body):
    """Keep the exact old reading as history, independently of the current job."""
    return ('<!-- assure:pr-comment:legacy-superseded -->\n'
            '**Superseded Assure reading.** Read the current Assure comments and workflow job summaries for this '
            'pull request.\n\n<details><summary>Historical Assure reading</summary>\n\n'
            + body + '\n</details>\n')


SHADOW_BILLING_URL = 'https://openpremise.com/billing'
shadow_inline_files = client_mod.shadow_inline_files
shadow_request_mode = client_mod.shadow_request_mode


def _suggestion_charge(doc):
    value = doc.get('charged_usd')
    return value if type(value) in (int, float) and 0 <= value < 1e12 else None


def _suggestion_cost(state):
    charge = _suggestion_charge(state)
    if charge is None:
        return 'Cost of Pro suggestions unavailable'
    if not charge:
        return ('Reused Pro suggestions at no extra cost' if state.get('cached') is True
                else 'No charge for Pro suggestions')
    # The server reports up to ten fractional digits. A small charge must never read as zero.
    if charge < 1e-10:
        return 'Pro suggestions cost less than $0.0000000001'
    amount = f'{charge:.10f}'.rstrip('0').rstrip('.')
    return 'Pro suggestions cost $' + amount


def shadow_formalisation_footer(shadow_state, requirements_file='requirements.md'):
    """Explain the status of Pro suggestions separately from the primary check."""
    if not isinstance(shadow_state, dict):
        return ''
    req_name = str(requirements_file or 'requirements.md').strip() or 'requirements.md'
    status = shadow_state.get('status')
    if status == 'ok':
        return '%s · %s' % (render.esc(req_name), _suggestion_cost(shadow_state))
    if status == 'failed':
        return 'OpenPremise Pro · Continuous formalisation ended with %s.' % shadow_state['outcome']
    if status == 'paused':
        return 'OpenPremise Pro · Continuous formalisation is paused.'
    if status == 'credit_exhausted':
        return ('OpenPremise Pro · Formalisation paused — top up prepaid credits at %s '
                'to resume automatic formalisation against %s.') % (SHADOW_BILLING_URL, req_name)
    return ''


_PR_UNCHECKED_COLLAPSE_THRESHOLD = 6
_PR_MAX_TABLE_ROWS = 30
_RULE_ID_PREFIX = re.compile(r'^([A-Za-z][A-Za-z0-9_.-]{0,24})(?:\s*\[[^\]\n]{1,40}\])?\s*:\s*(.*)$')
_SNAKE_CODE = re.compile(r'[a-z][a-z0-9_]{1,80}')


def _split_rule_id_and_text(sentence, fallback_id=None):
    """Split an optional leading rule ID (`R5:` or `B11 [auth]:`) without duplicating it."""
    text = str(sentence or '').strip()
    rid = str(fallback_id).strip() if isinstance(fallback_id, str) and fallback_id.strip() else ''
    match = _RULE_ID_PREFIX.match(text)
    if match:
        head_id, rest = match.group(1), match.group(2).strip()
        if not rid or rid == head_id:
            return head_id, rest or text
    return rid, text


def _format_rule_cell(rid, text, cap=220):
    """Render a table rule cell as `**ID** sentence`, escaped for Markdown and HTML."""
    clean_id = render.esc(rid, 32) if rid else ''
    clean_text = render.esc(text, cap) if text else ''
    if clean_id and clean_text:
        return '**%s** %s' % (clean_id, clean_text)
    if clean_id:
        return '**%s**' % clean_id
    return clean_text or 'Suggested check'


def _format_witness_value(value):
    """Extract a single-line human-readable witness string from a string or dict."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        loc = ''
        path = value.get('path') or value.get('file')
        line = value.get('line')
        if isinstance(path, str) and path.strip():
            loc = '%s:%d' % (path.strip(), line) if type(line) is int and line > 0 else path.strip()
        for key in ('summary', 'message', 'detail', 'reason', 'snippet', 'evidence', 'explanation'):
            part = value.get(key)
            if isinstance(part, str) and part.strip():
                return ('%s — %s' % (loc, part.strip())) if loc else part.strip()
        if loc:
            return loc
    return ''


def _shadow_disproven_witness(row):
    """Return an escaped concrete witness or reason for a Pro DISPROVEN row."""
    for key in ('witness', 'counterexample', 'finding', 'reading'):
        found = _format_witness_value(row.get(key))
        if found:
            return render.esc(found, 260)
    sub_witness = ''
    for sub in row.get('sub_claims') or ():
        if isinstance(sub, dict) and sub.get('status') == 'DISPROVEN':
            for key in ('witness', 'counterexample', 'reason', 'evidence', 'canonical_claim'):
                found = _format_witness_value(sub.get(key))
                if found:
                    sub_witness = found
                    break
            if sub_witness:
                break
    reason = _format_witness_value(row.get('reason'))
    if reason:
        return render.esc(reason, 260)
    if sub_witness:
        return render.esc(sub_witness, 260)
    read_as = row.get('read_as')
    if isinstance(read_as, list):
        for item in read_as:
            if isinstance(item, str) and item.strip():
                return render.esc(item.strip(), 260)
    claim = _format_witness_value(row.get('canonical_claim'))
    if claim:
        return render.esc(claim, 260)
    return 'Contradicted by checked code (see proof tree)'


def _shadow_grade(row):
    """Classify a Pro row strictly fail-closed: only oracle-verified HOLDS* rows hold."""
    if row.get('status') == 'DISPROVEN':
        return 'disproven'
    if row.get('oracle_verified') is True:
        st = row.get('status')
        if st == 'HOLDS':
            premises = row.get('premises') or row.get('named_premises')
            if (row.get('grade') == 'premised' or bool(premises)
                    or row.get('premise_grade') in ('shadow_named_premises', 'kernel_named_premises',
                                                    'source_under_named_premises')):
                return 'premised'
            return 'theorem'
        if st in ('HOLDS under named premises', 'HOLDS (proved under named premises)'):
            return 'premised'
    return 'unresolved'


def _shadow_holds_notes(row, is_premised):
    """Concise Basis / Notes cell for an oracle-verified Pro holding row."""
    if is_premised:
        raw_premises = row.get('premises') or row.get('named_premises') or ()
        premises = [p for p in raw_premises if isinstance(p, str) and p.strip()]
        if premises:
            n = len(premises)
            return 'Pro verified · %d named %s (see proof tree)' % (n, 'premise' if n == 1 else 'premises')
        scope = row.get('evidence_scope')
        if not (isinstance(scope, str) and scope.strip()):
            read_as = row.get('read_as')
            scope = next((x for x in read_as if isinstance(x, str) and x.strip()), '') if isinstance(read_as, list) else ''
        if isinstance(scope, str) and scope.strip():
            return 'Pro verified · %s' % render.esc(scope.strip(), 140)
        return 'Pro verified · named assumptions (see proof tree)'
    for key in ('evidence_scope', 'reading'):
        val = row.get(key)
        if isinstance(val, str) and val.strip():
            return 'Pro verified · %s' % render.esc(val.strip(), 140)
    return 'Pro oracle-verified'


def _shadow_unresolved_reason(row):
    """Short human-readable escaped reason for an unresolved Pro row, or empty string."""
    reason = row.get('reason')
    if isinstance(reason, str) and reason.strip():
        clean = reason.strip()
        if _SNAKE_CODE.fullmatch(clean):
            clean = render.label(clean)
        return render.esc(clean, 120)
    return ''


def _goal_matches_shadow(goal, row):
    """Match a core goal to a Pro row for deduplication without relaxing strict `_same_requirement`."""
    if _same_requirement(goal, row):
        return True
    g_line, r_line = goal.get('line'), row.get('requirement_line')
    if type(g_line) is int and g_line > 0 and type(r_line) is int and r_line > 0 and g_line != r_line:
        return False
    g_text = str(goal.get('sentence') or '').strip()
    r_text = str(row.get('sentence') or '').strip()
    if not g_text or not r_text:
        return False
    if r_text == g_text:
        return True
    rid = goal.get('id')
    if isinstance(rid, str) and rid.strip():
        rid_clean = rid.strip()
        if r_text == f'{rid_clean}: {g_text}':
            return True
        tag = goal.get('tag')
        if isinstance(tag, dict) and isinstance(tag.get('profile'), str) and r_text == f"{rid_clean} [{tag['profile']}]: {g_text}":
            return True
        r_id, r_body = _split_rule_id_and_text(r_text, row.get('id'))
        if r_id == rid_clean and r_body == g_text:
            return True
    return False


def _core_row_grade_and_notes(goal, rows_by_key, assumed_grades):
    """Classify a core holding goal as `theorem` or `premised` without inflating judgement or assumed checks."""
    if assumed_grades:
        labels = ', '.join(render.label(g) for g in assumed_grades)
        return 'premised', 'Direct check · %s' % render.esc(labels, 160)
    matches = goal.get('matched_obligations') or ()
    matched_rows = []
    ob_ids = []
    for m in matches:
        if not isinstance(m, dict):
            continue
        oid, mach = m.get('id'), m.get('machine')
        if isinstance(oid, str) and oid:
            ob_ids.append(oid)
        found = rows_by_key.get((oid, mach)) or rows_by_key.get((oid, None))
        if found is not None:
            matched_rows.append(found)
    is_premised = False
    for r in matched_rows:
        basis = r.get('basis')
        unproved = r.get('unproved')
        premises = r.get('premises')
        if basis == 'judgement':
            is_premised = True
            break
        if isinstance(unproved, list) and unproved:
            is_premised = True
            break
        if isinstance(premises, list) and premises:
            if any(isinstance(p, dict) and p.get('status') == 'premised' for p in premises) or basis != 'theorem':
                is_premised = True
                break
    if is_premised:
        return 'premised', 'Direct check · stated assumptions (see proof tree)'
    if len(ob_ids) == 1:
        return 'theorem', 'Direct check (`%s`)' % render.esc(ob_ids[0], 48)
    return 'theorem', 'Direct check'


def _collapsed_not_established_block(items, *, extra=0):
    """Render ALL not-established rows inside ONE single closed `<details>` block."""
    if not items and not extra:
        return []
    n = len(items)
    if n:
        summary = '%d %s not established (expand)' % (n, 'requirement' if n == 1 else 'requirements')
    else:
        summary = '%d built-in %s not established (expand)' % (extra, 'check' if extra == 1 else 'checks')
    lines = []
    left = _PR_REQUIREMENT_BYTES
    for ident, sentence, reason in items[:render.PR_MAX_PROMISES]:
        rule = _format_rule_cell(ident, sentence, cap=240)
        suffix = (' — ' + reason) if reason else ''
        line = '- ' + rule + suffix
        left -= len(line.encode()) + 1
        if left < 0:
            break
        lines.append(line)
    omitted = len(items) - len(lines)
    if omitted > 0:
        lines.append('- %d more not established (see proof tree).' % omitted)
    if extra > 0:
        if lines:
            lines.append('')
        lines.append('%d additional built-in %s unresolved (see proof tree).' % (
            extra, 'check is' if extra == 1 else 'checks are'))
    return ['<details><summary>%s</summary>' % summary, '', *lines, '', '</details>', '']


def _merge_core_and_shadow(core_disproven, core_holds, core_unresolved, shadow):
    """Merge core verdict rows and Pro shadow rows with exact deduplication and fail-closed grading."""
    disproven_items = list(core_disproven)
    holds_items = list(core_holds)
    unresolved_goals = list(core_unresolved)
    shadow_rows = []
    if isinstance(shadow, dict) and shadow.get('status') in ('ok', 'paused', 'credit_exhausted'):
        raw = shadow.get('requirements')
        if isinstance(raw, list):
            shadow_rows = [r for r in raw if isinstance(r, dict)]

    matched_unresolved_idx = set()
    unresolved_reasons = {}
    extra_unresolved = []

    for row in shadow_rows:
        grade = _shadow_grade(row)
        rid, text = _split_rule_id_and_text(row.get('sentence') or '', row.get('id'))
        rule_cell = _format_rule_cell(rid, text or 'Suggested check')

        # Strict conflict check against core direct holds (exact line + text per `_same_requirement`).
        paired_holds = any(_same_requirement(h['goal'], row) for h in core_holds if h.get('goal') is not None)
        if grade == 'disproven':
            already_core_disproven = any(
                d.get('goal') is not None and _goal_matches_shadow(d['goal'], row) for d in core_disproven)
            if already_core_disproven:
                continue
            for idx, ug in enumerate(unresolved_goals):
                if idx not in matched_unresolved_idx and ug.get('goal') is not None and _goal_matches_shadow(ug['goal'], row):
                    matched_unresolved_idx.add(idx)
                    if not rid and ug.get('id'):
                        rid = ug['id']
                        rule_cell = _format_rule_cell(rid, text or ug.get('sentence') or '')
                    break
            witness = _shadow_disproven_witness(row)
            if paired_holds:
                witness += ' · **Direct check supported this requirement**'
            disproven_items.append({
                'rule': rule_cell,
                'witness': witness + ' *(Pro)*',
                'source': 'pro',
                'paired_core_holds': paired_holds,
            })
            continue

        if grade in ('theorem', 'premised'):
            if any(h.get('goal') is not None and _goal_matches_shadow(h['goal'], row) for h in core_holds):
                continue
            if any(d.get('goal') is not None and _goal_matches_shadow(d['goal'], row) for d in core_disproven):
                continue
            for idx, ug in enumerate(unresolved_goals):
                if idx not in matched_unresolved_idx and ug.get('goal') is not None and _goal_matches_shadow(ug['goal'], row):
                    matched_unresolved_idx.add(idx)
                    if not rid and ug.get('id'):
                        rid = ug['id']
                        rule_cell = _format_rule_cell(rid, text or ug.get('sentence') or '')
                    break
            holds_items.append({
                'rule': rule_cell,
                'grade': grade,
                'notes': _shadow_holds_notes(row, grade == 'premised'),
                'source': 'pro',
                'goal': None,
            })
            continue

        # Unresolved Pro row: never duplicate a requirement already decided or already listed by core.
        if any(h.get('goal') is not None and _goal_matches_shadow(h['goal'], row) for h in core_holds):
            continue
        if any(d.get('goal') is not None and _goal_matches_shadow(d['goal'], row) for d in core_disproven):
            continue
        matched_u = None
        for idx, ug in enumerate(unresolved_goals):
            if ug.get('goal') is not None and _goal_matches_shadow(ug['goal'], row):
                matched_u = idx
                break
        if matched_u is not None:
            reason = _shadow_unresolved_reason(row)
            if reason and matched_u not in unresolved_reasons:
                unresolved_reasons[matched_u] = reason
            continue
        extra_unresolved.append((rid, text or 'Suggested interpretation not established', _shadow_unresolved_reason(row)))

    unresolved_items = []
    for idx, ug in enumerate(unresolved_goals):
        if idx in matched_unresolved_idx:
            continue
        reason = unresolved_reasons.get(idx) or ug.get('reason') or ''
        unresolved_items.append((ug.get('id') or '', ug.get('sentence') or '', reason))
    unresolved_items.extend(extra_unresolved)
    return disproven_items, holds_items, unresolved_items


def _render_unified_pr_comment(disproven_items, holds_items, unresolved_items, *, tree_url=None, artifacts=None,
                               shadow=None, plan=(), extra=0, req_label=None, engine_line=None, notices=(),
                               extra_footer=()):
    """Render the unified GitHub PR comment: honest 1-line summary, Disproven first, Holds second, collapsed unresolved."""
    n_disproven = len(disproven_items)
    n_theorem = sum(1 for item in holds_items if item['grade'] == 'theorem')
    n_premised = sum(1 for item in holds_items if item['grade'] == 'premised')
    n_holds = len(holds_items)
    n_overlap = sum(1 for item in disproven_items if item.get('paired_core_holds'))
    n_decided = n_disproven + n_holds - n_overlap
    n_unresolved = len(unresolved_items)
    n_total = n_decided + n_unresolved
    hold_phrase = '1 holds' if n_holds == 1 else '%d hold' % n_holds

    if n_disproven:
        head_parts = ['%d disproven' % n_disproven]
        if n_holds:
            head_parts.append(hold_phrase)
        if n_unresolved:
            head_parts.append('%d not established' % n_unresolved)
        headline = '## Assure · ' + ' · '.join(head_parts)
    elif n_holds and n_unresolved:
        headline = '## Assure · %s · %d not established' % (hold_phrase, n_unresolved)
    elif n_holds:
        headline = '## Assure · %s' % (
            '1 requirement holds' if n_holds == 1 else 'All %d requirements hold' % n_holds)
    else:
        headline = '## Assure · 0 of %d %s decided' % (
            n_total, 'requirement' if n_total == 1 else 'requirements')

    decided_lead = '**%d of %d %s decided**' % (
        n_decided, n_total, 'requirement' if n_total == 1 else 'requirements')
    if req_label:
        decided_lead += ' (`%s`)' % render.esc(req_label, 120)
    summary_parts = [decided_lead]
    if n_disproven:
        summary_parts.append('**%d disproven**' % n_disproven)
    if n_holds:
        if n_theorem and n_premised:
            breakdown = ' (%d theorem, %d premised)' % (n_theorem, n_premised)
        elif n_theorem:
            breakdown = ' (%d theorem)' % n_theorem
        else:
            breakdown = ' (%d premised)' % n_premised
        summary_parts.append('**%s**%s' % (hold_phrase, breakdown))
    if n_unresolved:
        summary_parts.append('%d not established' % n_unresolved)
    if tree_url:
        summary_parts.append('[Proof tree →](%s)' % tree_url)
    shadow_status = shadow.get('status') if isinstance(shadow, dict) else None
    if shadow_status == 'ok':
        summary_parts.append(_suggestion_cost(shadow))
    elif shadow_status in ('paused', 'credit_exhausted'):
        summary_parts.append('Partial Pro results (paused)')

    out = [render.PR_COMMENT_MARKER, headline, '', ' · '.join(summary_parts), '']
    for note in notices:
        if note:
            out += [note, '']

    if disproven_items:
        out += ['### Disproven (%d)' % n_disproven, '']
        if any(item.get('source') == 'pro' for item in disproven_items):
            out += ['Pro checks test suggested interpretations separately from direct checks. '
                    'Verify each finding against your intent before changing code.', '']
        out += ['| Rule | Finding / Witness |', '| --- | --- |']
        for item in disproven_items[:_PR_MAX_TABLE_ROWS]:
            out.append('| %s | %s |' % (item['rule'], item['witness']))
        if len(disproven_items) > _PR_MAX_TABLE_ROWS:
            out += ['', '*%d more disproven findings in the proof tree.*' % (len(disproven_items) - _PR_MAX_TABLE_ROWS)]
        out.append('')

    if holds_items:
        ordered_holds = ([item for item in holds_items if item['grade'] == 'theorem']
                         + [item for item in holds_items if item['grade'] == 'premised'])
        out += ['### Holds (%d)' % n_holds, '', '| Rule | Verification | Basis / Notes |', '| --- | --- | --- |']
        for item in ordered_holds[:_PR_MAX_TABLE_ROWS]:
            grade_label = 'Theorem' if item['grade'] == 'theorem' else 'Premised (named assumptions)'
            out.append('| %s | %s | %s |' % (item['rule'], grade_label, item['notes']))
        if len(ordered_holds) > _PR_MAX_TABLE_ROWS:
            out += ['', '*%d more holding requirements in the proof tree.*' % (len(ordered_holds) - _PR_MAX_TABLE_ROWS)]
        out.append('')

    out += _collapsed_not_established_block(unresolved_items, extra=extra)

    links = []
    if tree_url:
        links.append('[Proof tree](%s)' % tree_url)
    if artifacts:
        links.append('[Run artifacts](%s)' % artifacts)
    if shadow_status == 'ok':
        links.append(_suggestion_cost(shadow))
    elif shadow_status in ('paused', 'credit_exhausted', 'failed'):
        foot = shadow_formalisation_footer(shadow, req_label or REQUIREMENTS_FILE)
        if foot:
            links.append(foot)

    out += ['---', '']
    if links:
        out += [' · '.join(links), '']
    if engine_line:
        out += [engine_line, '']
    for line in plan:
        if line:
            out += [line, '']
    for line in extra_footer:
        if line:
            out += [line, '']
    out += [render.PR_OPENPREMISE_FOOTER, '']
    return '\n'.join(out)


def _collapse_unchecked_wall(body, threshold=_PR_UNCHECKED_COLLAPSE_THRESHOLD):
    """Collapse large uncollapsed `### Not checked yet` / `### Not decided` walls into one closed `<details>` block."""
    pattern = re.compile(r'(?m)^### (?:Not checked yet|Not decided)\n\n((?:- [^\n]+\n(?:  [^\n]+\n)*)+)\n?')
    matches = list(pattern.finditer(body))
    if not matches:
        return body
    bullet_lines = []
    for m in matches:
        for line in m.group(1).splitlines():
            if line.startswith('- '):
                bullet_lines.append(line)
    if len(bullet_lines) < threshold:
        return body
    n = len(bullet_lines)
    summary = '%d %s not established (expand)' % (n, 'requirement' if n == 1 else 'requirements')
    clipped = []
    left = _PR_REQUIREMENT_BYTES
    for line in bullet_lines:
        left -= len(line.encode()) + 1
        if left < 0:
            break
        clipped.append(line)
    omitted = len(bullet_lines) - len(clipped)
    if omitted > 0:
        clipped.append('- %d more not established (see proof tree).' % omitted)
    replacement = '<details><summary>%s</summary>\n\n%s\n\n</details>\n\n' % (summary, '\n'.join(clipped))
    out_parts = []
    pos = 0
    for idx, m in enumerate(matches):
        out_parts.append(body[pos:m.start()])
        if idx == 0:
            out_parts.append(replacement)
        pos = m.end()
    out_parts.append(body[pos:])
    return ''.join(out_parts)


def _fix_contradictory_headline(body, shadow):
    """Never leave `Assure: no rule broken` when Pro continuous formalisation found DISPROVEN rows."""
    if not isinstance(shadow, dict) or not isinstance(shadow.get('requirements'), list):
        return body
    disproven = sum(1 for r in shadow['requirements'] if isinstance(r, dict) and r.get('status') == 'DISPROVEN')
    if not disproven:
        return body
    noun = 'requirement' if disproven == 1 else 'requirements'
    return re.sub(
        r'(?m)^## Assure: no rule broken[^\n]*$',
        '## Assure · %d Pro %s disproven (review below)' % (disproven, noun),
        body,
        count=1,
    )


def shadow_requirements_markdown(shadow_state, requirements_file='requirements.md'):
    """Render shadow requirement verdicts with Disproven/Supported first and unresolved collapsed."""
    if not isinstance(shadow_state, dict) or shadow_state.get('status') not in ('ok', 'credit_exhausted', 'paused'):
        return ''
    rows = shadow_state.get('requirements')
    if not isinstance(rows, list) or not rows:
        return ''
    req_name = str(requirements_file or 'requirements.md').strip() or 'requirements.md'
    proposed = proof_tree.proposed_results(shadow_state)
    status_ok = shadow_state['status'] == 'ok'
    title = 'Pro suggestions' if status_ok else 'Partial Pro results'
    lines = ['### %s for `%s`' % (title, render.esc(req_name)), '']
    if proposed:
        lines += [proposed[0], '', 'Each result applies to the suggested interpretation.']
        if proposed[1]:
            lines.append('Compare the interpretations in the run report before changing code.')
        lines.append('')
    contradicted, supported, unresolved = [], [], []
    for row in rows:
        if not isinstance(row, dict):
            continue
        st = (proof_tree._proposal_state(row) if status_ok or 'oracle_verified' in row else
              render.esc(str(row.get('status') or 'NOT ESTABLISHED')))
        sentence = render.esc(str(row.get('sentence') or '').strip())
        bullet = '- **%s**' % st + (' — ' + sentence if sentence else '')
        if st in ('Contradicted', 'DISPROVEN'):
            contradicted.append(bullet)
        elif st in ('Supported', 'Supported under named assumptions', 'HOLDS', 'HOLDS under named premises',
                    'HOLDS (proved under named premises)'):
            supported.append(bullet)
        else:
            unresolved.append(bullet)
    if contradicted:
        lines.extend(contradicted)
        if supported or unresolved:
            lines.append('')
    if supported:
        lines.extend(supported)
        if unresolved:
            lines.append('')
    if unresolved:
        n = len(unresolved)
        summary = '%d %s not established (expand)' % (n, 'requirement' if n == 1 else 'requirements')
        clipped = []
        left = _PR_REQUIREMENT_BYTES
        for bullet in unresolved:
            left -= len(bullet.encode()) + 1
            if left < 0:
                break
            clipped.append(bullet)
        omitted = len(unresolved) - len(clipped)
        if omitted > 0:
            clipped.append('- %d more not established (see proof tree).' % omitted)
        lines += ['<details><summary>%s</summary>' % summary, '', *clipped, '', '</details>']
    return '\n'.join(lines)


def shadow_formalisation_markdown(shadow_state, requirements_file='requirements.md'):
    """Keep the detailed suggestions together with their cost."""
    reqs_md = shadow_requirements_markdown(shadow_state, requirements_file)
    footer = shadow_formalisation_footer(shadow_state, requirements_file)
    if reqs_md and footer:
        return '\n%s\n\n%s\n' % (reqs_md, footer)
    if footer:
        return '\n%s\n' % footer
    return ''


def run_shadow_formalisation(client, check_id, requirements_text, collected_files=None, *, auto_maintain=True,
                             mode='shadow', progress=None):
    """Render the independent Pro reading without applying it to core check policy."""
    decompile = mode == 'cold-start'
    if not check_id or (not decompile and
                        (not isinstance(requirements_text, str) or not requirements_text.strip())):
        return None
    fn = getattr(client, 'shadow_formalisation', None)
    if not callable(fn):
        return None
    inline = shadow_inline_files(collected_files) if collected_files else {}
    try:
        if isinstance(client, Client) or mode != 'shadow':
            doc = fn(check_id, '' if decompile else requirements_text, files=inline or None,
                     auto_maintain=bool(auto_maintain), asynchronous=mode in ('async', 'cold-start'),
                     decompile_tests=decompile, progress=progress)
        else:
            try:
                doc = fn(check_id, requirements_text, files=inline or None, auto_maintain=bool(auto_maintain))
            except TypeError:
                doc = fn(check_id, requirements_text, files=inline or None)
    except Refusal as e:
        if e.outcome in ('credit_exhausted', 'allowance_exhausted') or e.detail.get('status') == 402:
            return {'status': 'credit_exhausted', 'outcome': e.outcome, 'formalisation_paused': True,
                    'billing_url': e.detail.get('billing_url') or SHADOW_BILLING_URL}
        if progress is not None:
            progress('Continuous formalisation ended with %s.' % e.outcome)
            return {'status': 'failed', 'outcome': e.outcome}
        return None
    except Exception:
        if progress is not None:
            progress('Continuous formalisation ended with api_error.')
            return {'status': 'failed', 'outcome': 'api_error'}
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get('requirements'), list):
        return None
    calls = doc.get('llm_calls')
    paused = doc.get('formalisation_paused') is True
    state = {
        'status': 'paused' if paused else 'ok',
        'requirements': list(doc['requirements']),
        'cached': doc.get('cached') is True,
        'charged_usd': _suggestion_charge(doc),
        'content_digest': doc.get('content_digest'),
        'source_scope': doc.get('source_scope'),
        'model': doc.get('model'),
        'llm_calls': calls if type(calls) is int and calls >= 0 else 0,
    }
    if paused:
        state['formalisation_paused'] = True
        if 'credit_exhausted' in (doc.get('reason'), doc.get('pause_reason')):
            state.update(status='credit_exhausted', outcome='credit_exhausted',
                         billing_url=doc.get('billing_url') or SHADOW_BILLING_URL)
    if doc.get('cold_start_async_available') is True:
        state['cold_start_async_available'] = True
    return state


# Keep room for the next step, plan, footer and ownership marker within a GitHub comment.
_PR_REQUIREMENT_BYTES = 60000


def _unresolved_lines(pairs, plan=()):
    lines = []
    left = _PR_REQUIREMENT_BYTES
    for ident, sentence in pairs[:render.PR_MAX_PROMISES]:
        line = '- **%s** · %s' % (render.esc(ident, 32), render.esc(sentence))
        left -= len(line.encode()) + 1
        if left < 0:
            break
        lines.append(line)
    omitted = len(pairs) - len(lines)
    if omitted:
        lines.append('- %d more unresolved.' % omitted)
    if plan:
        lines += ['', *plan]
    return ['<details><summary>Unresolved requirements (%d)</summary>' % len(pairs), '', *lines, '', '</details>', '']


def _refusal_review(doc, text, step, commit, named):
    """Keep the reason, next step and footer visible. The renderer escapes each input onto one line."""
    show_reason = not step
    if show_reason and doc.get('outcome') == 'bad_input' and doc.get('reason') == NO_CREDENTIAL_REASON:
        doc = dict(doc, reason='The workflow did not provide an API key or a GitHub identity.')
        step = ('Pass the ASSURE_API_KEY secret as api-key, or let the job sign in with GitHub '
                'by granting id-token: write alongside contents: read.')
    body = render.pr_refusal_markdown(doc, text, step or None, commit, named=named, reason=show_reason)
    lead, heading, rows = body.partition('\n### %s\n' % render.PR_PROMISES_HEADING)
    table, rule, footer = rows.rpartition('\n---\n')
    if not heading or not rule:
        return body
    count = len(render.pr_promises(text))
    if len(body.encode()) > _PR_REQUIREMENT_BYTES:
        detail = '%d requirements were left unchecked. See the requirements file for the full list.' % count
    else:
        detail = ('<details><summary>Unchecked requirements (%d)</summary>\n%s%s\n</details>'
                  % (count, heading, table))
    return lead + '\n' + detail + '\n' + rule + footer


def _timeout_review(doc, text, commit):
    """Keep the charge decision visible. Specific diagnostics still use the full refusal."""
    if (doc.get('outcome') != 'checker_timeout' or type(doc.get('charged')) is not bool or doc.get('warnings')
            or doc.get('action') not in (None, OUTCOMES['checker_timeout']['action'])
            or render.credit_header(doc) or set(doc.get('detail') or ()) - {'answered', 'check_id', 'served_from'}):
        return None
    goals = render.pr_promises(text)
    if not goals:
        return None
    charge = 'This run was charged.' if doc['charged'] else 'This run was not charged.'
    stamp = (' · `%s`' % commit[:7]) if isinstance(commit, str) and render._PR_COMMIT.fullmatch(commit) else ''
    detail = [render.esc(doc['reason'])] if doc.get('reason') else []
    return '\n'.join([render.PR_COMMENT_MARKER, '## Assure ran out of time', '',
                      'No verdict. ' + charge, '',
                      '**Next step** · Review these requirements manually. If you retry, send only the required files. '
                      'The new run may be charged.', '',
                      *_unresolved_lines(goals, detail), '---', '', '`checker_timeout`' + stamp, '',
                      render.PR_OPENPREMISE_FOOTER, ''])


def _same_requirement(goal, suggestion):
    """Pro may keep the ID and scope in the sentence. Require the same line and exact words."""
    line, text = goal.get('line'), goal.get('sentence')
    source = suggestion.get('requirement_line')
    if type(line) is not int or type(source) is not int or line <= 0 or source != line:
        return False
    if not isinstance(text, str) or not text.strip():
        return False
    sentence = suggestion.get('sentence')
    if sentence == text:
        return True
    rid, tag = goal.get('id'), goal.get('tag')
    if not isinstance(rid, str) or not rid:
        return False
    if tag is None:
        return sentence == f'{rid}: {text}'
    return (isinstance(tag, dict) and set(tag) == {'profile'} and isinstance(tag['profile'], str)
            and sentence == f"{rid} [{tag['profile']}]: {text}")


def _review_comment(verdict, tree, bases, shadow, artifacts, plan=(), *, req_label=None, allow_shadow_fallback=False):
    """Summarize clear results and located gaps. Preserve the full diagnostic for other cases."""
    if not isinstance(verdict, dict) or verdict.get('outcome') not in ('verdict', 'no_verdict'):
        return None
    goals = verdict.get('requirements') or []
    has_shadow_reqs = (isinstance(shadow, dict) and shadow.get('status') in ('ok', 'paused', 'credit_exhausted')
                       and isinstance(shadow.get('requirements'), list) and bool(shadow['requirements']))
    if not allow_shadow_fallback:
        if not goals or verdict.get('warnings') or verdict.get('formal_model') or render.pr_not_built_line(verdict):
            return None
        if tree and (tree.get('formal_model') or tree.get('assumed') or tree.get('disproven')):
            return None
    else:
        if verdict.get('outcome') != 'verdict' or not has_shadow_reqs:
            return None
        if verdict.get('formal_model') or render.pr_not_built_line(verdict) or render.pr_building(verdict):
            return None
    reading = render.pr_reading(verdict)
    if not allow_shadow_fallback:
        if any(reading.get(k) for k in ('red', 'broken', 'deviations', 'others', 'unread', 'stops', 'assumed')):
            return None
        if (render.credit_header(verdict) or render.pr_warning_lines(verdict) or render.bridge_premise_lines(verdict)
                or render.django_token_action_lines(verdict) or render.config_default_premise_lines(verdict)
                or render.vacuous_footer(verdict) or render.pr_building(verdict)):
            return None
    else:
        if any(reading.get(k) for k in ('no_reading', 'deviations', 'others', 'unread', 'stops')):
            return None
    if verdict['outcome'] == 'no_verdict':
        # A profile can name the exact line it could not interpret, even with zero usable results.
        policy = verdict.get('policy') or {}
        rows = verdict.get('rows') or []
        if (shadow or verdict.get('a0') is not None or verdict.get('why') or policy.get('reason') != 'could_not_look'
                or not rows or any(r.get('status') != 'missing_method' for r in rows)
                or any(g.get('state') != 'not_established' for g in goals)
                or (tree and tree.get('proven') != 0)):
            return None
        unread = [c for c in verdict.get('undecided_by_cause') or () if c.get('class') == render.PART_UNREAD]
        if not unread:
            return None
        step = next((c['action'] for c in unread if c.get('action')),
                    'Assure could not read part of the input. Compare this change with the requirements below.')
        out = [render.PR_COMMENT_MARKER, '## Assure could not verify this change', '',
               '**Review manually** · ' + render.esc(step), '',
               *_unresolved_lines([(g.get('id'), g.get('sentence')) for g in goals], plan)]
        if tree and render.pr_tree_line(tree, bases):
            out += ['[Proof tree](%s)' % tree['url'], '']
        return '\n'.join([*out, '---', '', render.PR_OPENPREMISE_FOOTER, ''])
    valid_tree = bool(tree and render.pr_tree_line(tree, bases))
    if not allow_shadow_fallback and (not valid_tree or reading.get('no_reading')):
        return None
    # Route every core holds check through `render.assumed_grades` so assumed grades are never shown as plain holds.
    held = [g for g in goals if isinstance(g, dict) and g.get('state') == 'holds' and not render.assumed_grades(g)]
    assumed_goals = [g for g in goals if isinstance(g, dict) and g.get('state') == 'holds' and render.assumed_grades(g)]
    pending = [g for g in goals if isinstance(g, dict) and g.get('state') == 'not_established']
    if not allow_shadow_fallback:
        if assumed_goals or len(held) + len(pending) != len(goals):
            return None
        extra = tree.get('other_checks', 0)
        if tree['total'] != len(goals) + extra or tree['proven'] != len(held):
            return None
        proposed = proof_tree.proposed_results(shadow)
        if shadow and not proposed:
            return None
    else:
        extra = tree.get('other_checks', 0) if isinstance(tree, dict) and type(tree.get('other_checks')) is int else 0
        proposed = proof_tree.proposed_results(shadow)

    judgement = any(r.get('status') == 'holds' and r.get('basis') == 'judgement'
                    for r in verdict.get('rows') or () if isinstance(r, dict))
    rows_by_key = {}
    for r in verdict.get('rows') or ():
        if isinstance(r, dict) and isinstance(r.get('id'), str):
            rows_by_key[(r['id'], r.get('machine'))] = r
            rows_by_key.setdefault((r['id'], None), r)

    goals_by_id = {g.get('id'): g for g in goals if isinstance(g, dict) and g.get('id')}
    core_disproven = []
    if allow_shadow_fallback:
        for item in reading.get('broken') or ():
            gid = item.get('requirement')
            g = goals_by_id.get(gid)
            rule = _format_rule_cell(
                gid or item.get('label') or '',
                (g.get('sentence') if g else item.get('name')) or item.get('text') or '',
            )
            parts = []
            if item.get('what'):
                parts.append(render.esc(item['what'], 180))
            if item.get('where'):
                parts.append('at `%s`' % render.esc(item['where'], 80))
            if item.get('fix'):
                parts.append('Fix: %s' % render.esc(item['fix'], 140))
            witness = ' · '.join(parts) if parts else 'Disproven by direct check (see proof tree)'
            core_disproven.append({'rule': rule, 'witness': witness, 'source': 'core', 'goal': g})

    core_holds = []
    for g in held:
        matches = g.get('matched_obligations') or ()
        key = matches[0].get('id') if len(matches) == 1 and isinstance(matches[0], dict) else None
        display = proof_tree.check_name(key, g.get('sentence'))
        grade, notes = _core_row_grade_and_notes(g, rows_by_key, ())
        if judgement and not matches:
            grade, notes = 'premised', 'Direct check · stated assumptions (see proof tree)'
        core_holds.append({
            'rule': _format_rule_cell(g.get('id') or '', display or ''),
            'grade': grade,
            'notes': notes,
            'source': 'core',
            'goal': g,
        })
    for g in assumed_goals:
        grades = render.assumed_grades(g)
        matches = g.get('matched_obligations') or ()
        key = matches[0].get('id') if len(matches) == 1 and isinstance(matches[0], dict) else None
        display = proof_tree.check_name(key, g.get('sentence'))
        grade, notes = _core_row_grade_and_notes(g, rows_by_key, grades)
        core_holds.append({
            'rule': _format_rule_cell(g.get('id') or '', display or ''),
            'grade': grade,
            'notes': notes,
            'source': 'core',
            'goal': g,
        })

    core_unresolved = []
    for g in pending:
        reason = ''
        rc = g.get('reason_class')
        if isinstance(rc, str) and rc.strip() and rc != 'line_not_matched':
            reason = render.esc(render.label(rc), 120)
        core_unresolved.append({
            'id': g.get('id') or '',
            'sentence': g.get('sentence') or '',
            'reason': reason,
            'goal': g,
        })

    disproven_items, holds_items, unresolved_items = _merge_core_and_shadow(
        core_disproven, core_holds, core_unresolved, shadow)
    notices = []
    extra_footer = []
    if allow_shadow_fallback:
        credit = render.credit_header(verdict)
        if credit:
            notices.append(credit)
        for w in render.pr_warning_lines(verdict) or ():
            if isinstance(w, str) and w.strip():
                notices.append(w.strip())
        if shadow.get('status') in ('paused', 'credit_exhausted'):
            foot = shadow_formalisation_footer(shadow, req_label or REQUIREMENTS_FILE)
            if foot:
                notices.append(foot)
        vac = render.vacuous_footer(verdict)
        if vac:
            extra_footer.append(vac)
    return _render_unified_pr_comment(
        disproven_items, holds_items, unresolved_items,
        tree_url=tree['url'] if valid_tree else None,
        artifacts=artifacts,
        shadow=shadow if (proposed or allow_shadow_fallback) else None,
        plan=plan, extra=extra, req_label=req_label,
        engine_line=render.pr_engine_line(verdict), notices=notices, extra_footer=extra_footer)


def post_pr_comment(env, verdict, github, tree=None, tree_bases=(), body=None, lead=None, setup=False, report=None,
                    verdict_file=None, plan=(), pg_starter=False, shadow=None):
    """Issue #2189: on a pull_request event, post `render.pr_comment_markdown(verdict)` as one comment on the pull
    request, or update in place the Assure comment that carries this profile/job's `_pr_comment_marker` owner line
    (#2566; the first 1000 comments are looked through). The first line stays `render.PR_COMMENT_MARKER`. An unowned
    legacy comment (the marker with no owner line, as an Action before #2566 wrote it) cannot be safely assigned to one
    job: after the current comment is written it is marked superseded (#5702), its original reading kept folded as
    history. Another job's owned comment is never touched. Returns 'posted', 'updated', or None when the event is not a
    pull request or names no number.
    A GitHub answer that is not 2xx is `api_error` naming its status, with `detail.status` (a 403 is the missing
    `pull-requests: write`; `main` prints it as one notice). Issue #2651: `tree` ({url, proven, total}) adds the
    footer's proof tree line when its url is the verdict's `tree_url` on one of `tree_bases` (`render.pr_tree_line`).
    Issue #3149: each quoted rule names the `requirements` input it was read from (`render.pr_requirements_file`).
    Issue #3168: `body` (a `mode: lint` run's LINT_PREFLIGHT) is posted in place of the verdict's comment, under the
    same marker, so the one Assure comment says no check ran. F10: `setup` (`setup_run`) words the broken rules as
    found in your code. readable-report-001: a written `report` record leads the comment under its heading
    (`render.pr_with_report`), with the trace line naming `verdict_file`. Issue #3219: `plan`
    (`render.footer_plan_lines`) adds the plan and checks lines to the footer."""
    if env.get('GITHUB_EVENT_NAME') not in PR_EVENTS:
        return None
    repo, number = str(env.get('GITHUB_REPOSITORY') or '').strip(), _pull_number(env)
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or number is None:
        return None
    if body is not None:
        if render.PR_OPENPREMISE_FOOTER not in body.splitlines():
            body = body.rstrip() + '\n\n---\n\n' + render.PR_OPENPREMISE_FOOTER
        body = '%s\n%s\n' % (render.PR_COMMENT_MARKER, body)
    else:
        if not (pg_starter or lead) and (not setup or (verdict or {}).get('outcome') == 'no_verdict'):
            req_label = render.pr_requirements_file(requirements_named(env), env.get('GITHUB_WORKSPACE'))
            brief = _review_comment(verdict, tree, tree_bases, shadow, run_artifacts_url(env), plan,
                                    req_label=req_label)
            if brief is None and shadow is not None:
                brief = _review_comment(verdict, tree, tree_bases, shadow, run_artifacts_url(env), plan,
                                        req_label=req_label or REQUIREMENTS_FILE, allow_shadow_fallback=True)
            if brief:
                body = render.pr_with_report(brief, report, verdict, verdict_file)
                shadow = None
    if body is None:
        req_file = render.pr_requirements_file(requirements_named(env), env.get('GITHUB_WORKSPACE'))
        body = render.pr_comment_markdown(verdict, commit=_head_commit(env), repository=repo, tree=tree,
                                          tree_bases=tree_bases, requirements_file=req_file, setup=setup,
                                          plan=plan, pg_starter=pg_starter)
        if isinstance(verdict, dict) and verdict.get('requirements'):
            body = _collapse_unchecked_wall(body)
        body = render.pr_with_report(body, report, verdict, verdict_file)
        body = with_lead(body, lead)      # the plan's app subset: what was checked leads the comment
    if shadow is not None:
        body = _fix_contradictory_headline(body, shadow)
        req_label = render.pr_requirements_file(requirements_named(env), env.get('GITHUB_WORKSPACE')) or REQUIREMENTS_FILE
        shadow_reqs = shadow_requirements_markdown(shadow, req_label)
        shadow_foot = shadow_formalisation_footer(shadow, req_label)
        if shadow_reqs:
            head, sep, tail = body.rpartition('\n---\n')
            body = '%s\n\n%s\n---\n%s' % (head.rstrip('\n'), shadow_reqs, tail) if sep else (
                body.rstrip('\n') + '\n\n' + shadow_reqs + '\n')
        if shadow_foot:
            head, sep, tail = body.rpartition('\n<sub>')
            body = '%s\n\n%s\n\n<sub>%s' % (head.rstrip('\n'), shadow_foot, tail) if sep else (
                body.rstrip('\n') + '\n\n' + shadow_foot + '\n')
    owner = _pr_comment_marker(env, verdict)
    body = _with_owner(body, owner)       # line 1 stays render.PR_COMMENT_MARKER: the comment contracts read it
    root = '/repos/%s/issues' % repo

    def ok(status, what):
        if not 200 <= status < 300:
            raise Refusal('api_error', 'the pull request comment could not be %s (GitHub answered %d)' % (what, status),
                          status=status)
    own_id, legacy = None, {}
    for page in range(1, PR_COMMENT_PAGES + 1):
        status, found = github.call('GET', '%s/%d/comments?per_page=100&page=%d' % (root, number, page))
        ok(status, 'read')
        found = found if isinstance(found, list) else []
        for c in found:
            if not isinstance(c, dict) or type(c.get('id')) is not int:
                continue
            previous = str(c.get('body') or '')
            if own_id is None and _owns(previous, owner):
                own_id = c['id']
            elif _unowned_legacy(previous):
                legacy.setdefault(c['id'], previous)
        if len(found) < 100:
            break
    result = 'updated' if own_id is not None else 'posted'
    if own_id is not None:
        ok(github.call('PATCH', '%s/comments/%d' % (root, own_id), {'body': body})[0], result)
    else:
        ok(github.call('POST', '%s/%d/comments' % (root, number), {'body': body})[0], result)
    # A complete bounded scan and the current reading's successful write gate retirement.
    # Concurrent upgraded callers with the same old snapshot send identical history bytes.
    for cid, previous in legacy.items():
        context = {'comment_stage': 'legacy_supersession', 'current_comment_result': result}
        try:
            status = github.call('PATCH', '%s/comments/%d' % (root, cid),
                                 {'body': _superseded_pr_comment(previous)})[0]
        except Refusal as error:
            if type(error.detail.get('status')) is int:
                context['status'] = error.detail['status']
            raise Refusal(error.outcome, 'the current pull request comment was %s; supersession of the legacy '
                          'Assure reading is unconfirmed' % result, **context) from None
        if not 200 <= status < 300:
            raise Refusal('api_error', 'the current pull request comment was %s; the legacy Assure reading could '
                          'not be marked superseded (GitHub answered %d)' % (result, status), status=status, **context)
    return result


def post_check_run(env, verdict, github, *, name=CHECK_RUN_NAME, summary=None, head_sha=None,
                   shadow=None, requirements_file='requirements.md'):
    """Post or update a native GitHub Check Run keyed to exact `head_sha` on push/check_suite/pull_request."""
    event = str(env.get('GITHUB_EVENT_NAME') or '').strip()
    if head_sha is None and event not in CHECK_RUN_EVENTS:
        return None
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    sha = str(head_sha if head_sha is not None else _head_commit(env) or '').strip().lower()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or not _SHA40.fullmatch(sha) or sha == _ZERO_SHA:
        return None
    outcome = str((verdict or {}).get('outcome') or '').strip().lower() if isinstance(verdict, dict) else ''
    policy_exit = ((verdict or {}).get('policy') or {}).get('exit') if isinstance(verdict, dict) else None
    if outcome in ('fails', 'disproven', 'failed'):
        conclusion, title = 'failure', 'Assure: requirement disproven'
    elif type(policy_exit) is int and policy_exit != 0:
        conclusion, title = 'failure', 'Assure policy stopped the check'
    elif outcome == 'no_verdict':
        conclusion, title = 'neutral', 'Assure could not reach a verdict'
    elif outcome == 'verdict':
        rd = render.pr_reading(verdict)
        if rd['red'] or rd['stops']:
            conclusion, title = 'failure', 'Assure found an issue to review'
        elif rd['unchecked'] or rd['unread'] or rd['no_reading'] or rd.get('assumed') or not rd['holds']:
            conclusion, title = 'neutral', 'Assure found incomplete coverage'
        else:
            conclusion, title = 'success', 'Assure supports the submitted requirements'
    elif outcome in ('holds', 'ok', 'pass', 'passed'):
        conclusion, title = 'success', 'Assure: holds within submitted scope'
    else:
        conclusion, title = 'neutral', 'Assure: not established'
    summary_text = summary if isinstance(summary, str) and summary.strip() else title
    if shadow is not None:
        shadow_md = shadow_formalisation_markdown(shadow, requirements_file)
        if shadow_md and shadow_formalisation_footer(shadow, requirements_file) not in summary_text:
            summary_text = summary_text.rstrip('\n') + '\n' + shadow_md
    body = {
        'name': name,
        'head_sha': sha,
        'status': 'completed',
        'conclusion': conclusion,
        'output': {'title': title, 'summary': summary_text},
    }
    status, resp = github.call('POST', '/repos/%s/check-runs' % repo, body)
    if not 200 <= status < 300:
        raise Refusal('api_error', 'the check run could not be posted (GitHub answered %d)' % status, status=status)
    return {'status': status, 'head_sha': sha, 'conclusion': conclusion,
            'check_run_id': resp.get('id') if isinstance(resp, dict) else None}


def upsert_sticky_pr_comment(env, summary_markdown, github, *, pull_number=None, marker=STICKY_SUMMARY_MARKER,
                             shadow=None, requirements_file='requirements.md'):
    """Upsert ONE single sticky PR summary comment keyed by `marker`, updating in-place on later commits."""
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    number = pull_number if (type(pull_number) is int and pull_number > 0) else _pull_number(env)
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or number is None:
        return None
    text = str(summary_markdown or '').strip()
    if shadow is not None:
        shadow_md = shadow_formalisation_markdown(shadow, requirements_file).strip()
        if shadow_md and shadow_formalisation_footer(shadow, requirements_file) not in text:
            text = (text + '\n\n' + shadow_md).strip()
    body = text + '\n' if text.startswith(marker) else '%s\n%s\n' % (marker, text)
    root = '/repos/%s/issues' % repo
    existing_id = None
    for page in range(1, PR_COMMENT_PAGES + 1):
        status, found = github.call('GET', '%s/%d/comments?per_page=100&page=%d' % (root, number, page))
        if not 200 <= status < 300:
            raise Refusal('api_error', 'the pull request comment could not be read (GitHub answered %d)' % status, status=status)
        items = found if isinstance(found, list) else []
        for c in items:
            if isinstance(c, dict) and type(c.get('id')) is int and marker in str(c.get('body') or '').splitlines():
                existing_id = c['id']
                break
        if existing_id is not None or len(items) < 100:
            break
    if existing_id is not None:
        status = github.call('PATCH', '%s/comments/%d' % (root, existing_id), {'body': body})[0]
        if not 200 <= status < 300:
            raise Refusal('api_error', 'the pull request comment could not be updated (GitHub answered %d)' % status, status=status)
        return 'updated'
    status = github.call('POST', '%s/%d/comments' % (root, number), {'body': body})[0]
    if not 200 <= status < 300:
        raise Refusal('api_error', 'the pull request comment could not be posted (GitHub answered %d)' % status, status=status)
    return 'posted'


# ---------- the release report (the Director, 18 Oct 2026: the launch customer journey) ----------
RELEASE_ACTIONS = ('published', 'released', 'prereleased', 'created')
RELEASE_NOTICE = ('the release report was not added to the release notes: GitHub answered 403. To have it added, '
                  'grant `contents: write` under the job\'s `permissions:`; the job summary carries it either way')
_REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
_TAG = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/+-]{0,99}')


def _event_doc(env, *, strict=False):
    unread = None if strict else {}
    path = str(env.get('GITHUB_EVENT_PATH') or '').strip()
    if not path:
        return unread
    try:
        doc = bundle.parse_json(bundle._read_capped(Path(path), MAX_EVENT_BYTES),
                                bundle.Limits(body_bytes=MAX_EVENT_BYTES, json_depth=128))
    except (OSError, Refusal):
        return unread
    return doc if isinstance(doc, dict) else unread


def release_event(env):
    """{tag, release_id, commit, body} on a published release (`release` event, action published, released,
    prereleased or created) or a tag push (`push` to refs/tags/<tag>, release_id None); None for any other event. The
    commit is GITHUB_SHA, the commit the tag names. `body` is the release notes the event payload carries
    (`release.body`), None when it carries none: the reading `release_step` keeps when the releases list cannot be
    read (issue #4270 r2)."""
    name = env.get('GITHUB_EVENT_NAME')
    commit = str(env.get('GITHUB_SHA') or '').strip()
    if name == 'release':
        doc = _event_doc(env)
        rel = doc.get('release') if isinstance(doc.get('release'), dict) else {}
        tag, rid, body = rel.get('tag_name'), rel.get('id'), rel.get('body')
        if doc.get('action') not in RELEASE_ACTIONS or not isinstance(tag, str) or not _TAG.fullmatch(tag):
            return None
        return {'tag': tag, 'release_id': rid if type(rid) is int and rid > 0 else None, 'commit': commit,
                'body': body if isinstance(body, str) else None}
    ref = str(env.get('GITHUB_REF') or '')
    if name == 'push' and ref.startswith('refs/tags/'):
        tag = str(env.get('GITHUB_REF_NAME') or ref[len('refs/tags/'):])
        return {'tag': tag, 'release_id': None, 'commit': commit, 'body': None} if _TAG.fullmatch(tag) else None
    return None


class ReleaseReadError(Exception):
    """A previous-release reading failed; this is distinct from a readable empty list. Its message is a fixed reason,
    never a value read, and `release_step`'s warning names it (issue #5066)."""


def _releases(github, repo):
    status, found = github.call('GET', '/repos/%s/releases?per_page=100' % repo)
    if not 200 <= status < 300 or not isinstance(found, list):
        raise ReleaseReadError('the releases list could not be read')
    return found


def previous_release(github, repo, tag, releases=None, *, require_current=False, current_id=None):
    """{tag, commit, body} of the newest published release before the release tagged `tag` (drafts never count), or
    None when there is none. An unread list or commit raises ReleaseReadError. A release event also needs its
    current publication boundary; a tag push with no release can compare with the newest published release."""
    releases = _releases(github, repo) if releases is None else releases
    if not isinstance(releases, list):
        raise ReleaseReadError('the releases list could not be read')
    if len(releases) >= 100:
        raise ReleaseReadError('the release history is incomplete: 100 or more releases, and one page of 100 is read')
    published, tags = [], set()
    for release in releases:
        if not isinstance(release, dict) or type(release.get('draft')) is not bool:
            raise ReleaseReadError('a release row could not be read')
        if release['draft']:
            continue
        name, rid = release.get('tag_name'), release.get('id')
        if not isinstance(name, str) or not _TAG.fullmatch(name) or type(rid) is not int or rid <= 0 \
                or name in tags:
            raise ReleaseReadError('a published release could not be identified')
        try:
            at = datetime.datetime.fromisoformat(release.get('published_at'))
        except (TypeError, ValueError):
            raise ReleaseReadError('a release publication time could not be read') from None
        if at.tzinfo is None or at.utcoffset() is None:
            raise ReleaseReadError('a release publication time has no timezone')
        tags.add(name)
        published.append((release, at))
    current = next((item for item in published if item[0]['tag_name'] == tag
                    and (current_id is None or item[0]['id'] == current_id)), None)
    before = current[1] if current is not None else None
    if require_current and before is None:
        raise ReleaseReadError('the current release publication boundary could not be read')
    cands = [item for item in published if item[0]['tag_name'] != tag
             and (before is None or item[1] < before)]
    if not cands:
        return None
    prev, _ = max(cands, key=lambda item: item[1])
    status, doc = github.call('GET', '/repos/%s/commits/%s' % (repo, urllib.parse.quote(prev['tag_name'], safe='')))
    sha = doc.get('sha') if 200 <= status < 300 and isinstance(doc, dict) else None
    if not bundle.commit_ok(sha):
        raise ReleaseReadError('the previous release commit could not be read')
    return {'tag': prev['tag_name'], 'commit': sha, 'body': prev.get('body') if isinstance(prev.get('body'), str)
            else ''}


def previous_states(prev, client, repo, profile, rows):
    """The previous release's states, id -> state: the states line its notes carry (`render.release_states`), else
    each requirement's stored state at the previous release's commit (`Client.requirement_history`, free). An id the
    API cannot answer for is left out; when the route answers for none of the ids asked, the history was not read and
    ReleaseReadError is raised (issue #5065), never a readable absence."""
    got = render.release_states(prev.get('body'))
    if got is not None and got['states']:
        return got['states']
    states = {}
    if client is None:
        return states
    asked = (rows or [])[:render.MAX_ANNOTATIONS]
    failed = 0
    for r in asked:
        rid = r.get('id')
        try:
            doc = client.requirement_history(rid, repo, profile)
        except Exception:  # never the verdict's concern: that promise is compared with nothing
            failed += 1
            continue
        hit = next((e for e in doc.get('entries') or () if isinstance(e, dict) and e.get('commit') == prev['commit']
                    and e.get('state') in ('holds', 'disproven', 'not_established')), None)
        # S2-1 ruling T: an entry whose display_state is the assumed grade a holds rests on is compared with nothing, as
        # the release's states line leaves such a row out (render._release_states_line)
        if hit is not None and not (hit['state'] == 'holds' and hit.get('display_state') in render.ASSUMED_HOLDS):
            states[rid] = hit['state']
    if asked and failed == len(asked):
        raise ReleaseReadError('the stored requirement history could not be read')
    return states


def release_step(env, verdict, client, github, say):
    """On a release event (`release_event`): the release report (`render.release_report_markdown`) compared with the
    previous release (`previous_release`, `previous_states`), added to the release notes in place
    (`render.release_body_with`) when the token may write, and returned for the job summary. None on any other
    event. A 403 is one notice naming `contents: write`; another GitHub failure is one warning; neither changes the
    verdict, its file or the exit code. The maintainer's notes are kept (issue #4270 r2): the notes written are the
    ones the releases list carries, else the ones the event payload carries; when neither can be read the notes are
    not written at all (one warning; the job summary carries the report)."""
    ev = release_event(env)
    if ev is None:
        return None
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    repo = repo if _REPO.fullmatch(repo) else None
    rows = render.requirement_rows(verdict) or []
    releases, previous, previous_unread, warnings = [], None, True, []
    if github is not None and repo is not None:
        try:
            releases = _releases(github, repo)
            prev = previous_release(github, repo, ev['tag'], releases,
                                    require_current=env.get('GITHUB_EVENT_NAME') == 'release',
                                    current_id=ev['release_id'])
            if prev is not None:
                previous = {'tag': prev['tag'], 'states': previous_states(prev, client, repo, verdict.get('profile'),
                                                                          rows)}
            previous_unread = False
        except ReleaseReadError as e:  # its fixed reason (issue #5066), never a value
            warnings.append('the previous release could not be read (%s)' % e)
        except Exception as e:  # the class name only, never a value
            warnings.append('the previous release could not be read (%s)' % type(e).__name__)
    else:
        warnings.append('the previous release could not be read (GitHub reading is unavailable)')
    md = render.release_report_markdown(verdict, ev['tag'], repository=repo, commit=ev['commit'], previous=previous,
                                        previous_unread=previous_unread)

    def finish():
        if warnings:
            say('::warning title=Assure release::%s' % _cmd_data('; '.join(warnings)))
        return md

    if github is None or repo is None:
        return finish()
    try:
        rid = ev['release_id']
        current = next((r for r in releases if isinstance(r, dict) and (
            (rid is not None and r.get('id') == rid) or (rid is None and r.get('tag_name') == ev['tag']))), None)
        if rid is None and current is not None and type(current.get('id')) is int:
            rid = current['id']
        if rid is None:
            return finish()                             # a tag with no release: the job summary carries it
        if isinstance(current, dict):
            body = current.get('body')
        elif isinstance(ev.get('body'), str):           # the list could not be read: the event carries the notes
            body = ev['body']
        else:                                           # no reading of the notes at all: never write over them
            warnings.append(
                'the release notes could not be read, so the report was not added to them (the job summary '
                'carries it)')
            return finish()
        status, _ = github.call('PATCH', '/repos/%s/releases/%d' % (repo, rid),
                                {'body': render.release_body_with(body, md)})
        if status == 403:
            say('::notice title=Assure release::%s' % _cmd_data(RELEASE_NOTICE))
        elif not 200 <= status < 300:
            warnings.append('the release notes could not be updated (GitHub answered %d)' % status)
    except Exception as e:  # the class name only, never a value
        warnings.append('the release notes could not be updated (%s)' % type(e).__name__)
    return finish()


def write_proof_tree(verdict, directory, goals=(), text=None, repository=None, commit=None, **layer2):
    """Issue #2651: the check's proof tree (`serve.proof_tree.build` over the verdict, the goals sent and the
    requirements text as read) written beside the verdict as PROOF_TREE_JSON and PROOF_TREE_HTML, for every account;
    returns the tree. The repository and commit make the tree's blob links only when they validate. `layer2` (tier,
    model, repository_files, budget, remodel_quote_usd, remodel_parts) is passed to `build` as given: the formal-model
    layer, absent while the caller names no tier."""
    return write_tree_artifacts(build_proof_tree(verdict, goals, text, repository, commit, **layer2), directory)


def build_proof_tree(verdict, goals=(), text=None, repository=None, commit=None, **layer2):
    """The tree `write_proof_tree` writes, built in memory only (issue #4295: the comment's counts when the served
    tree could not be read)."""
    return proof_tree.build(verdict, goals=list(goals or ()) or None, requirements_text=text,
                            proposal=_proposal_module() if goals else None, repository=repository, commit=commit,
                            **layer2)


def write_tree_artifacts(tree, directory, *, pro=None):
    """Write one tree object and render that same reading into the companion page."""
    encoded = (json.dumps(tree, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')
    page = proof_tree.render_html(tree, pro=pro).encode('utf-8')
    _write_file(Path(directory) / PROOF_TREE_JSON, encoded)
    _write_file(Path(directory) / PROOF_TREE_HTML, page)
    return tree


def pr_tree(verdict, tree):
    """{url, proven, total[, assumed][, formal_model]} for the comment's proof tree line: the verdict's own `tree_url` (the
    API adds it on every plan when it holds its link secret, PLAN-GATES-OUT-1) and the tree's counts (`assumed`: the
    checks that hold on named assumptions, when any do); None without either."""
    url = verdict.get('tree_url') if isinstance(verdict, dict) else None
    if not isinstance(url, str) or not isinstance(tree, dict):
        return None
    x, y = proof_tree.proven(tree)
    n = proof_tree.on_assumptions(tree)                        # SERIES 2 mend 2: ", N on named assumptions"
    out = {'url': url, 'proven': x, 'total': y, **({'assumed': n} if n else {})}
    if tree.get('other_checks'):
        out['other_checks'] = len(tree['other_checks'])
    if (tree.get('counts') or {}).get('disproven'):
        out['disproven'] = tree['counts']['disproven']
    if isinstance(verdict.get('formal_model'), dict):          # issue #3881: the verdict's own, read by render
        out['formal_model'] = verdict['formal_model']
    return out


def requirements_named(env):
    """Issue #2174 (the Director, 18 Oct 2026): the requirements file a run reads, as the `requirements` input names
    it: the input when set ('none' included), else REQUIREMENTS_FILE when the checkout root (GITHUB_WORKSPACE) holds an
    entry of that name, else ''."""
    named = str(env.get('INPUT_REQUIREMENTS') or '').strip()
    if named:
        return named
    workspace = str(env.get('GITHUB_WORKSPACE') or '').strip()
    return REQUIREMENTS_FILE if workspace and os.path.lexists(os.path.join(workspace, REQUIREMENTS_FILE)) else ''


def requirements_upload(env, cwd, goals=None, source=None, not_yet_ok=False):
    """serve-019 (coordination 2136): ({requirements?, repository?, commit?, provenance?}, notice or None). The text is
    the `requirements` input's file (relative to the working directory): one that is missing, unreadable, a link,
    not a regular file, beyond the bounds or not UTF-8 is `bad_input` before anything is collected or sent. The input
    `none` (NONE_SENTINEL) sends no text and prints no notice; a file named `none` is then reached as `./none`. Issue
    #2174 (the Director, 18 Oct 2026: requirements.md is read by default): with the input empty, the checkout root's
    requirements.md (GITHUB_WORKSPACE) is sent when it is a regular file within the bounds; a missing one is silent;
    REFUTATION-034 F1: one that cannot be sent (a link, beyond the bounds, ...) is not sent, the check goes on, and the
    notice says why (`skipped_notice`), so a file the operator never named never stops the run. GITHUB_REPOSITORY and the head commit (`_head_commit`)
    go as repository and commit with `provenance: runner`, and on a release run its tag as `release_tag`
    (`_release_tag`, issue #3850); the API reads them as metadata, never as authority.
    Issue #1186: a sent file with the draft's typed companion beside it goes through `typed_requirements`, and the
    notice then names the lines changed since they were compiled, if any; `goals`, a list when given, receives the
    goals sent, and `source`, a list when given, the requirements text as read, before any goal was expanded (issue
    #2651: the proof tree's goal lines). With goals sent, `requirement_goals` carries their goal map
    (`proof_tree.goal_map`: each goal's sentence, its line in the text as read and its children's ids and plain
    sentences), which the API keeps with the check for its proof tree. Issue #4395: with `not_yet_ok` (python-auth's
    checkout run), an input naming the repository-root requirements.md when no such entry exists sends no text and the
    notice is NOT_YET_NOTICE; a link or any other unreadable file is refused as before."""
    out, notice, sent, text = {}, None, [], None
    named = _plain(env, 'INPUT_REQUIREMENTS')
    root = Path(str(env.get('GITHUB_WORKSPACE') or '').strip() or cwd or os.getcwd())
    if named == NONE_SENTINEL:                       # REFUTATION-034-R2 N5: send no text, print no notice
        pass
    elif named and not_yet_ok and not os.path.lexists(root / REQUIREMENTS_FILE) and os.path.realpath(
            Path(named) if Path(named).is_absolute() else Path(cwd or os.getcwd()) / named) == os.path.realpath(
            root / REQUIREMENTS_FILE):
        notice = NOT_YET_NOTICE
    elif named:
        path = Path(named) if Path(named).is_absolute() else Path(cwd or os.getcwd()) / named
        text = _read_requirements(path)
        out['requirements'], notice, sent = typed_requirements(text, path.parent)
    elif requirements_named(env) == REQUIREMENTS_FILE:     # issue #2174: read by default
        workspace = Path(str(env.get('GITHUB_WORKSPACE')).strip())
        try:
            text = _read_requirements(workspace / REQUIREMENTS_FILE)
        except Refusal as e:
            kind = e.detail.get('kind', 'bounds')
            why = e.reason.replace('requirements are ', '', 1).replace('requirements ', '', 1) \
                if kind == 'bounds' else None        # "400 lines; the limit is 256", "line 3 is longer than ..."
            notice = skipped_notice(kind, why)
        else:
            out['requirements'], notice, sent = typed_requirements(text, workspace)
    if sent and 'requirements' in out:       # issue #2651: the goal map, so the served proof tree shows the goals
        try:                                 # a map beyond the bounds is not sent; the check runs as before
            out['requirement_goals'] = bundle.check_goals(proof_tree.goal_map(sent, text), out['requirements'])
        except Refusal:
            pass
    repo, sha = str(env.get('GITHUB_REPOSITORY') or '').strip(), _head_commit(env)
    if repo and sha:
        fields = {'repository': repo, 'commit': sha, 'provenance': 'runner'}
        tag = _release_tag(env)                      # issue #3850: only beside the repository and commit
        if tag is not None:
            fields['release_tag'] = tag
        out.update(bundle.upload_fields(fields))
    if goals is not None:
        goals[:] = sent
    if source is not None:
        source[:] = [text] if isinstance(text, str) else []
    return out, notice


def typed_requirements(text, directory):
    """Issue #1186 (coordination 7588): (text, sentence or None, goals). `text` with each drafted goal sentence that
    REQUIREMENTS_TYPED_FILE in `directory` pins by sha256 sent as its children's typed rows
    (`declare_proposal.typed_text`); an edited or new line is sent as written, and the sentence names the lines changed
    since they were compiled (`declare_proposal.changed_sentence`); `goals` are the goals sent, for the summary's
    roll-up (`goal_rollup_markdown`). A companion that is absent, a link, not a regular file, larger than
    MAX_TYPED_BYTES, not JSON, or whose goals do not check is ignored, and so is a result beyond the requirements
    bounds: `text` is sent unchanged."""
    path = Path(directory) / REQUIREMENTS_TYPED_FILE
    try:
        if os.path.islink(path) or not path.is_file():
            return text, None, []
        companion = bundle.parse_json(bundle._read_capped(path, MAX_TYPED_BYTES),
                                      bundle.Limits(body_bytes=MAX_TYPED_BYTES, json_depth=32))
        dp = _proposal_module()
        typed, changed, goals = dp.typed_text(text, companion)
        return bundle.check_requirements(typed), dp.changed_sentence(changed), goals
    except (OSError, Refusal, ValueError, TypeError, AttributeError, KeyError):
        return text, None, []


def goal_rollup_markdown(goals, verdict, declared=None):
    """Issue #1186: the job summary's roll-up of the goals sent (`typed_requirements`), one line per goal from its
    children's requirement states in the verdict (`declare_proposal.rollup`); '' when no goal was sent or the verdict
    carries no requirement rows. Issue #4594: `declared`, (profile, verdict, path) of an accepted declared reading
    whose profile the goals are typed for, rolls them up on that verdict's rows, said in one line; the verdict file,
    outputs and exit stay the observed reading's."""
    rows = render.requirement_rows(verdict)
    lead = ''
    if declared is not None and render.requirement_rows(declared[1]) is not None:
        rows = render.requirement_rows(declared[1])
        lead = ('Read on the declared reading (%s, with `%s`): the goals are typed for that profile. The verdict file, '
                'the outputs and the exit stay the observed reading\'s.\n\n' % (declared[0], declared[2]))
    if not goals or rows is None:
        return ''
    # S2-1 ruling T: a row that holds on an assumed grade (render.assumed_grades) is counted under the grade's words, as
    # on the proof tree: its state is given to the roll-up as its (first) grade
    states = {r.get('id'): (render.assumed_grades(r) or (r.get('state'),))[0] if r.get('state') == 'holds'
              else r.get('state') for r in rows}
    dp = _proposal_module()
    return '\n### Requirement goals\n\n' + lead + ''.join('- %s %s\n' % (render.esc(goal['english']),
                                                                       render.esc(dp.rollup(goal, states)))
                                                    for goal in goals)


def local_requirements_notice(env):
    """REFUTATION-034 F2: LOCAL_REQUIREMENTS_NOTICE when local mode finds a requirements file it will not read (the
    `requirements` input set, or a requirements.md at the repository root); None otherwise."""
    workspace = str(env.get('GITHUB_WORKSPACE') or '').strip()
    named = str(env.get('INPUT_REQUIREMENTS') or '').strip()
    if named == NONE_SENTINEL:
        return None
    if named or (
            workspace and os.path.lexists(os.path.join(workspace, REQUIREMENTS_FILE))):
        return LOCAL_REQUIREMENTS_NOTICE
    return None


def checkout_profile(top, env):
    """Select an omitted profile from a committed declaration or bounded application source."""
    data = repository_manifest.checkout_file_bytes(top, declaration_draft.CHECKOUT_PATH, bundle.LIMITS.file_bytes)
    if data is not None:
        doc = _json_object(data)
        if declaration_draft.matches_js_profile(doc, declaration_draft.NEXTJS_PROFILE):
            return declaration_draft.NEXTJS_PROFILE
        if declaration_draft.is_express_declaration(doc):
            return declaration_draft.EXPRESS_PROFILE
        if (isinstance(doc, dict) and doc.get('schema') == repository_manifest.IDENTITY_SCHEMA
                and doc.get('stack') in (*declaration_draft.STACKS.values(), declaration_draft.STDLIB_STACK)):
            return declaration_draft.PROFILE
        if isinstance(doc, dict) and doc.get('schema') == declaration_draft.SCHEMA:   # BURDEN-CUTS-D-1: Flask's own form
            return declaration_draft.PROFILE
        return DEFAULT_PROFILE

    if repository_manifest.nextjs_present(top):
        return declaration_draft.NEXTJS_PROFILE
    packages = repository_manifest.express_packages(top, env)
    express = bool(packages and repository_manifest.has_express_sources(top, env, packages))
    candidates = repository_manifest.python_app_candidates(top, env)
    if candidates is None:
        if express:
            raise Refusal('bad_input', 'the checkout has Express sources and its Python application files could not be '
                          'read for profile selection; select typescript-express-declared-model or commit the declaration '
                          'for the application to check')
        return DEFAULT_PROFILE
    reading = declaration_draft.framework_of(candidates)
    if express:
        if reading.frameworks or reading.foreign or reading.stack is not None:
            raise Refusal('bad_input', 'the checkout has Express sources and Python web application evidence; select '
                          'typescript-express-declared-model for Express or commit the Python application declaration '
                          'at .assure/declaration.json')
        return declaration_draft.EXPRESS_PROFILE
    # BURDEN-CUTS-D-1: Flask and Django by FastAPI's own evidence, the one framework the files import or build in the
    # most files (framework_of) and at least one file that builds its application (`sites`)
    if (any(reading.stack == stack and reading.sites.get(name) for name, stack in declaration_draft.STACKS.items())
            or (reading.stack == declaration_draft.STDLIB_STACK and declaration_draft.stdlib_entries(candidates))):
        return declaration_draft.PROFILE
    return DEFAULT_PROFILE


def _inputs(env, conn, conn_error, collect, collector_dir=None, cwd=None, is_mysql=False):
    profile_input = _plain(env, 'INPUT_PROFILE')
    profile = profile_input or DEFAULT_PROFILE
    # The Python API row selects the pinned stdlib kernel from raw/declaration.json.
    if profile == STDLIB_PROFILE:
        profile = repository_manifest.PROFILE
    artefacts = _plain(env, 'INPUT_ARTEFACTS')
    declaration_text = _plain(env, 'INPUT_DECLARATION')
    has_conn = bool(str(env.get('INPUT_CONNECTION') or '').strip())
    repository_manifest.send_lock_files(env)             # issue #5727: a word other than true or false, before any read
    if not profile_input and not artefacts and not has_conn:
        top = Path(env.get('GITHUB_WORKSPACE') or cwd or os.getcwd())
        profile = checkout_profile(top, env)
    checkout = profile in (declaration_draft.PROFILE, *declaration_draft.JS_STACKS) and not artefacts and not has_conn
    if not profile_input and not artefacts and not has_conn and not checkout:
        raise Refusal('bad_input', PROFILE_UNTOLD)          # BURDEN-CUTS-D-1: the profile could not be told
    if bool(artefacts) == has_conn and not checkout:
        raise Refusal('bad_input', 'set exactly one of connection and artefacts (%s set)'
                      % ('both are' if has_conn else 'neither is'))
    http_identity.parse_key_source(env.get('INPUT_IDENTITY_KEY'))     # serve-012: masked already, refused here
    if _plain(env, 'INPUT_ACCEPTED_SCOPE_REF'):          # serve-007 F2: before any file is read or collected
        raise Refusal('bad_input', SCOPE_REF_REASON,
                      malformation=malformation('scope_ref', field='accepted_scope_ref'))
    fail_on = canonical_fail_on(_plain(env, 'INPUT_FAIL_ON'))     # serve-025's form, carried: one form, both modes
    allow_partial = parse_allow_partial(_plain(env, 'INPUT_ALLOW_PARTIAL'))
    data_dir_text = _plain(env, 'INPUT_DATA_DIR')
    config_dirs_text = env.get('INPUT_CONFIG_DIRS')      # line breaks separate items, so it is not read by _plain
    # MySQL connection: profile must be mysql-declared-model, declaration required, PG-only inputs refused.
    # Exit 3 (could not look): nothing was collected or checked, the inputs are wrong for this connection type.
    if is_mysql:
        if profile != 'mysql-declared-model':
            raise Refusal('bad_input', 'a mysql:// connection requires profile mysql-declared-model', exit_code=3)
        if not declaration_text:
            raise Refusal('bad_input', 'declaration is required with a mysql connection', exit_code=3)
        if _plain(env, 'INPUT_COLLECTION_PRIVILEGES'):
            priv = _plain(env, 'INPUT_COLLECTION_PRIVILEGES')
            if priv and {x.strip() for x in priv.split(',') if x.strip()} != {'pg_read_all_settings', 'pg_read_all_stats'}:  # not the default, in any order
                raise Refusal('bad_input', 'collection-privileges applies only to PostgreSQL connections', exit_code=3)
        if data_dir_text:
            raise Refusal('bad_input', 'data-dir applies only to PostgreSQL connections', exit_code=3)
        if str(config_dirs_text or '').strip(' \t\r\n:'):
            raise Refusal('bad_input', 'config-dirs applies only to PostgreSQL connections', exit_code=3)
    # PostgreSQL or artefacts with a declaration: refused
    if not is_mysql and declaration_text:
        if artefacts and declaration_text:
            raise Refusal('bad_input', 'declaration applies only with a mysql connection', exit_code=3)
        if has_conn and declaration_text:
            raise Refusal('bad_input', 'declaration applies only with a mysql connection', exit_code=3)
    if conn_error is not None:
        raise conn_error
    out = {'profile': profile, 'fail_on': fail_on, 'artefacts': artefacts or None, 'allow_partial': allow_partial,
           'scope': _json_input(env, 'INPUT_SCOPE', 'scope_missing', None, cwd),
           'scope_binding': _json_input(env, 'INPUT_SCOPE_BINDING', 'scope_binding', 'scope_binding', cwd),
           'accepted_scope_ref': None}
    if is_mysql:
        declaration_path = Path(declaration_text) if Path(declaration_text).is_absolute() \
            else Path(cwd or os.getcwd()) / declaration_text
        collect.check_declaration(declaration_path)
        role_text = _plain(env, 'INPUT_COLLECTION_ROLE')
        out['role'] = role_text.strip() if role_text.strip() else (conn.user if conn is not None else None)
        if not out['role']:
            raise Refusal('bad_input', 'collection-role is empty and the connection names no user', exit_code=3)
        if len(out['role']) > 80 or out['role'].startswith('-') or any(ord(c) < 32 or ord(c) == 127 for c in out['role']):
            raise Refusal('bad_input', 'collection-role is not a usable MySQL user name', exit_code=3)
        out['declaration'] = str(declaration_path)
        return out
    if artefacts:
        if data_dir_text:
            raise Refusal('bad_input', 'data-dir applies only with connection; with artefacts, put the collected '
                          'files under raw/')
        if str(config_dirs_text or '').strip(' \t\r\n:'):
            raise Refusal('bad_input', 'config-dirs applies only with connection; with artefacts, put the collected '
                          'files under raw/')
        return out
    if checkout:
        out['checkout'] = True
        return out
    out['role'] = collect.check_role(_plain(env, 'INPUT_COLLECTION_ROLE'), conn)
    out['privileges'] = collect.check_privileges(_plain(env, 'INPUT_COLLECTION_PRIVILEGES'),
                                                 collect.pin_generation(collector_dir))
    out['data_dir'] = collect.check_data_dir(data_dir_text)
    out['config_dirs'] = collect.check_config_dirs(config_dirs_text)
    return out


def parse_allow_partial(text):
    """The `allow-partial` input: '', 'false' or '0' is False; 'true' or '1' is True (case-insensitive); else bad_input.
    The same words `serve.envelope.parse_allow_partial` accepts, which the server applies again."""
    v = (text or '').strip().lower()
    if v in ('', 'false', '0'):
        return False
    if v in ('true', '1'):
        return True
    raise Refusal('bad_input', 'allow-partial must be true or false')


def parse_report(text, mode='api'):
    """serve-014, DD-103: the `report` input. Unset or '' is True in `api` mode: the plain-language report is on by
    default (the Director, 18 Oct 2026, confirmed 20 Oct; #4994), reversing issue #2174's opt-in (the requirements
    text is read by default too, the Director, 20 Oct 2026; #4441 carries it). Unset or '' is False in every other
    mode: local and lint never ask for a report. `report_wanted` (readable-report-001) passes True through, so
    the default asks on every plan. 'false' or '0' is False and 'true' or '1' is True in every mode
    (case-insensitive); else bad_input."""
    v = (text or '').strip().lower()
    if v == '':
        return mode == 'api'
    if v in ('false', '0'):
        return False
    if v in ('true', '1'):
        return True
    raise Refusal('bad_input', 'report must be true or false')


def report_wanted(report_on, verdict):
    """True when the report is asked for after `verdict`: `report: true`; or the input unset ('auto') and the verdict
    says the account is free with its free balance not spent (`render.report_by_default`). A paid account stays
    opt-in; a spent balance asks for none (the comment's spent line says so)."""
    if report_on == 'auto':
        return render.report_by_default(verdict)
    return report_on is True


def parse_allow_overage(text):
    """serve-015: the `allow-overage` input, read as `allow-partial` is."""
    v = (text or '').strip().lower()
    if v in ('', 'false', '0'):
        return False
    if v in ('true', '1'):
        return True
    raise Refusal('bad_input', 'allow-overage must be true or false')


def parse_compile_requirements(text):
    """Issue #2252: the `compile-requirements` input, read as `fresh-check` is, but on by default: true (the default)
    lets the server read requirement lines outside the grammar with Claude Haiku; false sends `compile_requirements:
    false` with the requirements text, and the lines are matched exactly."""
    v = (text or '').strip().lower()
    if v in ('', 'true', '1'):
        return True
    if v in ('false', '0'):
        return False
    raise Refusal('bad_input', 'compile-requirements must be true or false')


def parse_fresh_check(text):
    """serve-023: the `fresh-check` input, read as `allow-partial` is."""
    v = (text or '').strip().lower()
    if v in ('', 'false', '0'):
        return False
    if v in ('true', '1'):
        return True
    raise Refusal('bad_input', 'fresh-check must be true or false')


def _report_usage(report, first_checked_at=None):
    """serve-015: (summary line or None, step outputs text) of a report record or refusal. serve-035: a stored report
    (`replay: true`) names the first check's charge (`render.report_replay_line`) and this run's `report-charge-usd`
    is 0."""
    cost = report.get('cost') if isinstance(report, dict) and isinstance(report.get('cost'), dict) else {}
    replay = isinstance(report, dict) and report.get('replay') is True
    if isinstance(report, Refusal) and report.outcome == 'allowance_exhausted' and 'topup_needed_usd' in report.detail:
        # serve-030: a once-only balance (no top-up needed, overage never admits it) has its reason line only
        line = render.report_exhausted_line(report.detail.get('topup_needed_usd'), report.detail.get('admits'),
                                            report.detail.get('overage_budget_usd'), agent=True)    # issue #3078
    elif isinstance(report, Refusal):
        line = None
    elif replay:
        line = render.report_replay_line(report, first_checked_at)
    else:
        line = render.report_cost_line(report) if isinstance(report, dict) else None

    def num(v):
        return '' if isinstance(v, bool) or not isinstance(v, (int, float)) else repr(float(v))
    charge = num(cost.get('charge_usd'))
    outs = 'report-cost-usd=%s\nreport-charge-usd=%s\nreport-allowance-remaining=%s\n' % (
        num(cost.get('usd')) if 'charge_usd' in cost else '', num(0.0) if replay and charge else charge,
        num(cost.get('allowance_remaining')))
    return line, outs


def _with_report(summary, report, url, first_checked_at=None, trace=None):
    """(summary, report-status, report-url) for a requested report (module docstring). `report` is the record or the
    Refusal that ended the request. readable-report-001: a written report's first paragraph leads, under the first
    line, and `trace` (`render.trace_line`) follows the report."""
    tail = _usage_tail(report, first_checked_at)
    if isinstance(report, dict) and report.get('status') == 'written':
        # #4624: keep the readable steps and agents' fold when a written report is added.
        parts = [summary.rstrip('\n'), render.report_markdown(report.get('body_md'))]
        appendix = render.report_markdown(report.get('appendix_md'))
        if appendix:
            parts.append(appendix)
        if trace:                     # readable-report-001: the trace line follows the report
            parts.append(trace)
        return ('\n\n'.join(parts) + '\n\n' + render.report_page_line(url) + '\n' + tail, 'written', url)
    if isinstance(report, dict):
        fallback = report.get('fallback') if isinstance(report.get('fallback'), dict) else {}
        return (summary + '\n' + render.report_withheld_line(fallback.get('reason')) + '\n'
                + render.report_page_line(url) + '\n' + tail, 'withheld', url)
    reason = report.reason if isinstance(report, Refusal) else None
    if isinstance(report, Refusal) and report.detail.get('report_running') is True:
        # serve-015: the poll ran out while the report was being written; the page will carry it
        return (summary + '\n' + render.report_withheld_line(reason) + '\n' + render.report_page_line(url) + '\n',
                'running', url)
    return summary + '\n' + render.report_withheld_line(reason) + '\n' + tail, 'refused', ''


def _usage_tail(report, first_checked_at=None):
    line = _report_usage(report, first_checked_at)[0]
    return '' if line is None else line + '\n'


def _replay_lead(summary, verdict):
    """serve-035 (DD-094 §7 (2)): the summary with `render.replay_line` after its first line, for a verdict the API
    served from its store; unchanged otherwise."""
    lead = render.replay_line(verdict)
    if lead is None:
        return summary
    head, _, rest = summary.partition('\n')
    return head + '\n\n' + lead + '\n' + rest


def _lint_line(f):
    where = [str(f[k]) for k in ('endpoint_id', 'file') if isinstance(f.get(k), str)]
    if type(f.get('line')) is int:
        where.append('line %d' % f['line'])
    return '%s: %s%s' % (f.get('stage'), f.get('text'), ' (%s)' % ', '.join(where) if where else '')


def _lint_fault_texts(f):
    """Customer feedback 18 Oct 2026: a declaration finding's every fault (`<pointer> (keyword <k>): expected
    <shape>`), then `and N more` past the rows the API listed; [] for a finding without `faults`."""
    faults = f.get('faults')
    rows = [r for r in faults if isinstance(r, dict) and isinstance(r.get('pointer'), str)
            and isinstance(r.get('keyword'), str)][:MAX_LINT_LINES] if isinstance(faults, list) else []
    out = ['%s (keyword %s)%s' % (r['pointer'], r['keyword'], ': expected %s' % r['expected']
                                  if isinstance(r.get('expected'), str) and r['expected'] else '') for r in rows]
    total = f.get('fault_count') if type(f.get('fault_count')) is int else len(rows)
    if rows and total > len(rows):
        out.append('and %d more; correct these and lint again to see them' % (total - len(rows)))
    return out


def _lint_markdown(found):
    """serve-043: the job summary of a lint record: a headline, then one short line per finding."""
    if not found:
        return '## Assure lint: ready\n\nNo problems found. Nothing was charged.\n'
    lines = ['## Assure lint: %d finding(s)' % len(found), '', 'Fix these before a check. Nothing was charged.', '']
    for f in found[:MAX_LINT_LINES]:
        lines.append('- %s' % render.esc(_lint_line(f)))
        lines += ['  - %s' % render.esc(t) for t in _lint_fault_texts(f)]
    if len(found) > MAX_LINT_LINES:
        lines.append('- and %d more in the lint file' % (len(found) - MAX_LINT_LINES))
    return '\n'.join(lines) + '\n'


# v0.1.4 lint-comment-001 (the Director, 23 Oct 2026): a `mode: lint` pull request comment lists what the lint found,
# under LINT_PREFLIGHT: the job summary's own finding lines and fault pointers, at most MAX_LINT_COMMENT findings, then
# one line pointing at the job summary for the rest; a clean lint says LINT_CLEAN_COMMENT.
MAX_LINT_COMMENT = 10
LINT_CLEAN_COMMENT = 'No problems found.'


def _lint_comment(found):
    """The lint finding summary and the common pull request footer."""
    lines = [LINT_PREFLIGHT, '']
    if not found:
        lines.append(LINT_CLEAN_COMMENT)
    for f in found[:MAX_LINT_COMMENT]:
        lines.append('- %s' % render.esc(_lint_line(f)))
        lines += ['  - %s' % render.esc(t) for t in _lint_fault_texts(f)]
    if len(found) > MAX_LINT_COMMENT:
        lines.append('- and %d more in the job summary' % (len(found) - MAX_LINT_COMMENT))
    return '\n'.join(lines + ['', '---', '', render.PR_OPENPREMISE_FOOTER])


def _proposal_module():
    """assure/declare_proposal.py: shipped byte for byte as action/declare_proposal.py in the public tree (build_dist
    PUBLIC_DECLARATION_ASSETS); in this checkout it is the private package's own module (build_dist LOCAL_ONLY_MODULES:
    the closure never follows it). Standard library only either way."""
    try:
        from action import declare_proposal
    except ImportError:
        import assure.declare_proposal as declare_proposal
    return declare_proposal


def _declaration_leaves(node):
    """How many leaves `node` holds: a scalar, an empty list or an empty object is one."""
    if isinstance(node, dict):
        return sum(_declaration_leaves(v) for v in node.values()) if node else 1
    if isinstance(node, list):
        return sum(_declaration_leaves(v) for v in node) if node else 1
    return 1


def draft_proposal(files):
    """Issue #1186 part 2: (proposal record, draft requirements.md text, drafter notes) drafted from `files`, the bundle as collected
    and withheld in the runner (`action.withhold.apply` has already replaced every SQL literal in the snapshot's policy
    expressions but a `current_setting(` setting name, so the proposal holds only what the upload holds); None when there is no catalog snapshot or the
    collector's sidecar names no server major the drafter reads. Nothing here is sent anywhere."""
    snap, side = files.get(PROPOSAL_SNAPSHOT), files.get(PROPOSAL_SIDECAR)
    if snap is None or side is None:
        return None
    try:
        snapshot = json.loads(bytes(snap).decode('utf-8'))
        major = int(str(json.loads(bytes(side).decode('utf-8'))['server']['server_version_num'])) // 10000
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    dp = _proposal_module()
    try:
        record, notes = dp.propose_with_notes(snapshot, major=major, major_source=PROPOSAL_MAJOR_SOURCE)
    except ValueError:                       # a major outside 14..18, or a snapshot that is not an object
        return None
    return record, dp.requirements_draft(record, notes), notes


def checkout_declaration(top, cap):
    """Issue #2435: the bytes of the checkout's declaration under `top`, at most `cap` + 1 of them (the bundle limits
    refuse more); None when it or `.assure/` is absent. Issue #2927: `.assure/postgresql-declared-model.json` is read
    first and `.assure/declaration.json` (where a #2435 proposal was merged) second."""
    got = checkout_declaration_at(top, cap)
    return None if got is None else got[1]


def _json_object(data):
    """`data` (committed bytes) parsed as a UTF-8 JSON object; None for anything else."""
    try:
        value = json.loads(bytes(data).decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def _same_json(data, value):
    """Issue #3153: whether `data` (committed bytes) parses as UTF-8 JSON equal to `value`; False for anything else."""
    try:
        return json.loads(bytes(data).decode('utf-8')) == value
    except (UnicodeDecodeError, ValueError, RecursionError):
        return False


def _pointer_key(key):
    return str(key).replace('~', '~0').replace('/', '~1')


def _is_reading(sources, at):
    """Whether the drafter read the value at pointer `at` (every source on it, above it or under it names where it
    was read): a `default:` or `unread` source is not a reading."""
    rows = [v for k, v in sources.items() if k == at or k.startswith(at + '/') or at.startswith(k + '/')]
    return bool(rows) and all(isinstance(v, str) and v != 'unread' and not v.startswith('default:') for v in rows)


def kept_merge(committed, drafted, sources):
    """(merged, added, changed) for a committed declaration and this run's draft: `merged` is `committed` with every
    key it lacks (at any object depth) taken from `drafted`; `added` names those keys' pointers; `changed` is
    [(pointer, committed value, read value)] for each committed value the draft read differently. A committed value is
    never replaced."""
    added, changed = [], []

    def walk(c, d, at):
        if isinstance(c, dict) and isinstance(d, dict):
            out = dict(c)
            for k, v in d.items():
                p = at + '/' + _pointer_key(k)
                if k in c:
                    out[k] = walk(c[k], v, p)
                else:
                    out[k] = v
                    added.append(p)
            return out
        if c != d and _is_reading(sources, at):
            changed.append((at, c, d))
        return c
    merged = walk(committed, drafted, '')
    return dict(sorted(merged.items())), added, changed


def _span(text):
    """`text` as one Markdown code span (shown literally: no link, no HTML), on one line, bounded."""
    text = re.sub(r'[`\r\n\t]', ' ', str(text))
    return '`%s`' % (text if len(text) <= 2 * KEPT_SCALAR_CAP else text[:2 * KEPT_SCALAR_CAP] + '...')


def kept_lines(rel, changed, sources):
    """The fields-to-confirm lines for committed values this run read differently; [] when there are none. Refs #4454
    r2 HIGH-1: a line names the field and where it was read, never a value: this run's reading is drafted before the
    withholding and the committed value is the customer's, so either can be a literal of their policies."""
    if not changed:
        return []
    rows = []
    for at, _mine, _read in changed:
        where = sources.get(at) or next((v for k, v in sorted(sources.items()) if k.startswith(at + '/')), '')
        rows.append('- %s: your committed value is kept; this run read a different value%s' % (
            _span(at), ' (read at %s)' % _span(where) if where else ''))
    return [KEPT_HEAD % (rel, len(changed)), ''] + rows


def _foreign_schema(data):
    """Issue #3861: the `schema` string of `data` (committed bytes) when it parses as a UTF-8 JSON object whose `schema`
    is a string other than POSTGRESQL_DECLARATION_SCHEMAS; None for anything else (no `schema`, a legacy declaration,
    `assure.declare`; not an object; not JSON), which is read as before."""
    try:
        doc = json.loads(bytes(data).decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None
    schema = doc.get('schema') if isinstance(doc, dict) else None
    return schema if isinstance(schema, str) and schema not in POSTGRESQL_DECLARATION_SCHEMAS else None


def checkout_declaration_at(top, cap, skip_links=False, passed=None):
    """(rel, bytes) of the first of DECLARED_CHECKOUT_PATH and `.assure/declaration.json` present under `top`; None
    when neither is. `bad_input` for a link, a linked `.assure/`, a file that is not regular, or one that cannot be
    read: a present declaration is never drafted over. Issue #3153 (#2249): with `skip_links` (the observed profile's
    intent flow) a link at either path is not committed intent and is passed over, as if absent. Issue #3861: a
    `.assure/declaration.json` whose `schema` is another profile's (`_foreign_schema`, e.g. python-auth's) is not
    PostgreSQL intent and is passed over, as if absent; (rel, schema) is appended to `passed` when given."""
    for rel in (DECLARED_CHECKOUT_PATH, declaration_draft.CHECKOUT_PATH):
        try:
            data = repository_manifest.checkout_file_bytes(top, rel, cap, prefix=True, skip_leaf_link=skip_links)
        except Refusal as exc:
            if rel == DECLARED_CHECKOUT_PATH and exc.detail.get('component') == '.assure':
                continue                             # a linked `.assure/` is refused as #2435 named it, below
            raise
        if data is not None:
            schema = _foreign_schema(data) if rel == declaration_draft.CHECKOUT_PATH else None
            if schema is None:
                return rel, data
            if passed is not None:
                passed.append((rel, schema))
    return None


def jsonb_opt_in(top, cap):
    """Issue #6339: does the checkout's PostgreSQL declaration name `jsonb_schema` as an object?
    Read before the collector, it decides only the rf34 collector's --jsonb-schema (and so the schema inventory). It
    refuses nothing, names no passed-over file and keeps no bytes: the declaration sent is read after the collection,
    as on main, and a present one that cannot be read is refused there (`pg_declare`)."""
    try:
        got = checkout_declaration_at(top, cap)
        config = json.loads(got[1]) if got is not None else None
    except (Refusal, OSError, ValueError, TypeError):
        return False
    return isinstance(config, dict) and isinstance(config.get('jsonb_schema'), dict)


# issue #2928: the declared profile an observed profile's run also checks when intent is committed in the checkout
OBSERVED_DECLARED = {'postgresql-observed-baseline': DECLARED_PROFILE}
DECIDED = ('holds', 'fails', 'deviates')
BOTH_LINE = ('decided %(n)d of %(m)d rows across both readings (%(observed)s %(a)d of %(b)d; %(declared)s %(c)d of '
             '%(d)d, with `%(intent)s`)')


# REFUTATION-r3 HIGH-1: the fail-on words the declared profile accepts (`serve.envelope.listed_fail_on_words` of its row;
# the public tree ships no profile row, so a test holds the two equal)
DECLARED_FAIL_ON = ('fails', 'representation', 'missing_method', 'missing_premise', 'not_evaluated', 'not_collected',
                    'unresolved-security', 'never')


def declared_fail_on(text):
    """The observed run's fail-on for the declared check: `never` alone as given, else only the words the declared
    profile accepts (an observed-only word such as `deviates` is dropped, never sent to be refused); None (the default,
    `fails`) when none is left or nothing was given. The declared reading's exit is informational either way."""
    if not isinstance(text, str):
        return None
    words = [w.strip().lower() for w in text.split(',') if w.strip()]
    if words == ['never']:
        return 'never'
    return ','.join(w for w in words if w in DECLARED_FAIL_ON and w != 'never') or None


def _decided(verdict):
    """{row id: decided} for the verdict's rows that carry an id; decided is holds, fails or deviates, and never a row
    the checker kept on a machine it reports refused (`render.kept_on_refused`: every surface reads it not observed)."""
    out = {}
    for row in verdict.get('rows') or ():
        if isinstance(row, dict) and isinstance(row.get('id'), str):
            out[row['id']] = out.get(row['id'], False) or (row.get('status') in DECIDED
                                                            and not render.kept_on_refused(verdict, row))
    return out


def both_readings_line(observed, declared, intent):
    """Issue #2928: the first line of a run that read committed intent; N counts ids decided in either verdict, M the
    union of ids, so N >= c."""
    o, d = _decided(observed), _decided(declared)
    union = set(o) | set(d)
    return BOTH_LINE % {'n': sum(1 for k in union if o.get(k) or d.get(k)), 'm': len(union),
                        'observed': _pid(observed), 'a': sum(o.values()), 'b': len(o),
                        'declared': _pid(declared), 'c': sum(d.values()), 'd': len(d), 'intent': intent}


def _pid(verdict):
    pid = verdict.get('profile')
    return pid if isinstance(pid, str) and re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,63}', pid) else 'an unnamed profile'


def demote_headings(md):
    """Each markdown heading one level deeper (`##` to `###`), no further."""
    return re.sub(r'(?m)^(#{1,5}) ', r'#\1 ', md)


def declared_markdown(declared, profile, intent, charged_two):
    """Issue #2928: the "Declared reading" section; a Refusal is "not measured (<reason>)", never a count."""
    head = '\n### Declared reading (%s, with `%s`)\n\n' % (profile, intent)
    if isinstance(declared, Refusal):
        return head + 'declared reading: not measured (%s).\n' % render.esc(declared.reason)
    note = ('This reading is informational: the verdict file, the outputs and the exit stay the observed reading\'s '
            'until you set `profile: %s`.' % profile)
    if charged_two:
        note += ' This run submitted two checks: two checks charged.'
    return head + note + '\n\n' + demote_headings(render.summary_markdown(declared))


def _raw_bounded(raw, name, cap):
    """`raw`/`name`'s bytes when it is a regular file of at most `cap` bytes, else None (the bundle refuses it)."""
    try:
        st = os.lstat(raw / name)
        if not stat.S_ISREG(st.st_mode) or st.st_size > cap:
            return None
        return (raw / name).read_bytes()
    except OSError:
        return None


def proposal_counts(record, verdict):
    """{leaves, confirm, rows}: the proposed declaration's leaves (schema and the seven flags aside), the keys its
    `confirm` list names, and the verdict's rows with an id whose status is needs_intent."""
    decl = record.get('declaration') or {}
    leaves = sum(_declaration_leaves(v) for k, v in decl.items() if k != 'schema' and k not in FLAGS)
    rows = sum(1 for r in verdict.get('rows') or () if isinstance(r, dict) and r.get('id') is not None
               and r.get('status') == 'needs_intent')
    return {'leaves': leaves, 'confirm': len(record.get('confirm') or ()), 'rows': rows}


def run_artifacts_url(env):
    """Issue #2892: `<server>/<repo>/actions/runs/<run id>#artifacts` when GITHUB_SERVER_URL, GITHUB_REPOSITORY and
    GITHUB_RUN_ID each look like that URL part (an http(s) origin, owner/name, digits); None otherwise."""
    server, repo, run_id = (str(env.get(k) or '').strip() for k in ('GITHUB_SERVER_URL', 'GITHUB_REPOSITORY',
                                                                     'GITHUB_RUN_ID'))
    if not (_RUN_SERVER.fullmatch(server.rstrip('/')) and _RUN_REPOSITORY.fullmatch(repo) and _RUN_ID.fullmatch(run_id)):
        return None
    return '%s/%s/actions/runs/%s#artifacts' % (server.rstrip('/'), repo, run_id)


def proposal_markdown(counts, artifacts_url=None, proposed=False):
    """The job summary's short section for a written proposal: fixed words and three counts, no customer text; with
    `artifacts_url` (`run_artifacts_url`), one more line naming the run artifact the draft is uploaded as; with
    `proposed` (issue #2934: the pull request exists) it no longer says a proposal changes no reading."""
    files = PROPOSAL_FILES_LINE % {'proposal': PROPOSAL_FILE, 'draft': REQUIREMENTS_DRAFT_FILE}
    if proposed:
        files = files[:-len(PROPOSAL_NO_READING)] + PROPOSAL_UNCHANGED
    if artifacts_url is not None:
        files += '\n\n' + PROPOSAL_ARTIFACT_LINE % {'draft': REQUIREMENTS_DRAFT_FILE,
                                                    'artifact': REQUIREMENTS_DRAFT_ARTIFACT, 'url': artifacts_url}
    return '\n### Declaration proposal\n\n%s %s\n' % ((PROPOSED_LINE if proposed else PROPOSAL_LINE) % counts, files)


def drafted_top_action(text):
    """Issue #3267: `text` with each needs_intent top action ("— top action: state it in requirements.md") read as
    DRAFTED_TOP_ACTION; any other text unchanged. Called only when the run drafted requirements."""
    return text.replace(_NEEDS_INTENT_TOP, ' — top action: ' + DRAFTED_TOP_ACTION) if isinstance(text, str) else text


def write_proposal(verdict, files, directory, say, artifacts_url=None, proposed=False):
    """On a postgresql-observed-baseline verdict: PROPOSAL_FILE and REQUIREMENTS_DRAFT_FILE written in `directory`
    (beside the verdict file) from `files`, and the summary section (`proposal_markdown`, with `artifacts_url`)
    returned; '' on any other profile, when nothing could be drafted, or when a file could not be written (one
    `::warning`, class name only). The verdict file and the exit never change; the caller adds the
    `requirements-draft` output only when a section came back (issue #2892)."""
    if not isinstance(verdict, dict) or verdict.get('profile') != PROPOSAL_PROFILE or not isinstance(files, dict):
        return ''
    try:
        drafted = draft_proposal(files)
        if drafted is None:
            return ''
        record, text, notes = drafted
        counts = proposal_counts(record, verdict)
        _write_file(directory / PROPOSAL_FILE,
                    (json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'))
        # Ready-to-edit starter: the proposal record's withheld declaration, never invented intent (STARTER_LINE: restore literals)
        _write_file(directory / render.pg_nextsteps.STARTER_FILE,
                    (json.dumps(record['declaration'], indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'))
        _write_file(directory / REQUIREMENTS_DRAFT_FILE, text.encode('utf-8'))
        snap = hashlib.sha256(bytes(files[PROPOSAL_SNAPSHOT])).hexdigest()
        companion = _proposal_module().typed_companion(record, text, PROPOSAL_SNAPSHOT + ' sha256:' + snap, notes)
        _write_file(directory / REQUIREMENTS_TYPED_FILE,
                    (json.dumps(companion, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'))
    except Exception as w:  # the class name only, never a value
        say('::warning title=Assure::%s' % _cmd_data('the declaration proposal could not be written (%s)'
                                                     % type(w).__name__))
        return ''
    starter = render.pg_nextsteps.STARTER_LINE + '\n' if render.pg_nextsteps.declared_model_lines(verdict) else ''
    return proposal_markdown(counts, artifacts_url, proposed) + '\n' + starter       # NEXT-STEP-MENDS-1: the road


def _scratch(env):
    temp_root = env.get('RUNNER_TEMP') or None
    if temp_root and not os.path.isdir(temp_root):
        temp_root = None
    return Path(tempfile.mkdtemp(prefix='assure-', dir=temp_root))


# issue #6339: the job summary line when the checkout lacks the pull request head the schema
# inventory is read at.
INVENTORY_MISSING_COMMIT = ('JSON Schema inventory: not sent. The checkout does not hold the pull request head commit %s '
                            'and Assure fetches nothing, so JSONB-SCHEMA-1 reads not established.')
_FEEDBACK_INPUT_MESSAGES = {
    'check_id': 'Feedback needs the server check id; run with mode: api and let the check finish before sending feedback.',
    'input_bytes': 'The feedback input exceeds %d bytes; shorten the inline JSON or file contents and send feedback again.'
                   % FEEDBACK_BODY_BYTES,
    'body_bytes': 'The feedback body, including the server check id, exceeds %d bytes; shorten the note and send feedback again.'
                  % FEEDBACK_BODY_BYTES,
    'json_bounds': 'The feedback JSON exceeds its nesting limit of %d; reduce the nested objects or arrays and send feedback again.'
                   % FEEDBACK_LIMITS.json_depth,
    'shape': 'The feedback body must be one JSON object or a list of 1 to %d objects; send one object or shorten the list.'
             % FEEDBACK_LIST_NOTES,
    'file': 'The feedback file cannot be read as a regular JSON file; provide a readable regular file or inline UTF-8 JSON.',
    'secret': 'The feedback input contains a known secret; remove keys, tokens or passwords from the note and send feedback again.',
    'invalid': 'The feedback input is invalid; send valid UTF-8 JSON containing one object or a list of 1 to %d objects.'
               % FEEDBACK_LIST_NOTES,
}


def _feedback_input_refusal(outcome, fault):
    """A closed local tag, never a parser message, path or input value (#5484)."""
    return Refusal(outcome, 'the feedback input is invalid', feedback_fault=fault)


def _feedback_note(text, cwd, check_id, secrets_to_refuse=()):
    """Bounded JSON string or plain regular-file path; input values are never shown.

    Issue #5569: one object returns one note; a list of 1 to 10 objects returns the list, each note checked as one is.

    Object/array/quoted/numeric/literal-looking inputs are JSON, including malformed JSON. A caller can name a file
    with such a name explicitly as ./name. Field validation remains the server's; only transport bounds live here.
    """
    try:
        raw_text = str(text)
        text = raw_text.strip()
        if len(raw_text.encode('utf-8')) > FEEDBACK_BODY_BYTES:
            raise _feedback_input_refusal('oversize_input', 'input_bytes')
        inline = text[:1] in ('{', '[', '"', '-') or text[:1].isdigit() \
            or re.match(r'^(?:true|false|null|NaN|Infinity)(?:\b|$)', text) is not None
        if inline:
            data = raw_text.encode('utf-8')
        else:
            if _CONTROL.search(raw_text):
                raise _feedback_input_refusal('bad_input', 'file')
            path = Path(text) if Path(text).is_absolute() else Path(cwd) / text
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_NONBLOCK', 0))
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise _feedback_input_refusal('bad_input', 'file')
                chunks, remaining = [], FEEDBACK_BODY_BYTES + 1
                while remaining:
                    part = os.read(fd, remaining)
                    if not part:
                        break
                    chunks.append(part)
                    remaining -= len(part)
                data = b''.join(chunks)
            finally:
                os.close(fd)
        if len(data) > FEEDBACK_BODY_BYTES:
            raise _feedback_input_refusal('oversize_input', 'input_bytes')
        try:
            parsed = bundle.parse_json(data, FEEDBACK_LIMITS)
        except Refusal as e:
            raise _feedback_input_refusal(e.outcome, 'json_bounds' if e.outcome == 'oversize_input' else 'invalid') from None
        notes = parsed if isinstance(parsed, list) else [parsed]
        if not 1 <= len(notes) <= FEEDBACK_LIST_NOTES or not all(isinstance(note, dict) for note in notes):
            raise _feedback_input_refusal('bad_input', 'shape')

        def contains_secret(value):
            if isinstance(value, str):
                return any(secret in value for secret in secrets_to_refuse if secret)
            if isinstance(value, dict):
                return any(contains_secret(k) or contains_secret(v) for k, v in value.items())
            if isinstance(value, list):
                return any(contains_secret(v) for v in value)
            return False

        for note in notes:                        # every note is checked before any is posted
            if contains_secret(note):
                raise _feedback_input_refusal('bad_input', 'secret')
            if check_id is None:                  # issue #6269: mode feedback sends no server check id
                note.pop('check_id', None)
            else:
                note['check_id'] = check_id
            encoded = json.dumps(note, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
            if len(encoded) > FEEDBACK_BODY_BYTES:
                raise _feedback_input_refusal('oversize_input', 'body_bytes')
        return notes if isinstance(parsed, list) else notes[0]
    except Refusal as e:
        fault = e.detail.get('feedback_fault')
        fault = fault if isinstance(fault, str) and fault in _FEEDBACK_INPUT_MESSAGES else 'invalid'
        raise _feedback_input_refusal(e.outcome, fault) from None
    except OSError:
        raise _feedback_input_refusal('bad_input', 'file') from None
    except (ValueError, UnicodeError):
        raise _feedback_input_refusal('bad_input', 'invalid') from None


def main(env=None, *, root, argv=None, stdout=None, load_checker=None, pin_path=None, collector_dir=None, collector_sha256=_FROZEN,
         psql='psql', mysql='mysql', collect_timeout=None, check_timeout=60, limits=None, cwd=None, client_factory=None) -> int:
    """Run one check as the Action; return the exit code. `load_checker`, `pin_path`, `collector_dir`,
    `collector_sha256`, `psql`, `limits` and `client_factory(base_url, api_key) -> Client` are test seams; production
    passes none of them. `argv` (issue #1953): each `--<input> VALUE` sets its INPUT_* name over `env` before any
    input is read; an unknown or secret flag is `bad_input`."""
    out = stdout if stdout is not None else sys.stdout

    def say(line):
        out.write(line + '\n')
        out.flush()

    flags, argv_error = argv_inputs(argv or ())
    env = {**dict(env or {}), **flags}
    cwd = cwd or os.getcwd()
    check_id = secrets.token_hex(16)
    raw_key = str(env.get('INPUT_API_KEY') or env.get('ASSURE_API_KEY') or '')
    if not raw_key.strip() and env.get('GITHUB_ACTIONS') != 'true' and not env.get('ACTIONS_ID_TOKEN_REQUEST_URL') \
            and (env.get('HOME') or env.get('XDG_CONFIG_HOME')):
        raw_key = client_mod.resolve_api_key(env) or ''
    conn_text = str(env.get('INPUT_CONNECTION') or '')
    id_key = str(env.get('INPUT_IDENTITY_KEY') or '')
    pasted = (id_key, id_key.strip()) if id_key.strip() not in ('', http_identity.KEY_SOURCE) else ()
    # MySQL: the password is masked FIRST, before the URI that embeds it; extract it early with a lightweight match
    conn_password = ()
    _conn_masked = conn_text.strip()
    if _conn_masked.lower().startswith('mysql'):
        try:
            from action import collect as _c
            if _c.is_mysql_connection(conn_text):
                _parsed = _c.parse_mysql_connection(conn_text)
                conn_password = tuple(_parsed.secrets)
                _t = _conn_masked
                for _s in conn_password:
                    _t = _t.replace(_s, '***')
                _conn_masked = _t
        except Exception:
            pass
    first = [v for v in dict.fromkeys(conn_password + (raw_key, raw_key.strip(), _conn_masked) + pasted) if v]
    # serve-060 (dogfood INC 3372): `::add-mask::` is a GitHub runner command; printed anywhere else it shows the
    # secret it was meant to hide. Emit it only on a GitHub runner; the scrub below still keeps every value out of output.
    on_runner = env.get('GITHUB_ACTIONS') == 'true'          # the exact value GitHub sets on its runners
    feedback_known_secrets = list(first) + [v for v in (str(env.get('GITHUB_TOKEN') or ''),) if v]
    for v in first:                                    # before anything else is printed
        if on_runner:
            say(_mask(v))
    scrub = _Scrub(first)
    scrub.add([str(env.get('GITHUB_TOKEN') or '')])   # serve-102 r2: the workflow token, never printed (GitHub masks it)

    def protect(value):
        """Issue #1263: a secret learnt during the run is masked (on a runner) and scrubbed before any use."""
        if on_runner:
            say(_mask(value))
        scrub.add((value,))
        feedback_known_secrets.append(value)

    def oidc_sign_in(url):
        """Issue #1263: no api-key. With ACTIONS_ID_TOKEN_REQUEST_URL and _TOKEN set (the job has `id-token: write`),
        ask GitHub for this job's OIDC token with audience "assure" and exchange it at POST /v1/auth/oidc for a key
        that lives for this run; the key is masked before any use. Without them, `bad_input` naming the line to add."""
        req_url = str(env.get('ACTIONS_ID_TOKEN_REQUEST_URL') or '').strip()
        req_token = str(env.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN') or '').strip()
        if not req_url or not req_token:
            raise Refusal('bad_input', NO_CREDENTIAL_REASON)
        protect(req_token)
        proof = client_mod.request_oidc_token(req_url, req_token, audience=client_mod.OIDC_AUDIENCE)
        protect(proof)
        got = Client(url, None, sign_in=True).exchange_oidc(proof)
        protect(got['key'])
        state['oidc'] = {'account_id': got['account_id'], 'expires_at': got['expires_at']}
        say(OIDC_LINE % (_cmd_data(got['account_id']), _cmd_data(got['expires_at'])))
        return got['key']
    out_text, out_path, out_error = _output_path(env, cwd)
    state = {'mode': None, 'profile': None, 'scratch': None, 'withheld': None, 'session': [], 'report_on': False,
             'report': None,
             'report_url': '', 'allow_overage': False, 'requirements_notice': None, 'fresh_check': False,
             'compile_requirements': True, 'draft': None, 'draft_client': None,     # issue #7018: drafts a first run
             'proposed': False, 'proposal_number': None, 'files': None,
             'goals': [], 'pg_proposal': None, 'observed_raw': None, 'pg_checkout': None, 'pg_checkout_rel': None,
             'requirements_text': [], 'tree': None, 'declared': None, 'kept_md': '', 'declared_accepted': False,
             'foreign_passed': None, 'foreign_named': False, 'declaration_context': None, 'pg_inventory': None,
             'no_checkout': False, 'no_checkout_named': False, 'shadow': None}      # issue #7373

    def finish_feedback():
        """After the primary file, summary and outputs: a feedback fault can change none of them."""
        if state['mode'] != 'api':
            return
        text = env.get('INPUT_FEEDBACK')
        if text is None or not str(text).strip():
            return

        def annotate(level, message):
            try:
                say('::%s title=Assure feedback::%s' % (level, _cmd_data(message)))
            except Exception:
                pass                              # even a secondary output fault preserves the primary result

        try:
            candidates = (state.get('server_check_id'), state.get('feedback_server_check_id'),
                          getattr(state.get('client'), '_feedback_check_id', None))
            cid = next((candidate for candidate in candidates
                        if isinstance(candidate, str) and CHECK_ID_RE.fullmatch(candidate)), None)
            if cid is None:
                raise _feedback_input_refusal('bad_input', 'check_id')
            read = _feedback_note(text, cwd, cid, feedback_known_secrets)
        except Refusal as e:
            outcome = e.outcome if e.outcome in OUTCOMES else 'api_error'
            read, lines = None, ['Feedback: %s; note not confirmed.' % outcome]
            fault = e.detail.get('feedback_fault')
            message = _FEEDBACK_INPUT_MESSAGES.get(fault, _FEEDBACK_INPUT_MESSAGES['invalid']) \
                if isinstance(fault, str) else _FEEDBACK_INPUT_MESSAGES['invalid']
            annotate('error', message)
        except Exception:
            read, lines = None, ['Feedback: api_error; note not confirmed.']
            annotate('error', _FEEDBACK_INPUT_MESSAGES['invalid'])
        notes, receipts = [], []
        if read is not None:
            notes = read if isinstance(read, list) else [read]
            lines, receipts, _ = send_feedback(notes, isinstance(read, list), annotate)
        try:
            _append(env.get('GITHUB_STEP_SUMMARY'), ''.join('\n' + line + '\n' for line in lines))
        except Exception:
            pass                                  # no secondary warning, value, path or exception text
        feedback_outputs(notes, receipts)

    def send_feedback(notes, listed, annotate):
        """Issue #5569: notes go in order, one exchange each, and the first delivery failure stops the rest. Issue #6269:
        shared by api mode and feedback mode; (summary lines, receipts, the Refusal that stopped them or None)."""
        lines, receipts, stopped = [], [], None
        for note in notes:
            try:
                receipt = state['client'].feedback(note)
                lines.append('Feedback: accepted; id %s; duplicate %s'
                             % (receipt['id'], str(receipt['duplicate']).lower()))
                receipts.append({'id': receipt['id'], 'duplicate': receipt['duplicate'], 'kind': receipt['kind']})
            except Refusal as e:
                outcome = e.outcome if e.outcome in OUTCOMES else 'api_error'
                lines.append('Feedback: %s; note not confirmed.' % outcome)
                annotate('warning', lines[-1])
                stopped = e if outcome == e.outcome else Refusal(outcome, 'the feedback note was not confirmed')
                break
            except Exception as e:
                lines.append('Feedback: api_error; note not confirmed.')
                annotate('warning', lines[-1])
                stopped = Refusal('api_error', 'the feedback note was not confirmed (%s)' % type(e).__name__)
                break
        if listed:
            lines.append('Feedback: %d of %d notes confirmed.' % (len(receipts), len(notes)))
        return lines, receipts, stopped

    def feedback_outputs(notes, receipts):
        # issue #6268: the validated receipts (never the note text) as step outputs and a file beside the verdict file
        try:
            _write_file(out_path.with_name(out_path.name + FEEDBACK_RECEIPTS_SUFFIX), bundle.dumps(
                {'schema': FEEDBACK_RECEIPTS_SCHEMA, 'receipts': receipts, 'confirmed': len(receipts),
                 'notes': len(notes)}))
            receipts_text = str(Path(out_text).parent / (Path(out_text).name + FEEDBACK_RECEIPTS_SUFFIX))
        except Exception:
            receipts_text = ''
        try:
            _append(env.get('GITHUB_OUTPUT'), 'feedback-ids=%s\nfeedback-confirmed=%d\nfeedback-receipts=%s\n'
                    % (','.join(r['id'] for r in receipts), len(receipts), receipts_text))
        except Exception:
            pass                                  # no secondary warning, value, path or exception text

    def outputs(outcome, code, extra='', verdict=None, lint_colour=None):
        if lint_colour is not None:               # serve-043: a lint answer is green with no findings, else red
            colour, n = lint_colour, ''
        elif state['mode'] == 'feedback' and code == 0:      # issue #6269: every note confirmed, no check was run
            colour, n = 'green', ''
        elif verdict is None:                     # serve-016: a failure is red for bad input, yellow otherwise
            colour, n = ('red' if code == 2 else 'yellow'), ''
        else:
            colour = verdict.get('colour') if verdict.get('colour') in render.COLOURS else ''
            n = str(len(verdict['not_established'])) if isinstance(verdict.get('not_established'), list) else ''
            counts = render.requirement_counts(verdict)          # serve-019: only when requirements were sent
            if counts is not None:
                extra = 'requirements-not-established=%d\nrequirements-disproven=%d\n%s' % (
                    counts['not_established'], counts['disproven'], extra)
        try:
            _append(env.get('GITHUB_OUTPUT'), 'verdict-path=%s\noutcome=%s\nexit-code=%d\ncolour=%s\nnot-established=%s\n%s'
                    % (out_text, outcome, code, colour, n, extra))
        except OSError as w:
            say('::warning title=Assure::%s' % _cmd_data('the step outputs could not be written (%s)' % type(w).__name__))

    def failed(e):
        if e.detail.get('answered') in ('check', 'poll'):
            cid = e.detail.get('check_id') or e.detail.get('sent_check_id')
            if isinstance(cid, str) and CHECK_ID_RE.fullmatch(cid):
                state['feedback_server_check_id'] = cid
        e = scrub.refusal(e)
        code = e.detail.pop('exit_code', None) or (e.exit if e.exit is not None else 3)
        code = code if type(code) is int and 1 <= code <= 125 else 3
        server_cid = state.get('server_check_id')
        if 'check_id' not in e.detail and isinstance(server_cid, str) and CHECK_ID_RE.fullmatch(server_cid):
            e.detail['check_id'] = server_cid          # a verdict came back, so the check reached the server
        cid = e.detail.get('check_id') or e.detail.get('sent_check_id')    # a refused poll: the id from the 202
        reached = state['mode'] == 'api' and any(isinstance(c, str) and CHECK_ID_RE.fullmatch(c) for c in (
            cid, server_cid, getattr(state.get('client'), '_feedback_check_id', None)))   # issue #1103: a 202 came
        doc = failure_envelope(cid if isinstance(cid, str) and CHECK_ID_RE.fullmatch(cid) else check_id, e,
                               charged=None if reached else False)
        try:
            _write_file(out_path, bundle.dumps(doc))
        except (OSError, ValueError) as w:
            say('::error title=Assure::%s' % _cmd_data('the failure file could not be written (%s)' % type(w).__name__))
        d = state['draft']                        # a check refused on a partial draft: propose it and name its gaps
        express_draft = d is not None and d.get('profile') in declaration_draft.JS_STACKS
        partial = d is not None and d['record'] is not None and e.outcome == 'profile_refused' and \
            e.detail.get('kind') == 'declaration_invalid'
        unread = declaration_draft.unread_refused(d['data'], e.detail) if partial and not express_draft else ()
        # field only while the refusal names it; a draft that left out only such fields is still proposed, with a step
        # naming none of them (REFUTATION-r5 MEDIUM-2)
        step, decl_line, decl_md, decl_out = '', '', '', ''
        context = state.get('declaration_context') or {}
        identity = identity_required_step(e.detail, stack=context.get('stack'), path=context.get('rel')) \
            if e.outcome == 'profile_refused' else None
        if express_draft:
            try:
                decl_line, decl_md, decl_out = declaration_note()
            except Exception as w:
                say('::warning title=Assure declaration::%s' % _cmd_data(
                    'the draft could not be proposed (%s)' % type(w).__name__))
        elif identity is not None:
            if partial:
                try:
                    decl_line, decl_md, decl_out = declaration_note()
                except Exception as w:
                    say('::warning title=Assure declaration::%s' % _cmd_data(
                        'the draft could not be proposed (%s)' % type(w).__name__))
            step = identity_required_step(e.detail, stack=context.get('stack'), path=context.get('rel'),
                draft=partial, proposed=bool(state['proposed']),
                number=state.get('proposal_number'))
        elif unread or partial and declaration_draft.unread_defaulted(d['data']):
            try:
                decl_line, decl_md, decl_out = declaration_note()
            except Exception as w:  # the class name only, never a value; the refusal stands as it is
                say('::warning title=Assure declaration::%s' % _cmd_data(
                    'the draft could not be proposed (%s)' % type(w).__name__))
            step = declaration_draft.next_step(unread, d['rel'],
                                               proposed=bool(decl_line) and 'not proposed' not in decl_line,
                                               number=state.get('proposal_number'))
        # issue #3118: with the next step shown, the customer reads it alone; the raw reason (a declaration pointer) and
        # its 'What to do' stay in the failure file and the outcome, never in the summary or the annotation
        # Human renderers may use the caller's known stack when an older API
        # omitted it. The stored failure and feedback/output data stay canonical.
        display_doc = doc
        if identity is not None and context.get('stack') in ('python/django', 'python/fastapi'):
            display_doc = dict(doc, detail=dict(doc['detail'], declared_stack=context['stack']))
        failure = render.failure_markdown(display_doc, reason=not step)
        # issue #6383: a refused run after collection also says what it withheld and why the
        # requirements text was not sent, as the verdict path does; both go before the failure's last line, so the first
        # line stays the reason and the last line stays "Check <id>." or the refusal line
        held = withhold.summary_markdown(state['withheld']) if state['withheld'] is not None else ''
        if state['requirements_notice']:
            held += '\n' + render.esc(state['requirements_notice']) + '\n'
        if held:
            head, last = failure.rstrip('\n').rsplit('\n', 1)
            failure = head + '\n' + held + '\n' + last + '\n'
        summary_step = render.esc(step, max(render.CAP, len(step))) if identity is not None else step
        summary = ('## Assure: next step\n\n%s\n\n' % summary_step if step else '') + failure + decl_md
        try:
            _append(env.get('GITHUB_STEP_SUMMARY'), summary)
        except OSError:
            pass
        if decl_line:
            say(decl_line)
        if state['mode'] not in ('lint', 'feedback'):      # issue #6269: feedback mode posts no comment; assure-on-itself-001 (requirements.md A2): the refusal on the pull request too
            try:                         # never changes the failure file or the exit; pr_comment types its own faults
                named = requirements_named(env) not in ('', NONE_SENTINEL)   # issue #2174: the default too
                text, commit = (state['requirements_text'] or [None])[0], _head_commit(env)
                body = None if step else _timeout_review(display_doc, text, commit)
                if body is None:
                    body = _refusal_review(display_doc, text, step, commit, named)
                pr_comment(None, body=body.split('\n', 1)[1].rstrip('\n'))
            except Exception as w:  # the class name only, never a value (a refusal before the comment step exists)
                say('::warning title=Assure comment::%s' % _cmd_data(
                    'the pull request comment failed unexpectedly (%s)' % type(w).__name__))
        say('::error title=%s::%s' % (_cmd_prop('Assure %s' % e.outcome), _cmd_data(
            '%s: %s' % (e.outcome, step or e.reason), cap=None if step else 300)))
        name_passed()
        name_no_checkout()
        outputs(e.outcome, code, decl_out)
        finish_feedback()
        return code

    def connection(collect):
        """Parse the connection (when set) and mask its secrets; (conn, deferred Refusal or None, is_mysql)."""
        if not conn_text.strip():
            return None, None, False
        is_mysql = collect.is_mysql_connection(conn_text)
        try:
            conn = collect.parse_mysql_connection(conn_text) if is_mysql else collect.parse_connection(conn_text)
        except Refusal as e:
            return None, e, is_mysql
        for line in collect.mask_commands(conn, conn_text):
            if on_runner and line not in (_mask(v) for v in first):
                say(line)
        scrub.add(conn.secrets)
        feedback_known_secrets.extend(conn.secrets)
        return conn, None, is_mysql

    def collect_kw(collect, inputs):
        return dict(role=inputs['role'], privileges=inputs['privileges'], data_dir=inputs['data_dir'],
                    extra_roots=inputs['config_dirs'], collector_dir=collector_dir,
                    frozen_sha256=collect.FROZEN_COLLECTOR_SHA256 if collector_sha256 is _FROZEN else collector_sha256,
                    psql=psql, path=env.get('PATH') or '/usr/bin:/bin',
                    timeout=collect.DEFAULT_TIMEOUT if collect_timeout is None else collect_timeout)

    def session(files):
        """The session facts the collector's sidecar records, as plain lines for the log and the job summary."""
        state['files'] = files                    # issue #1186 part 2: the bundle as collected and withheld
        state['session'] = markers.session_lines(files)
        for line in state['session']:
            say('Assure: ' + _cmd_data(line))

    def run_local():
        absent = Refusal('bad_input', 'local mode is not available in this distribution; use mode: api')
        if not os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'local_mode.py')):
            raise absent
        try:
            from action import local_mode                      # standard library only at its top
        except ImportError:
            raise absent from None
        if tuple(sys.version_info[:2]) != ENGINE_PYTHON:       # issue #6818: never the runner's other Python
            raise Refusal('bad_input', engine_python_reason())
        engine = local_mode.verify_engine_pin(root, pin_path)   # before any engine byte is imported
        state['requirements_notice'] = local_requirements_notice(env)     # REFUTATION-034 F2
        if state['requirements_notice']:
            say('::notice title=Assure requirements::%s' % _cmd_data(state['requirements_notice'], cap=None))
        if out_error is not None:
            raise out_error
        from action import collect                             # after the pin, like every local-mode import
        conn, conn_error, is_mysql = connection(collect)
        inputs = _inputs(env, conn, conn_error, collect, collector_dir, cwd, is_mysql=is_mysql)
        state['profile'] = inputs['profile']
        state['scratch'] = _scratch(env)
        if is_mysql and not inputs.get('artefacts'):
            ckw = dict(role=inputs['role'], declaration=inputs['declaration'],
                       collector_dir=collector_dir,
                       frozen_sha256=collect.FROZEN_MYSQL_COLLECTOR_SHA256 if collector_sha256 is _FROZEN
                       else collector_sha256,
                       mysql=mysql, path=env.get('PATH') or '/usr/bin:/bin',
                       timeout=collect.DEFAULT_TIMEOUT if collect_timeout is None else collect_timeout,
                       runner_env=env)
        elif inputs.get('artefacts') or inputs.get('checkout'):
            ckw = None
        else:
            ckw = collect_kw(collect, inputs)
        checkout = None
        if inputs.get('checkout'):    # issue #7018: python-auth from the checkout, read as api mode reads it
            state['draft_client'] = local_mode.LocalClient(engine, limits)
            allow = allow_list(state['draft_client'].profiles(), inputs['profile'])
            checkout = read_checkout(inputs, allow, limits if limits is not None else allow.limits)
        kernel_dir = local_mode.kernel_dir_from(env)  # the operator setting from before the script scrubbed os.environ
        held = []
        def withheld(counts):    # issue #6383 (#6398): kept as it is logged, so a check refused after collection says it too
            state['withheld'] = counts
            say(WITHHELD_LINE % {'withheld': withhold.describe(counts)})
        verdict, ignored, state['withheld'] = local_mode.run(
            engine=engine, inputs=inputs, fail_on_text=inputs['fail_on'], conn=conn, allow_partial=inputs['allow_partial'],
            collect_kw=ckw, scratch=state['scratch'], cwd=cwd,
            check_id=check_id, load_checker=load_checker, check_timeout=check_timeout, limits=limits,
            on_withheld=withheld, on_collected=session,
            is_mysql=is_mysql, root=root, on_bundle=held.append,   # issue #206: the identity producer's tree
            observe=lambda c: observed_bundle(c, inputs['profile']),   # issue #3153: proposed as in api mode
            collected=checkout, kernel_dir=kernel_dir)         # issue #7018: the checkout's bundle, already withheld

        def declared_check(pid, files, counts):  # issue #2928: the same withheld bundle, never a second pass
            work = state['scratch'] / 'declared'
            work.mkdir(mode=0o700)
            got = bundle.Collected(files=files, ignored=list(held[0].ignored), withheld=counts, records=held[0].records)
            return local_mode.run(
                engine=engine, inputs=dict(inputs, profile=pid, scope=None, scope_binding=None),
                fail_on_text=declared_fail_on(inputs['fail_on']), conn=None, allow_partial=inputs['allow_partial'],
                collect_kw=None, scratch=work, cwd=cwd, check_id=check_id, load_checker=load_checker, check_timeout=check_timeout,
                limits=limits, is_mysql=False, root=root, collected=got, kernel_dir=kernel_dir)[0]
        declared_reading(inputs['profile'], held[0] if held else None, declared_check, limits, 'checker_error',
                         lambda: local_mode.LocalClient(engine, limits).profiles())
        return dict(verdict, charged=False), ignored             # issue #1103: no API was contacted; nothing charged

    def pg_checkout_at(top, cap, skip_links=False):
        """Issue #3861: `checkout_declaration_at` for the PostgreSQL path; a `.assure/declaration.json` of another
        profile's schema it passes over is kept in state for `name_passed` (pre-check a2 (8): never said before the
        verdict's first notice)."""
        passed = []
        got = checkout_declaration_at(top, cap, skip_links=skip_links, passed=passed)
        if passed and state['foreign_passed'] is None:
            state['foreign_passed'] = passed[0]
        return got

    def name_passed():
        """Issue #3861: one FOREIGN_DECLARATION_LINE per run for the file `pg_checkout_at` passed over, said after the
        verdict's notices (or a refusal's error annotation)."""
        if state['foreign_passed'] is not None and not state['foreign_named']:
            state['foreign_named'] = True
            rel, schema = state['foreign_passed']
            say(FOREIGN_DECLARATION_LINE % {'rel': rel, 'schema': _cmd_data(schema, cap=120),
                                            'pg': POSTGRESQL_DECLARATION_SCHEMAS[0]})

    def name_no_checkout():
        """Issue #7373: one `::notice` per run, after the verdict's notices (or a refusal's error annotation), when
        `observed_draft` found a workflow token but no checkout to propose in."""
        if state['no_checkout'] and not state['no_checkout_named']:
            state['no_checkout_named'] = True
            say('::notice title=Assure declaration::%s' % _cmd_data(declaration_draft.NO_CHECKOUT, cap=None))

    def declared_reading(profile, collected, check, lim, unexpected, listing):
        """Issue #2928: on an observed profile with intent committed in the checkout, `check(declared profile, the same
        withheld files plus raw/declaration.json = the committed bytes with their literals withheld in the snapshot's
        numbering, counts)` (`withhold.with_declaration`); `state['declared']` is (profile, verdict or Refusal, the
        checkout path read), None when the profile has no declared one or nothing is committed. REFUTATION-r4 HIGH-1:
        the path named is the one `checkout_declaration_at` read (#2927's own path first). Never raises: an unreadable
        intent file or a refused or failed declared check is a typed Refusal shown in its section."""
        pid = OBSERVED_DECLARED.get(profile)
        if pid is None or collected is None:
            return
        rel = declaration_draft.CHECKOUT_PATH
        try:
            try:
                at = pg_checkout_at(Path(env.get('GITHUB_WORKSPACE') or cwd), (lim or bundle.LIMITS).file_bytes,
                                    skip_links=True)       # issue #3153: a link is never the intent
            except Refusal as e:                  # the refused file is the one its reason names
                rel = next((r for r in (DECLARED_CHECKOUT_PATH, declaration_draft.CHECKOUT_PATH)
                            if str(e.reason).startswith(r + ' ')), rel)
                raise
            if at is None:
                return
            rel, data = at
            files, counts = withhold.with_declaration(collected, data)
            say('Assure: declared check: %s' % withhold.describe(counts))
            allow = allow_list(listing(), pid)
            bundle.check_files(files, allow, lim if lim is not None else allow.limits)
            got = check(pid, files, counts)
            if not isinstance(got, dict) or got.get('schema') != VERDICT_SCHEMA:
                raise Refusal(unexpected, 'no verdict envelope')
            say('Assure: declared reading: %s, with %s' % (pid, rel))   # issue #3153: the log names it too
            state['declared_accepted'] = declared_accepted(rel, data)
        except Refusal as e:
            got = Refusal(e.outcome, scrub(e.reason))
        except Exception as e:  # typed, never a traceback; the class name only
            got = Refusal(unexpected, 'the declared check failed unexpectedly (%s)' % type(e).__name__)
        state['declared'] = (pid, got, rel)

    def declaration_at_event_commit(top, rel, data, sha):
        """Native HEAD and committed declaration bytes agree with the event's commit."""
        if not bundle.commit_ok(sha):
            return False
        head = (declaration_draft._git(top, env, 'rev-parse', '--verify', 'HEAD^{commit}') or b'').decode().strip()
        return head == sha and declaration_draft._git(top, env, 'show', 'HEAD:' + rel) == bytes(data)

    def declared_accepted(rel, data):
        """#4594/#4694: the known default branch, or a PR base with these exact declaration bytes.

        Missing default metadata on a valid scheduled/manual event needs an independent repository-default read
        joined to native checkout/commit/blob identity. Unknown identity never accepts a branch's own intent.
        """
        if not declaration_draft.is_pull_request(env):
            event = _event_doc(env, strict=True)
            if event is None:
                return False
            repository = event.get('repository')
            if 'repository' in event and not isinstance(repository, dict):
                return False
            if isinstance(repository, dict) and 'default_branch' in repository:
                default = repository['default_branch']
                if not (isinstance(default, str) and default and env.get('GITHUB_REF') == 'refs/heads/' + default):
                    return False
                if env.get('GITHUB_EVENT_NAME') not in ('issue_comment', 'workflow_run'):
                    return True
                workspace = env.get('GITHUB_WORKSPACE')
                if not isinstance(workspace, str) or not workspace:
                    return False
                try:
                    checkout = Path(workspace)
                    top = declaration_draft.toplevel(checkout, env)
                    return top is not None and top.resolve() == checkout.resolve() and declaration_at_event_commit(
                        top, rel, data, str(env.get('GITHUB_SHA') or ''))
                except (OSError, ValueError, Refusal):
                    return False
            if env.get('GITHUB_EVENT_NAME') not in ('schedule', 'workflow_dispatch'):
                return False
            repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
            sha = str(env.get('GITHUB_SHA') or '')
            token = str(env.get('GITHUB_TOKEN') or '').strip()
            workspace = env.get('GITHUB_WORKSPACE')
            if not (_REPO.fullmatch(repo) and bundle.commit_ok(sha) and token and isinstance(workspace, str) and workspace):
                return False
            try:
                checkout = Path(workspace)
                top = declaration_draft.toplevel(checkout, env)
                if top is None or top.resolve() != checkout.resolve():
                    return False
                branch = (declaration_draft._git(top, env, 'symbolic-ref', '--quiet', 'HEAD') or b'').decode().strip()
                if not branch.startswith('refs/heads/') or branch != env.get('GITHUB_REF'):
                    return False
                if not declaration_at_event_commit(top, rel, data, sha):
                    return False
                github = GitHub(_plain(env, 'GITHUB_API_URL') or None, token)
                default = declaration_draft.proposal_base(env, github, repo)
                return branch == 'refs/heads/' + default
            except (OSError, ValueError, Refusal):
                return False
        top = declaration_draft.toplevel(Path(env.get('GITHUB_WORKSPACE') or cwd), env)
        return top is not None and declaration_draft.on_base(top, rel, data, env) is True

    def goals_declared():
        """Issue #4594: (profile, verdict, path) of the declared reading the goals roll up on, or None."""
        d = state['declared']
        if d is None or not isinstance(d[1], dict) or not state['declared_accepted'] \
                or d[0] != _proposal_module().TYPED_PROFILE:
            return None
        return d

    def manifest_written(written):
        if written is not None:
            say('Assure: %s written in the runner: %d repository file(s), commit %s, tree %s' % (
                repository_manifest.NAME, len(written['files']), written['commit'], written['tree']))

    def declaration(collected, where, target, checkout, data=None, drafted=None, profile=declaration_draft.PROFILE):
        """A repository with no declaration runs on a draft, bounded by it. On a pull
        request, a checkout's declaration that is not yet on the base branch is the same unaccepted draft. `data` is
        the checkout's bytes when the bundle holds them withheld (issue #2435)."""
        top = declaration_draft.toplevel(where, env)
        rel = target.resolve().relative_to(top.resolve()).as_posix() if top is not None and \
            str(target.resolve()).startswith(str(top.resolve()) + os.sep) else declaration_draft.CHECKOUT_PATH
        existing = collected.files.get(declaration_draft.NAME)
        if profile in declaration_draft.JS_STACKS and existing is not None:
            if not declaration_draft.matches_js_profile(_json_object(existing), profile):
                raise Refusal('bad_input', 'the declaration at %s must match the selected profile' % rel)
        if declaration_draft.NAME not in collected.files:
            repo = {n[len(repository_manifest.PREFIX):]: d for n, d in collected.files.items()
                    if n.startswith(repository_manifest.PREFIX)}
            if profile in declaration_draft.JS_STACKS:
                drafted = declaration_draft.draft(repo, client=state['draft_client'], profile=profile)
                if checkout and profile == declaration_draft.NEXTJS_PROFILE:
                    declaration_draft.record_inventory(drafted)
            if checkout and drafted is None and top is not None \
                    and declaration_draft.stack_of(repo) in declaration_draft.FRAMEWORK_STACKS.values():
                # issue #5778: a Django or FastAPI first-run draft reads its lock_locators from the
                # requirements file that pins the framework, and only that one (Client.declaration_proposal prechecks
                # the whole body, these bytes included)
                repo.update({rel: data for rel, data in repository_manifest.requirement_files(
                    top, env, declaration_draft.stack_of(repo)).items() if rel not in repo})
            elif checkout and drafted is None and top is not None \
                    and declaration_draft.stack_of(repo) == declaration_draft.STACK:
                # issue #5816: a Flask first-run draft reads the dependency files setup sends (#5780/#5800), so the
                # drafter keeps a library guard beside the file and line its version was read at; never a lock file
                repo.update({rel: data for rel, data in repository_manifest.draft_dependency_files(top, env).items()
                             if rel not in repo})
            record = drafted if drafted is not None else declaration_draft.draft(
                repo, client=state['draft_client'], library_versions=collected.files.get(repository_manifest.LIBRARY_VERSIONS),
                # issue #7474: a go/gin checkout whose Python files import no web framework is refused, not drafted Flask
                gin_modules=(lambda: repository_manifest.gin_modules(top, env)) if checkout and top is not None else None,
                # issue #7434: a typescript/express checkout whose Python files import no web framework is refused likewise
                express_packages=(lambda: repository_manifest.express_packages(top, env)) if checkout and top is not None
                else None)
            data = declaration_draft.dumps(record['declaration'])
            if profile in declaration_draft.JS_STACKS:
                withhold.check_express_file(declaration_draft.NAME, data)
                if not declaration_draft.matches_js_profile(record['declaration'], profile):
                    raise Refusal('checker_error', 'the JavaScript proposal does not match the selected stack')
            collected.files[declaration_draft.NAME] = data
            state['draft'] = {'record': record, 'data': data, 'top': top, 'rel': rel, 'profile': profile}
            say('Assure: %s drafted in the runner from %d repository file(s); %d field(s) to confirm' % (
                declaration_draft.NAME, len(repo), len(record['confirm'])))
            # issue #4395: no requirements.md in the files read: a starter one goes in the same proposal
            if checkout and declaration_draft.STARTER_PATH not in repo and record.get('stack', declaration_draft.STACK) \
                    == declaration_draft.STACK:
                state['draft']['starter'] = declaration_draft.starter_requirements(record['declaration'])
        elif checkout and declaration_draft.is_pull_request(env) and top is not None:
            # tri-state: True is a known match; False is a known absence; None is an unknown reading, bounded too
            on_base = declaration_draft.on_base(
                top, rel, collected.files[declaration_draft.NAME] if data is None else data, env)
            if on_base is not True:
                state['draft'] = {'record': None, 'data': None, 'top': top, 'rel': rel, 'unread': on_base is None,
                                  'profile': profile}
        # Supplied-carrier context does not make a supplied declaration a draft.
        try:
            declared = json.loads(bytes(data if data is not None else collected.files[declaration_draft.NAME]))
        except (KeyError, TypeError, ValueError):
            declared = None
        stack = identity_declared_stack(declared)
        edit_path = rel if top is not None and target.resolve().is_relative_to(top.resolve()) \
            else str(target.resolve())
        state['declaration_context'] = {'stack': stack, 'rel': edit_path} if stack is not None else None

    def declaration_note(verdict=False):
        """(log line, summary markdown, output line) for a run bounded by an unaccepted draft, proposing a new draft
        first; ('', '', '') otherwise. Never changes the verdict, its file or its exit. `verdict`: the check reached a
        verdict, so the section of a python/flask draft names each field it left out with what its default read (issue
        #3969)."""
        d = state['draft']
        if d is None and state.get('no_checkout'):      # issue #7373: a token but no checkout; said once here
            return ('Assure: declaration proposal: ' + declaration_draft.NO_CHECKOUT,
                    '\n### Declaration pull request\n\nNot proposed: this job has no checkout; add actions/checkout '
                    'before the Assure step.\n', '')
        if d is None:
            return '', '', ''
        base = _plain(env, 'GITHUB_BASE_REF') or 'the base branch'
        if d['record'] is None:
            told = '%s %s on %s%s; merging the pull request accepts it' % (
                d['rel'], 'could not be read' if d.get('unread') else 'is not', base, '' if d.get('unread') else ' yet')
            md = '\n### Declaration: bounded by an unaccepted declaration draft\n\n%s.\n' % render.esc(told)
        else:
            tmp = _scratch(env)
            github = None
            compare = None
            try:
                if d['top'] is None:
                    raise Refusal('bad_input', 'the artefacts directory is not inside a git checkout')
                token = str(env.get('GITHUB_TOKEN') or '').strip()
                github = GitHub(_plain(env, 'GITHUB_API_URL') or None, token) if token else None
                got = declaration_draft.propose(d['top'], d['rel'], d['data'], d['record'], env, tmp, github,
                                                **d.get('words', {}),
                                                **({'starter': d['starter']} if d.get('starter') else {}))
                told = 'proposed in pull request #%d (%s), from %s into the base branch (commit %s); merging it %s' % (
                    got['number'], got['url'] or 'no link returned', got['branch'], got['commit'][:12],
                    'commits the declaration' if d.get('observed') else 'accepts it')
                if got.get('starter'):              # issue #4395
                    told += '; it also proposes a starter %s' % declaration_draft.STARTER_PATH
                state['proposed'] = True
                state['proposal_number'] = got['number']        # issue #3118: the next step names it
            except Refusal as e:
                if d.get('observed') and e.reason.startswith(declaration_draft.PUSH_REFUSED):
                    # REFUTATION-r1 HIGH-2: a `contents: read` token (the documented observed jobs, a fork) is not
                    # asked to propose; main's files and section beside the verdict stay, with no warning
                    return 'Assure: declaration proposal: not proposed (%s)' % _cmd_data(scrub(e.reason)), '', ''
                told = 'not proposed (%s)' % scrub(e.reason)
                compare = e.detail.get('compare')     # issue #7371: the kept branch's compare link
                if compare:
                    say('Assure: declaration proposal: open the pull request yourself: %s' % compare)
                if d.get('added'):                    # issue #4631: the additions path shows no draft; it names them
                    told += '; it adds the %d field(s) listed below' % len(d['added'])
                elif d.get('shown', d['data']) is not None:   # the declared branch too: only a withheld draft
                    told += '; the draft is below'
                say('::warning title=Assure declaration::%s' % _cmd_data(told))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            if d.get('observed'):                     # issue #2934: an observed verdict is not bounded by the draft
                md = '\n### Declaration pull request\n\n%s.\n' % render.esc(told[:1].upper() + told[1:])
                if not state['proposed'] and d.get('added'):     # issue #4631: each field the additions bring
                    md += '\n%s\n' % '\n'.join('- %s' % _span(p) for p in d['added'])
                if not state['proposed'] and d.get('shown') is not None:   # REFUTATION-r6 MEDIUM-2: withheld only
                    md += '\n```json\n%s```\n' % d['shown'].decode('utf-8')
                    if d['shown'] == d['data']:   # issue #3153: a link commits the proposal's own bytes, never placeholders
                        md += commit_line(github, d)
                if compare:
                    md += '\n%s\n' % declaration_draft.compare_markdown(compare)
                return 'Assure: declaration proposal: %s' % _cmd_data(told), md, ''
            md = declaration_draft.summary_markdown(d['record'], d['rel'], render.esc(told[:1].upper() + told[1:] + '.'),
                                                    *(['the collected catalog snapshot'] if d.get('words') else []),
                                                    defaulted=declaration_draft.unread_required(d['data']) +
                                                    declaration_draft.unread_defaulted(d['data'])
                                                    if verdict and d['record'].get('stack') == declaration_draft.STACK
                                                    else (),
                                                    checked=d.get('profile') not in declaration_draft.JS_STACKS
                                                    or verdict)
            if told.startswith('not proposed'):
                if compare:
                    md += '\n%s\n' % declaration_draft.compare_markdown(compare)
                shown = d.get('shown', d['data'])   # pg_withheld: the declared branch shows what the observed shows
                if shown is not None:
                    if shown == d['data']:
                        md += commit_line(github, d)
                    md += '\n```json\n%s```\n' % shown.decode('utf-8')
                if d.get('starter'):                # issue #4395: the starter, and its own one-click commit
                    md += declaration_draft.starter_markdown(d['starter'])
                    md += commit_line(github, dict(d, rel=declaration_draft.STARTER_PATH, data=d['starter']))
        return ('Assure: declaration: %s: %s' % (declaration_draft.BOUNDED, _cmd_data(told)), md,
                declaration_draft.OUTPUT_BOUNDED + '\n')

    def commit_line(github, d):
        """Issue #2249: a refused proposal leaves a one-click commit of the draft on the branch the proposal targets
        (the pull request's base, else the default branch); unknown, the summary names the path."""
        try:
            branch = declaration_draft.proposal_base(env, github, _plain(env, 'GITHUB_REPOSITORY')) \
                if github is not None or declaration_draft.is_pull_request(env) else ''
        except Exception:  # the link is optional: never changes the reading, its file or its exit
            branch = ''
        return declaration_draft.commit_markdown(env, branch, d['rel'], d['data'])

    def observed_draft(verdict):
        """Issue #2934: on PROPOSAL_PROFILE inside a git checkout with nothing committed at the intent path (neither
        DECLARED_CHECKOUT_PATH nor `.assure/declaration.json`, `checkout_declaration`), the draft from the collector's own
        snapshot and sidecar before withholding (`state['observed_raw']`, REFUTATION-r1 HIGH-3: the literals as written,
        as `pg_declare` drafts), recorded to be proposed at DECLARED_CHECKOUT_PATH as `pg_declare` records its own.
        Issue #3153 (#2249 "keep it current"), as the outside beta report fb-20261018-9bc45347fb999865 bounds it: intent
        committed at DECLARED_CHECKOUT_PATH is the customer's. Only the keys it lacks are proposed, as additions to it
        (`kept_merge`); a committed value this run read differently is listed under "Fields to confirm" and kept. A
        committed file that is not a JSON object gets the draft; one with nothing to add, or one at
        `.assure/declaration.json`, none (issue #3861: one there of another profile's `schema` is passed over, as if
        absent)."""
        if state['draft'] is not None or not isinstance(verdict, dict) or verdict.get('profile') != PROPOSAL_PROFILE \
                or not isinstance(state['observed_raw'], dict):
            return
        if not str(env.get('GITHUB_TOKEN') or '').strip():   # no workflow token: main's files and section, silently
            return
        top = declaration_draft.toplevel(Path(env.get('GITHUB_WORKSPACE') or cwd or os.getcwd()), env)
        try:
            if top is None:
                state['no_checkout'] = True                 # issue #7373: named once, after the verdict's notices
                return
            at = pg_checkout_at(top, bundle.LIMITS.file_bytes, skip_links=True)   # #3153: links pass
            if at is not None and at[0] != DECLARED_CHECKOUT_PATH:
                return
            drafted = draft_proposal(state['observed_raw'])
        except Exception:  # a present but unreadable declaration is never drafted over; main's files and section stay
            return
        if drafted is None or (at is not None and _same_json(at[1], drafted[0]['declaration'])):
            return
        record = drafted[0]
        committed = _json_object(at[1]) if at is not None else None
        if committed is not None:            # the customer's declaration: additions only, every committed value kept
            merged, added, changed = kept_merge(committed, record['declaration'], record['sources'])
            kept = kept_lines(DECLARED_CHECKOUT_PATH, changed, record['sources'])
            if kept:
                state['kept_md'] = '\n### Declaration: fields to confirm\n\n%s\n' % '\n'.join(kept)
            if not added:
                return
            record = dict(record, declaration=merged, confirm=sorted(added), kept=kept)
            state['draft'] = {'record': record, 'data': declaration_draft.dumps(merged), 'top': top,
                              'rel': DECLARED_CHECKOUT_PATH, 'observed': True, 'shown': None, 'added': sorted(added),
                              'words': {'title': DECLARED_TITLE, 'source': DECLARED_SOURCE, 'lead': ADDITIONS_LEAD % {
                                  'rel': DECLARED_CHECKOUT_PATH, 'source': DECLARED_SOURCE,
                                  'rows': proposal_counts(record, verdict)['rows']} + render.pg_nextsteps.proposal_steps(verdict)}}
            return
        try:            # REFUTATION-r6 MEDIUM-2: the summary shows only the withheld draft (write_proposal's), never `data`
            withheld = draft_proposal(state['files']) if isinstance(state['files'], dict) else None
        except Exception:  # nothing is shown; the file beside the verdict says the same
            withheld = None
        state['draft'] = {'record': record, 'data': declaration_draft.dumps(record['declaration']), 'top': top,
                          'rel': DECLARED_CHECKOUT_PATH, 'observed': True,
                          'shown': None if withheld is None else declaration_draft.dumps(withheld[0]['declaration']),
                          'words': {'title': DECLARED_TITLE, 'source': DECLARED_SOURCE, 'lead': OBSERVED_LEAD % {
                              'rel': DECLARED_CHECKOUT_PATH, 'source': DECLARED_SOURCE,
                              'rows': proposal_counts(record, verdict)['rows']} + render.pg_nextsteps.proposal_steps(verdict)}}

    def pg_declare(top, cap):
        """Issue #2435: `declare` for `action.collect._gather` on postgresql-declared-model: the checkout's
        declaration, else a draft from the collector's own (not yet withheld) snapshot and sidecar in `raw`, recorded
        to be proposed; None when nothing can be drafted (the missing file is then refused as before). Issue #6339:
        only the opt-in is read before the collector (`jsonb_opt_in`)."""
        def declare(raw):
            got = pg_checkout_at(top, cap)
            if got is not None:
                state['pg_checkout_rel'], state['pg_checkout'] = got
                return got[1]
            files = {n: b for n in (PROPOSAL_SNAPSHOT, PROPOSAL_SIDECAR)
                     if (b := _raw_bounded(raw, n[len('raw/'):], cap)) is not None}
            drafted = draft_proposal(files)
            if drafted is None:
                return None
            record = state['pg_proposal'] = drafted[0]
            data = declaration_draft.dumps(record['declaration'])
            state['draft'] = {'record': record, 'data': data, 'top': declaration_draft.toplevel(top, env),
                              'rel': DECLARED_CHECKOUT_PATH, 'shown': None,
                              'words': {'title': DECLARED_TITLE, 'source': DECLARED_SOURCE}}
            say('Assure: %s drafted in the runner from %s; %d field(s) to confirm' % (
                declaration_draft.NAME, DECLARED_SOURCE, len(record['confirm'])))
            return data
        declare.jsonb_schema_requested = jsonb_opt_in(top, cap)
        return declare

    def pg_withheld():
        """`pg_declare`'s draft as the observed branch shows its own (`observed_draft`): drafted again over the files
        as collected and withheld (`state['files']`), so the job summary, its commit link and the file beside the
        verdict hold only what the upload holds; nothing is shown or written when none can be made. What is proposed
        and sent is unchanged."""
        try:
            withheld = draft_proposal(state['files']) if isinstance(state['files'], dict) else None
        except Exception:  # nothing is shown; the file beside the verdict says the same
            withheld = None
        state['pg_proposal'] = None if withheld is None else withheld[0]
        if state['draft'] is not None and 'shown' in state['draft'] and not state['draft'].get('observed'):
            state['draft']['shown'] = None if withheld is None else declaration_draft.dumps(withheld[0]['declaration'])

    def pg_inventory(top):
        """Issue #6339: `inventory` for `action.collect._gather`, which calls it only under the rf34
        opt-in: the committed JSON Schema files under `directory` as raw/jsonb_schema_repository.json, read at the
        commit the check is about (`_head_commit`: on a pull request the event's `pull_request.head.sha`, never the
        merge commit) and kept for `inventory_on_base`. A fault sends no inventory; the row reads not established."""
        from action import jsonb_schemas

        def inventory(raw, directory):
            sha = _head_commit(env) if declaration_draft.is_pull_request(env) else ''
            try:
                state['pg_inventory'] = jsonb_schemas.collect(top, raw, directory, env=env,
                                                              commit=sha if bundle.commit_ok(sha) else 'HEAD')
            except jsonb_schemas.MissingCommit as e:      # the summary names the missing commit
                state['pg_inventory'] = None
                try:
                    _append(env.get('GITHUB_STEP_SUMMARY'), '\n' + INVENTORY_MISSING_COMMIT % e.commit + '\n')
                except Exception:
                    pass
            except (OSError, ValueError):
                state['pg_inventory'] = None
        return inventory

    def inventory_on_base(top):
        """Issue #6339 F6: on a pull request the inventory sent is compared with the base as the declaration is
        (`declaration`): schema files not on the base yet bound the run as an unaccepted declaration does, and nothing
        is proposed. A run the declaration already bounds stays as it is."""
        if state['pg_inventory'] is None or state['draft'] is not None or not declaration_draft.is_pull_request(env):
            return
        from action import jsonb_schemas
        on_base = jsonb_schemas.on_base(top, state['pg_inventory'], env)
        if on_base is not True:
            state['draft'] = {'record': None, 'data': None, 'top': top, 'rel': state['pg_inventory']['directory'],
                              'unread': on_base is None}

    def observed_raw(files):
        """Issue #2934: the snapshot and sidecar of `files` (not yet withheld) kept for `observed_draft`."""
        state['observed_raw'] = {n: bytes(files[n]) for n in (PROPOSAL_SNAPSHOT, PROPOSAL_SIDECAR) if n in files}

    def observed_bundle(collected, profile):
        """`collected` unchanged; on PROPOSAL_PROFILE its raw snapshot and sidecar are kept first (`observed_raw`), so
        the artefacts path still reads into `withhold.apply` on one line (tests/serving/test_faithful.py)."""
        if profile == PROPOSAL_PROFILE:
            observed_raw(collected.files)
        return collected

    def observed_collect(cap):
        """`observe` for `action.collect._gather` on PROPOSAL_PROFILE: writes nothing, keeps the raw snapshot."""
        def observe(raw):
            observed_raw({n: b for n in (PROPOSAL_SNAPSHOT, PROPOSAL_SIDECAR)
                          if (b := _raw_bounded(raw, n[len('raw/'):], cap)) is not None})
        return observe

    def read_checkout(inputs, allow, lim):
        """serve-102: the python-auth bundle read from the checkout in one step, under `allow` (the profile's
        allow-list) and `lim`: the manifest, the committed declaration or a first run's draft (drafted by
        `state['draft_client']`), withheld. Issue #7018: api mode and local mode read it the same way."""
        top = Path(env.get('GITHUB_WORKSPACE') or cwd)
        drafted = {}
        target = top / declaration_draft.CHECKOUT_PATH
        cap = min([lim.file_bytes] + [bundle.rule_cap(rule, lim) for rule in allow.required
                                     if rule.path == declaration_draft.NAME])
        data = repository_manifest.checkout_file_bytes(top, declaration_draft.CHECKOUT_PATH, cap)
        if inputs['profile'] in declaration_draft.JS_STACKS:
            collect_js = (repository_manifest.nextjs_checkout if inputs['profile'] == declaration_draft.NEXTJS_PROFILE
                          else repository_manifest.express_checkout)
            collected, modes = collect_js(top, allow, lim, env)
            if data is not None:
                collected.files[declaration_draft.NAME] = data
            collected = withhold.apply(collected, allow)
            declaration(collected, top, target, checkout=True, profile=inputs['profile'])
            manifest_written(repository_manifest.complete(collected, inputs['profile'], top, env, modes))
            return withhold.apply(collected, allow)

        def plan_draft(repo, library_versions):         # the plan's app subset: the server's drafter drafts from it
            drafted['record'] = declaration_draft.draft(repo, client=state['draft_client'],
                                                        library_versions=library_versions)
            return drafted['record']
        doc = _json_object(data) if data is not None else None
        if declaration_draft.is_express_declaration(doc):
            raise Refusal('bad_input', 'the checkout declares typescript/express; select '
                          'typescript-express-declared-model to check it')
        collected, modes, subset = repository_manifest.checkout_for_plan(top, allow, lim, env,
                                                                          draft=plan_draft, declaration=doc)
        if subset is not None:
            state['subset'] = subset
            say('Assure: ' + subset_line(subset, (state.get('plan') or {}).get('tier')))
        kept = repository_manifest.kept_lock_line(top, env, lim.file_bytes)   # #5727
        if kept is not None:
            say(kept)
        line = repository_manifest.bound_line(top, collected.files, lim.file_bytes)
        if line is not None:                  # issue #3841: the declaration bounds what leaves the runner
            say(line)
        collected = withhold.apply(collected, allow)
        if data is not None:
            collected.files[declaration_draft.NAME] = data
        # issue #5778: the first run drafts its declaration before the manifest is completed, so the manifest binds
        # it and the pin files it names are collected under the committed declaration's rules
        declaration(collected, top, target, checkout=True, drafted=drafted.get('record'))
        if state['draft'] is not None and state['draft'].get('record') is not None:
            try:
                drafted_doc = json.loads(bytes(collected.files[declaration_draft.NAME]).decode('utf-8'))
            except (KeyError, ValueError):
                drafted_doc = None
            repository_manifest.add_declared_pins(collected, top, drafted_doc, env, lim, modes, allow)
        manifest_written(repository_manifest.complete(collected, inputs['profile'], top, env, modes))
        return collected

    def run_feedback():
        """Issue #6269: `mode: feedback` runs no check and reads no artefacts or connection. It signs in with api-key,
        else the GitHub OIDC identity, sends each note with no server check id, and answers outcome `feedback`; a note
        not confirmed fails the run with that note's typed outcome."""
        if out_error is not None:
            raise out_error
        text = env.get('INPUT_FEEDBACK')
        if text is None or not str(text).strip():
            raise Refusal('bad_input', FEEDBACK_MODE_NO_INPUT)
        url = _plain(env, 'INPUT_API_URL') or DEFAULT_URL
        client_mod.check_base_url(url)            # the api-url rule, before GitHub is asked for a token
        key = raw_key.strip() or oidc_sign_in(url)            # issue #1263: no api-key, the GitHub OIDC sign-in
        client = (client_factory or Client)(url, key)
        state['client'] = client
        read = _feedback_note(text, cwd, None, feedback_known_secrets)
        notes = read if isinstance(read, list) else [read]
        lines, receipts, stopped = send_feedback(notes, isinstance(read, list), lambda level, message: None)
        try:
            _append(env.get('GITHUB_STEP_SUMMARY'), ''.join('\n' + line + '\n' for line in lines))
        except Exception:
            pass                                  # no secondary warning, value, path or exception text
        if stopped is not None:                   # the ids accepted before it are still outputs
            feedback_outputs(notes, receipts)
            raise stopped
        say(FEEDBACK_LINE % {'confirmed': len(receipts), 'notes': len(notes), 'exit': 0})
        outputs('feedback', 0)
        feedback_outputs(notes, receipts)
        return 0

    def run_api():
        if out_error is not None:
            raise out_error
        collect = load_collect() if conn_text.strip() else None
        conn, conn_error, is_mysql = connection(collect) if collect is not None else (None, None, False)
        inputs = _inputs(env, conn, conn_error, collect, collector_dir, cwd, is_mysql=is_mysql)
        state['profile'] = inputs['profile']
        if not _FAIL_ON_SHAPE.fullmatch(inputs['fail_on']):
            raise Refusal('bad_input', 'fail-on must be a short comma list of statuses, or never')
        upload, state['requirements_notice'] = requirements_upload(env, cwd, state['goals'],
                                                                   state['requirements_text'],   # serve-019: before anything is sent
                                                                   not_yet_ok=bool(inputs.get('checkout')))
        if 'requirements' in upload and not state['compile_requirements']:   # issue #2252: sent only when off
            upload['compile_requirements'] = False
        if state['requirements_notice']:
            say('::notice title=Assure requirements::%s' % _cmd_data(state['requirements_notice'], cap=None))
        url = _plain(env, 'INPUT_API_URL') or DEFAULT_URL
        key = raw_key.strip() or oidc_sign_in(url)            # issue #1263: no api-key, the GitHub OIDC sign-in
        client = (client_factory or Client)(url, key)
        state['client'] = client
        state['draft_client'] = client            # issue #7018: the client a first run drafts with
        listing = client.profiles()
        state['plan'] = listing.get('plan') if isinstance(listing, dict) else None   # the Director, 19 Oct 2026
        allow = allow_list(listing, inputs['profile'])
        if inputs['scope'] is not None and allow.scope is None:     # serve-007 F2: refused before collection
            raise Refusal('bad_input', 'profile %s checks a fixed scope and takes no scope' % inputs['profile'],
                          malformation=malformation('scope_missing'))
        binding = inputs['scope_binding']
        # serve-012: with no scope-binding file, the Action makes the binding with the identity producer
        identity = http_identity.declares_identity(allow) and binding is None
        if identity and not inputs['artefacts']:
            raise Refusal('bad_input', 'profile %s reads an endpoint manifest: set artefacts to the directory holding '
                          'manifest.json and the response heads it names (it takes no connection)' % inputs['profile'])
        if binding is not None:      # serve-010: the file is the wrapper; its keys are the listing's map and records
            name = (allow.scope or {}).get('binding')
            if name is None:
                raise Refusal('bad_input', 'profile %s takes no scope-binding' % inputs['profile'],
                              malformation=malformation('scope_binding', field='scope_binding'))
            keys = {name} | set(allow.scope.get('records') or ())
            if not isinstance(binding, dict) or set(binding) != keys:
                raise Refusal('bad_input', 'scope-binding for profile %s must be an object with exactly the keys %s'
                              % (inputs['profile'], ', '.join(sorted(keys))),
                              malformation=malformation('scope_binding', field='scope_binding'))
        lim = limits if limits is not None else allow.limits
        scope = inputs['scope']
        if identity:
            art = Path(inputs['artefacts'])
            state['scratch'] = _scratch(env)
            # resolved: the producer and the collector open every component with no-follow, and a runner's temporary
            # directory may sit behind a link (macOS /var)
            manifest_dir = (art if art.is_absolute() else Path(cwd) / art).resolve()
            produced, binding = http_identity.produce_and_collect(root, manifest_dir, state['scratch'].resolve(),
                                                                  scope=scope)
            http_identity.send_intent(manifest_dir, produced)      # issue #2381: the customer's declared HTTP intent
            scope = sorted(binding['endpoint_tokens'])
            collected = withhold.apply(bundle.from_directory(produced, allow, lim), allow)
        elif inputs.get('checkout'):              # serve-102: python-auth from the checkout, in one step
            collected = read_checkout(inputs, allow, lim)
        elif inputs['artefacts']:
            art = Path(inputs['artefacts'])
            art = art if art.is_absolute() else Path(cwd) / art
            try:
                collected = withhold.apply(observed_bundle(bundle.from_directory(art, allow, lim), inputs['profile']), allow)
            except Refusal as e:
                raise _with_layout(e, allow, art) from None
            if inputs["profile"] not in declaration_draft.JS_STACKS:
                manifest_written(repository_manifest.complete(collected, inputs["profile"], art, env))
            if inputs["profile"] in (declaration_draft.PROFILE, *declaration_draft.JS_STACKS):
                declaration(collected, art, repository_manifest.raw_dir(art) / "declaration.json", checkout=False,
                            profile=inputs["profile"])
            if inputs["profile"] in declaration_draft.JS_STACKS:
                manifest_written(repository_manifest.complete(collected, inputs["profile"], art, env))
                collected = withhold.apply(collected, allow)
        elif is_mysql:
            state['scratch'] = _scratch(env)
            work = state['scratch'] / 'collect'
            work.mkdir(mode=0o700)
            ckw = dict(role=inputs['role'], declaration=inputs['declaration'],
                       collector_dir=collector_dir,
                       frozen_sha256=collect.FROZEN_MYSQL_COLLECTOR_SHA256 if collector_sha256 is _FROZEN
                       else collector_sha256,
                       mysql=mysql, path=env.get('PATH') or '/usr/bin:/bin',
                       timeout=collect.DEFAULT_TIMEOUT if collect_timeout is None else collect_timeout,
                       runner_env=env)
            collected = collect.collect_mysql(conn, profile=allow, scratch=work, limits=lim, **ckw)
        else:
            state['scratch'] = _scratch(env)
            work = state['scratch'] / 'collect'
            work.mkdir(mode=0o700)
            pg = inputs['profile'] == DECLARED_PROFILE        # issue #2435: the checkout's declaration, else a draft
            top = Path(env.get('GITHUB_WORKSPACE') or cwd or os.getcwd())
            kw = {'declare': pg_declare(top, lim.file_bytes), 'inventory': pg_inventory(top)} if pg else \
                {'observe': observed_collect(lim.file_bytes)} if inputs['profile'] == PROPOSAL_PROFILE else {}
            collected = collect.collect(conn, profile=allow, scratch=work, limits=lim, **collect_kw(collect, inputs),
                                        **kw)
            if pg and state['pg_checkout'] is not None:
                declaration(collected, top, top / state['pg_checkout_rel'], checkout=True,
                            data=state['pg_checkout'])
                inventory_on_base(top)
        state['withheld'] = collected.withheld
        say(WITHHELD_LINE % {'withheld': withhold.describe(collected.withheld)})
        session(collected.files)
        if state['pg_proposal'] is not None:
            pg_withheld()
        bundle.check_files(collected.files, allow, lim)        # nothing unlisted or oversize leaves the runner
        if (_plain(env, 'INPUT_PROFILE') == STDLIB_PROFILE
                and repository_manifest._declared_stack(collected.files.get(repository_manifest.DECLARATION))
                != STDLIB_PROFILE):
            raise Refusal('bad_input', 'python/stdlib-http needs a matching raw/declaration.json')
        extra = {'allow_partial': True} if inputs['allow_partial'] else {}
        extra.update(upload)
        if state['mode'] == 'lint':               # serve-043: the free pre-flight; nothing is submitted or charged
            return client.lint(inputs['profile'], collected.files, inputs['fail_on'] or None, limits=lim, scope=scope,
                               scope_binding=binding, accepted_scope_ref=inputs['accepted_scope_ref'],
                               **extra), list(collected.ignored)
        verdict = client.submit(inputs['profile'], collected.files, inputs['fail_on'] or None, limits=lim,
                                scope=scope, scope_binding=binding,
                                accepted_scope_ref=inputs['accepted_scope_ref'],
                                key_from_bundle=not state['fresh_check'], **extra)
        if isinstance(verdict, dict):
            state['server_check_id'] = verdict.get('check_id')
        check_verdict(verdict)
        declared_reading(inputs['profile'], collected, lambda pid, files, counts: client.submit(   # issue #2928
            pid, files, declared_fail_on(inputs['fail_on']), limits=lim, key_from_bundle=not state['fresh_check'],
            **extra), lim, 'api_error', lambda: listing)
        state['report_on'] = report_wanted(state['report_on'], verdict)      # readable-report-001: 'auto' decides here
        if state['report_on']:                    # serve-014: never changes the verdict, its file or its exit
            state['report_url'] = client.base + '/v1/checks/%s/report.html' % verdict['check_id']
            try:
                state['report'] = client.report(verdict['check_id'], allow_overage=state['allow_overage'])
            except Refusal as e:
                state['report'] = scrub.refusal(e)
            except Exception as e:  # typed, never a traceback; the class name only
                state['report'] = Refusal('api_error', 'the report request failed unexpectedly (%s)' % type(e).__name__)
        req_text = upload.get('requirements')
        plan_tier = (state.get('plan') or {}).get('tier') if isinstance(state.get('plan'), dict) else None
        shadow_mode = (
            shadow_request_mode(state['formalise'], state.get('plan'), verdict, req_text)
            if plan_tier == 'pro' or plan_tier == 'enterprise'
            else None
        )
        if shadow_mode is not None:
            state['shadow'] = scrub.deep(run_shadow_formalisation(
                client, verdict.get('check_id'), req_text, collected.files, mode=shadow_mode,
                progress=lambda message: say('Assure: ' + _cmd_data(message))))
        return verdict, list(collected.ignored)

    def check_run(verdict, summary_text=None):
        """Post an explicit native GitHub Check Run on check_suite or when INPUT_POST_CHECK_RUN=true."""
        ev = env.get('GITHUB_EVENT_NAME')
        explicit = _plain(env, 'INPUT_POST_CHECK_RUN').lower() == 'true'
        if not ((ev == 'check_suite' or (explicit and ev in CHECK_RUN_EVENTS))
                and str(env.get('GITHUB_TOKEN') or '').strip()):
            return
        try:
            post_check_run(env, verdict, GitHub(_plain(env, 'GITHUB_API_URL') or None,
                                                str(env.get('GITHUB_TOKEN')).strip()), summary=summary_text)
        except Refusal as e:
            if e.detail.get('status') != 403:
                say('::warning title=Assure check run::%s' % _cmd_data(scrub(e.reason)))
        except Exception as e:
            say('::warning title=Assure check run::%s' % _cmd_data(
                'the check run failed unexpectedly (%s)' % type(e).__name__))

    def pr_comment(verdict, **kw):
        """Issue #2189: on a pull_request event with a workflow token, post or update the one Assure comment; never
        changes the verdict, its file or its exit. Issue #3168: `mode: lint` posts its LINT_PREFLIGHT through here."""
        if env.get('GITHUB_EVENT_NAME') not in PR_EVENTS or not str(env.get('GITHUB_TOKEN') or '').strip():
            return
        try:
            if kw.get('body') is None:
                kw['setup'] = setup_run(env, cwd)           # F10: the setup run's broken rules are in your code
            effective_env = dict(env, INPUT_PROFILE=state['profile']) if state['profile'] else env
            post_pr_comment(effective_env, verdict, GitHub(_plain(env, 'GITHUB_API_URL') or None,
                                                           str(env.get('GITHUB_TOKEN')).strip()), **kw)
        except Refusal as e:
            if e.detail.get('status') == 403 and e.detail.get('comment_stage') != 'legacy_supersession':
                # The current comment could not be written; legacy failures retain their partial-success warning.
                say('::notice title=Assure comment::%s' % _cmd_data(PR_COMMENT_NOTICE))
            else:
                say('::warning title=Assure comment::%s' % _cmd_data(scrub(e.reason)))
        except Exception as e:  # the class name only, never a value
            say('::warning title=Assure comment::%s' % _cmd_data(
                'the pull request comment failed unexpectedly (%s)' % type(e).__name__))

    def run_pqc():
        state['profile'] = pqc.PROFILE
        if state['mode'] != 'api' or _plain(env, 'INPUT_SEND_PQC_FILES').lower() != 'true':
            raise Refusal('bad_input', 'PQC checkout requests require mode api and send-pqc-files: true')
        if any(_plain(env, 'INPUT_' + field) for field in (
                'CONNECTION', 'ARTEFACTS', 'REQUIREMENTS', 'SCOPE', 'SCOPE_BINDING', 'ACCEPTED_SCOPE_REF')):
            raise Refusal('bad_input', 'PQC checkout requests take their scope and requirement from the checkout')
        if out_error is not None:
            raise out_error
        checkout = os.path.realpath(env.get('GITHUB_WORKSPACE') or cwd)
        payload = pqc.checkout(checkout, env, _plain(env, 'INPUT_PQC_FLOOR') or 'general')
        url = _plain(env, 'INPUT_API_URL') or DEFAULT_URL
        key = raw_key.strip() or oidc_sign_in(url)
        client = (client_factory or Client)(url, key)
        tree = scrub.deep(pqc.request(client, payload))
        code = 0 if tree['status'] == pqc.HOLDS else 1
        colour = {'HOLDS': 'green', 'DISPROVEN': 'red', 'NOT ESTABLISHED': 'yellow'}[tree['status']]
        body = pqc.markdown(tree)
        _write_file(out_path, (json.dumps(tree, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        _append(env.get('GITHUB_STEP_SUMMARY'), body)
        pr_comment(None, body=body.rstrip('\n'))
        outputs('verdict', code, 'requirements-not-established=%d\nrequirements-disproven=%d\n' % (
            tree['status'] == 'NOT ESTABLISHED', tree['status'] == 'DISPROVEN'), lint_colour=colour)
        say('Assure · ' + pqc.headline(tree))
        return code

    def finish_lint(doc, ignored):
        """serve-043: write the lint record to the output path, the findings to the job summary and as warnings, and the
        outputs outcome `lint`, exit-code (0 when ok, else 2; LINT_ON_PR_EXIT on a pull request) and lint-findings.
        Never a charge, never a check."""
        if doc.get('schema') != LINT_SCHEMA:
            return failed(Refusal('api_error', 'no lint record'))
        found = [f for f in doc['findings'] if isinstance(f, dict)]
        clean = doc.get('ok') is True and not found
        on_pr = env.get('GITHUB_EVENT_NAME') in LINT_RED_EVENTS
        code = LINT_ON_PR_EXIT if on_pr else (0 if clean else 2)       # lint part c: never green on a pull request
        try:
            summary = LINT_PREFLIGHT + '\n\n' + _lint_markdown(found)     # issue #3168: the first line
        except Exception as e:  # the class name only, never a value
            return failed(Refusal('api_error', 'the lint record could not be rendered (%s)' % type(e).__name__))
        decl_line, decl_md, decl_out = declaration_note()       # serve-102
        summary += decl_md
        if state['withheld'] is not None:        # issue #6383: the lint upload withheld as an api run does
            summary += withhold.summary_markdown(state['withheld'])
        if state['requirements_notice']:
            summary += '\n' + render.esc(state['requirements_notice']) + '\n'
        try:
            _write_file(out_path, bundle.dumps(doc))
        except (OSError, ValueError) as w:
            return failed(Refusal('checker_error', 'the lint file could not be written (%s)' % type(w).__name__))
        try:
            _append(env.get('GITHUB_STEP_SUMMARY'), summary)
        except OSError as w:
            say('::warning title=Assure::%s' % _cmd_data('the job summary could not be written (%s)' % type(w).__name__))
        say('::notice title=Assure::%s' % _cmd_data(LINT_PREFLIGHT, cap=None))     # issue #3168
        if on_pr:
            say('::error title=Assure::%s' % _cmd_data(LINT_ON_PR, cap=None))       # lint part c
        pr_comment(doc, body=_lint_comment(found))                 # lint-comment-001: the findings, under the line
        for f in found:
            say('::warning title=%s::%s' % (_cmd_prop('Assure lint'), _cmd_data(_lint_line(f))))
        if ignored:
            say(_notice_line(ignored, state['profile']))
        if decl_line:
            say(decl_line)
        say(LINT_LINE % {'reading': 'ready for a check' if clean else 'fix these before a check',
                         'findings': len(found), 'exit': code, 'output': _cmd_data(out_text)})
        outputs('lint', code, 'lint-findings=%d\n%s' % (len(found), decl_out),
                lint_colour='yellow' if on_pr else 'green' if code == 0 else 'red')
        return code

    try:
        try:
            if argv_error is not None:                 # issue #1953: before any input is read
                raise argv_error
            state['mode'] = _mode(env)
            state['formalise'] = _plain(env, 'INPUT_FORMALISE').lower() or 'auto'
            if state['formalise'] not in ('auto', 'false', 'cold-start'):
                raise Refusal('bad_input', 'formalise must be auto, false, or cold-start')
            if _plain(env, 'INPUT_PROFILE') == pqc.PROFILE:
                return run_pqc()
            if state['mode'] == 'feedback':          # every feedback-mode run sets the three feedback outputs:
                feedback_outputs([], [])             # a run refused before the first send leaves them at none confirmed
            state['report_on'] = parse_report(_plain(env, 'INPUT_REPORT'), state['mode'])   # serve-014: before anything is read
            state['allow_overage'] = parse_allow_overage(_plain(env, 'INPUT_ALLOW_OVERAGE'))     # serve-015
            state['fresh_check'] = parse_fresh_check(_plain(env, 'INPUT_FRESH_CHECK'))           # serve-023
            state['compile_requirements'] = parse_compile_requirements(
                _plain(env, 'INPUT_COMPILE_REQUIREMENTS'))                                        # issue #2252
            if state['report_on'] and state['mode'] != 'api':
                raise Refusal('bad_input', 'report is available in api mode only; set mode: api or leave report off')
            if state['mode'] == 'feedback':          # issue #6269: no check; a Refusal still goes through failed()
                return run_feedback()
            verdict, ignored = run_local() if state['mode'] == 'local' else run_api()
            inputs_profile = state['profile']
        except Refusal as e:
            return failed(with_plan_line(e, state.get('plan')))
        except Exception as e:  # typed, never a traceback; the class name only, never a value
            outcome = 'api_error' if state['mode'] in ('api', 'feedback') else 'checker_error'
            return failed(Refusal(outcome, 'the Action failed unexpectedly (%s)' % type(e).__name__))
    finally:
        if state['scratch'] is not None:
            shutil.rmtree(state['scratch'], ignore_errors=True)

    if state['mode'] == 'lint':
        return finish_lint(verdict, ignored)
    if verdict.get('schema') != VERDICT_SCHEMA:
        return failed(Refusal('api_error' if state['mode'] == 'api' else 'checker_error', 'no verdict envelope'))
    code = verdict['policy']['exit']
    unrenderable = 'api_error' if state['mode'] == 'api' else 'checker_error'
    report_extra = ''
    usage_doc = None
    if (state['mode'] == 'api' and state.get('client') is not None
            and (isinstance(verdict.get('usage'), dict) or isinstance(state.get('plan'), dict))):
        try:                                           # issue #3219: the plan, read after the check; never the verdict
            usage_doc = state['client'].usage()
        except Exception:  # an older server or a fault: no plan line, as before
            usage_doc = None
    try:                                               # rendered before anything is written: a fault is typed
        raw_summary = summary = render.summary_markdown(verdict)
        when = render.first_checked(verdict)            # serve-035: the first check's time, as the API wrote it
        if state['report_on'] is True:
            summary, report_status, report_url = _with_report(summary, state['report'], state['report_url'], when,
                                                              trace=render.trace_line(verdict, out_path.name))
            report_extra = 'report-status=%s\nreport-url=%s\n' % (report_status, report_url) \
                + _report_usage(state['report'], when)[1]
        summary = _replay_lead(summary, verdict)
        lead = render.replay_line(verdict)
        if state['withheld'] is not None:
            summary += withhold.summary_markdown(state['withheld'])
        summary += markers.session_markdown(state['session'])
        if state['requirements_notice']:                  # REFUTATION-034 F1/F2: the same words in the summary
            summary += '\n' + render.esc(state['requirements_notice']) + '\n'
        summary += goal_rollup_markdown(state['goals'], verdict, goals_declared())    # issues #1186, #4594
        compiled = verdict.get('requirements_compilation')  # issue #2252: the server's sentence on the Haiku reading
        if isinstance(compiled, dict) and isinstance(compiled.get('summary'), str) and compiled['summary']:
            summary += '\n' + render.esc(compiled['summary']) + '\n'
        plan = render.plan_lines(usage_doc)               # issue #3219: the plan and checks lines
        if plan:
            summary += '\n' + '\n\n'.join(plan) + '\n'     # fixed words, a checked id, numbers
        plan_log = render.plan_log_lines(usage_doc)
        footer_plan = render.footer_plan_lines(usage_doc)  # the comment footer: on free, the credit line too
        key_line = render.key_expiry_line(getattr(state.get('client'), 'key_expires', None))    # issue #1262
        if key_line is not None and state.get('oidc') is None:   # #6051: a sign-in key (set in oidc_sign_in) renews
            summary += '\n' + render.esc(key_line) + '\n'
        notes = render.annotations(verdict)
        summary = render.upgrade_markdown(verdict) + summary   # launch 2026-10-12: the server's upgrade line, first
    except Exception as e:  # the class name only, never a value
        return failed(Refusal(unrenderable, 'the verdict could not be rendered (%s)' % type(e).__name__))
    observed_draft(verdict)                                     # issue #2934: proposed like the declared draft
    decl_line, decl_md, decl_out = declaration_note(verdict=True)   # serve-102: the draft bounds this verdict
    subset_lead = subset_line(state['subset'], (state.get('plan') or {}).get('tier')) if state.get('subset') else None
    if subset_lead:                     # the plan's app subset: what was checked, first after the upgrade line
        up = render.upgrade_markdown(verdict)
        rest = summary[len(up):] if up and summary.startswith(up) else summary
        summary = up + '**' + render.esc(subset_lead) + '**\n\n' + rest
    summary += decl_md + state['kept_md']                       # committed values this run read differently, kept
    summary += declaration_draft.intent_markdown(inputs_profile, drafted=state['draft'] is not None)   # issue #2926
    both = None
    if state['declared'] is not None:               # issue #2928: informational; never the verdict, its file or exit
        pid, got, intent = state['declared']           # REFUTATION-r4 HIGH-1: the file read is the file named
        before = summary
        try:
            summary += declared_markdown(got, pid, intent, state['mode'] == 'api' and isinstance(got, dict))
            if isinstance(got, dict):
                both = both_readings_line(verdict, got, intent)
                head, _, rest = both.partition(' (')
                up = render.upgrade_markdown(verdict)     # REFUTATION-r3 MEDIUM-3: the upgrade line stays at the top
                body = summary[len(up):] if up and summary.startswith(up) else summary
                summary = up + '**Assure: %s** (%s\n\n' % (head, rest) + body
        except Exception as e:  # the class name only, never a value
            both = None                        # REFUTATION-r4 LOW: the line sits in its section, under its head
            summary = before + declared_markdown(Refusal('checker_error', 'the declared verdict could not be rendered '
                                                         '(%s)' % type(e).__name__), pid, intent, False)
    try:                                               # the release report (18 Oct 2026): first, under the upgrade line
        token = str(env.get('GITHUB_TOKEN') or '').strip()
        github = GitHub(_plain(env, 'GITHUB_API_URL') or None, token) if token else None
        release_md = release_step(env, verdict, state.get('client'), github, say)
        if release_md:
            up = render.upgrade_markdown(verdict)
            body = summary[len(up):] if up and summary.startswith(up) else summary
            summary = up + release_md + '\n' + body
    except Exception as e:  # the class name only, never a value; never the verdict, its file or its exit
        say('::warning title=Assure release::%s' % _cmd_data('the release report could not be written (%s)'
                                                             % type(e).__name__))
    try:
        artifact = dict(verdict, shadow_formalisation=state['shadow']) if state['shadow'] is not None else verdict
        _write_file(out_path, bundle.dumps(artifact))
    except (OSError, ValueError) as w:
        return failed(Refusal('checker_error', 'the verdict file could not be written (%s)' % type(w).__name__))
    proposal_md = write_proposal(verdict, state['files'], out_path.parent, say, run_artifacts_url(env),  # #1186 part 2
                                 state['proposed'])                                                # issue #2934
    summary += proposal_md
    if proposal_md:                                   # issue #3267: the drafted run's top action names the draft
        summary, notes = drafted_top_action(summary), [drafted_top_action(n) for n in notes]
    draft_out = ('requirements-draft=%s\n' % (Path(out_text).parent / REQUIREMENTS_DRAFT_FILE)  # issue #2892
                 if proposal_md else '')
    if proposal_md:
        draft_out += 'declaration-starter=%s\n' % (out_path.parent / render.pg_nextsteps.STARTER_FILE)
    client = state.get('client')
    tree_url = verdict.get('tree_url')
    tree_bases = (DEFAULT_URL,) + ((client.base,) if getattr(client, 'base', None) else ())
    served_tree = state['mode'] == 'api' and render.tree_url_ok(tree_url, tree_bases)
    fetched = False

    def local_tree():
        return build_proof_tree(verdict, state['goals'], (state['requirements_text'] or [None])[0],
                                str(env.get('GITHUB_REPOSITORY') or '').strip() or None, _head_commit(env))
    try:                                               # never changes the verdict, its file or its exit
        if served_tree:
            state['tree'] = client.tree(verdict['check_id'])
            fetched = True
            write_tree_artifacts(state['tree'], out_path.parent, pro=state.get('shadow'))
        else:
            state['tree'] = write_tree_artifacts(local_tree(), out_path.parent, pro=state.get('shadow'))
    except Exception as w:  # the class name only, never a value
        if served_tree:
            state['tree'] = None
            if not fetched:                            # issue #4295: the comment keeps main's proof tree line
                try:
                    state['tree'] = local_tree()
                except Exception:  # no line, as on main when the tree could not be built
                    pass
            retained_files = []
            for name in (PROOF_TREE_JSON, PROOF_TREE_HTML):
                try:
                    (out_path.parent / name).unlink(missing_ok=True)
                except OSError:
                    retained_files.append(name)
            if retained_files:
                notice = ('The formal model was not retrieved into the downloaded proof tree. Existing tree files '
                          'could not be removed: %s; they must not be used or uploaded. '
                          'Open the server proof-tree link in the verdict file.' % ', '.join(retained_files))
            else:
                notice = ('The formal model was not retrieved into the downloaded proof tree; its files are unavailable. '
                          'Open the server proof-tree link in the verdict file.')
            summary += '\n' + notice + '\n'
            say('::warning title=Assure proof tree::%s' % _cmd_data(notice))
        else:
            say('::warning title=Assure::%s' % _cmd_data('the proof tree could not be written (%s)' % type(w).__name__))
    if state['pg_proposal'] is not None:              # issue #2435: the drafted declaration's record, beside the verdict
        try:
            _write_file(out_path.parent / PROPOSAL_FILE, (json.dumps(
                state['pg_proposal'], indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'))
        except (OSError, ValueError) as w:
            say('::warning title=Assure::%s' % _cmd_data('the declaration proposal could not be written (%s)'
                                                         % type(w).__name__))
    req_label = render.pr_requirements_file(requirements_named(env), env.get('GITHUB_WORKSPACE')) or REQUIREMENTS_FILE
    shadow_md = shadow_formalisation_markdown(state.get('shadow'), req_label)
    tree = pr_tree(verdict, state['tree'])
    if env.get('GITHUB_EVENT_NAME') in CHECK_RUN_EVENTS and not (subset_lead or proposal_md) and raw_summary in summary:
        brief = _review_comment(verdict, tree, tree_bases, state.get('shadow'), run_artifacts_url(env))
        if brief:
            summary = summary.replace(raw_summary, brief.removeprefix(render.PR_COMMENT_MARKER).lstrip() +
                                      '\n<details><summary>Full check details</summary>\n\n' +
                                      raw_summary + shadow_md + '\n</details>\n', 1)
            shadow_md = ''
    summary += shadow_md
    try:
        _append(env.get('GITHUB_STEP_SUMMARY'), summary)
    except OSError as w:
        say('::warning title=Assure::%s' % _cmd_data('the job summary could not be written (%s)' % type(w).__name__))
    if both is not None:                               # issue #2928: the verdict's first notice reads both readings
        say('::notice title=Assure::%s' % _cmd_data('Assure: ' + both, cap=None))
    client = state.get('client')
    pr_comment(verdict, tree=tree,
               tree_bases=(DEFAULT_URL,) + ((client.base,) if getattr(client, 'base', None) else ()), lead=subset_lead,
               report=state['report'] if state['report_on'] is True else None, verdict_file=out_path.name,
               plan=footer_plan, pg_starter=bool(proposal_md), shadow=state.get('shadow'))
    check_run(verdict, summary_text=summary)
    for line in notes:
        say(line)
    name_passed()                                      # issue #3861: after the verdict's notices
    name_no_checkout()                                 # issue #7373: after the verdict's notices too
    if ignored:
        say(_notice_line(ignored, inputs_profile))
    if state['report_on'] is True:
        if isinstance(state['report'], dict):
            say('Assure: report %s; %s' % (_cmd_data(state['report'].get('status')), _cmd_data(state['report_url'])))
        else:
            say('::warning title=%s::%s' % (_cmd_prop('Assure report'), _cmd_data(
                render.report_withheld_line(getattr(state['report'], 'reason', None)))))
    for line in plan_log:                              # issue #3219: one log line naming the plan (free: and the credit)
        say(_cmd_data(line))
    if lead is not None:                               # serve-035: a stored verdict says so in the log too
        say('Assure: ' + _cmd_data(lead))
    bound = render.scope_notes_line(verdict)          # serve-012: a selected scope's bound, just before the last line
    if bound is not None:
        say('Assure: scope: %s' % _cmd_data(bound))
    if decl_line:
        say(decl_line)
    line = render.verdict_line(verdict)              # serve-016: the verdict line; an older server's coverage phrase
    line = render.first_line(verdict) if line is None else line
    line = drafted_top_action(line) if proposal_md else line      # issue #3267
    say('Assure: %s%s; policy exit %d; %s' % ('' if line is None else _cmd_data(line, cap=None) + '; ',
                                              _cmd_data(verdict['outcome']), code, _cmd_data(out_text)))
    outputs(verdict['outcome'], code, report_extra + decl_out + draft_out, verdict)
    finish_feedback()
    return code


if __name__ == '__main__':
    _env = dict(os.environ)
    _rerun = engine_rerun(_env, sys.argv[1:])
    if _rerun is not None:                             # issue #6818: before anything is printed or scrubbed
        try:
            os.execve(_rerun[0], _rerun, {**_env, ENGINE_PYTHON_SEEN: '1'})
        except OSError:                                # not runnable: `main` refuses by name
            pass
    _env.pop(ENGINE_PYTHON_SEEN, None)
    scrub_process_env(os.environ)
    sys.exit(main(_env, root=_ROOT, argv=sys.argv[1:]))

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.
