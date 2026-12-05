# What a verdict claims

**Rules the collector keeps, and rules it withholds:** the collector the Action ships keeps a `pg_hba.conf` rule with a quoted name, an `@file` list or a regular-expression user (`/^...`) as written, and the check reads it. A kept rule the check cannot classify reads `representation` or `missing method` (the members of an `@file` list it does not resolve read `not observed`), not a failure, so under the default `fail-on: fails` such a run can still exit 0; choose `fails,not_collected` to make such readings stop the job. It also stops the job on a rule Assure does not decide on this profile yet; that is for Assure to do. A rule or setting it still has to withhold becomes a marker line that names its own line number and reason; the check reads that rule or setting as not observed, and the summary lists it as `not observed: <file> line N (<reason>)`. Files collected earlier with the earlier collector still stop at such a rule (`collector_refused`, exit 3 in the Action, HTTP 422 from the API): that collector withheld it whole, and Assure cannot read it. The message names the file and the line. Collect again with the Action. If you cannot: remove quotes a name does not need; write an `@file` list's names inline; use a `+group` role in place of a list; list a regular-expression user's roles by name. Otherwise, send Symbolia the file name and the line number through your Symbolia contact, so the shape is counted.

**Served today:** seven profiles. `postgresql-observed-baseline`: intent-free, from a connection or an artefacts directory. `postgresql-declared-model`: an artefacts directory (`raw/declaration.json`) or a connection with `.assure/declaration.json`. `http-observed-baseline`: an artefacts folder holding an endpoint manifest and captured response heads; the Action produces the scope binding and passes the identity key by pipe. `mysql-declared-model`: a MySQL server, from a mysql:// connection plus your declaration file (`declaration`), or an artefacts directory holding `raw/submission.json`. `python-auth-declared-model`: a Python (Flask) repository, from the checkout in one step; the Action proposes a drafted declaration in a pull request the merge accepts; FastAPI, Django and standard-library http.server repositories with your declaration. **Requires reader qualification:** `typescript-express-declared-model`: Express route guards from a JavaScript or TypeScript checkout. Checks require a matching, admitted OpenPremise reader. Without one, the check is refused: report the check id to Symbolia. **Requires reader qualification:** `typescript-nextjs-declared-model`: App Router handler checks require a qualified Next.js OpenPremise reader.

**Progress:** no served profile reports progress while a check runs; a 202 to the poll is the only signal until the verdict is ready, and every `GET /v1/profiles` row says so as `progress_notes: false`.

A profile is the set of rules Assure checks for one kind of system. Each rule is an obligation with an id, such as `HBA-6`. `postgresql-observed-baseline` groups its 41 obligations into eight machines, M1 to M8 (privileges, client authentication, TLS, physical replication, row-level security, SECURITY DEFINER functions, superusers and logical replication). Every reading has one of nine statuses, such as `holds`, `not_observed` or `representation`. [VERDICTS.md](VERDICTS.md) lists the statuses (section 2) and the obligations (section 5).

This page describes the claims of `postgresql-observed-baseline`; the declared profile is below, the HTTP profile's scope notes are in [the Action quick start](QUICKSTART-ACTION.md), and what each served profile never detects is listed per profile at the end of this page.

The check runs on Symbolia's server. The Action collects in your runner and sends the collected facts to the API; [DATA.md](DATA.md) says what is sent and how long it is kept. Before anything is sent, the Action replaces the text of every configuration comment with `# <withheld comment>` and every string literal in a policy expression with `'<withheld literal N>'` (except a setting name written as a standard-quoted `'name'` directly after `current_setting(`, which is sent as written); secret-bearing values are withheld whole by the collector. The check reads every file as it would have read it before the comments were withheld: a line PostgreSQL cannot parse is kept as the non-comment marker `<withheld: a line PostgreSQL cannot parse>`, which the check still counts as unparseable, or, when the check would read it as a working setting or rule, the Action stops before sending and names the file and the line. A rule or setting the collector had to withhold whole is a marker line that the check reads as not observed, never as absent or as broken; in files from the earlier collector it stops the upload (`collector_refused`) instead (see [DATA.md](DATA.md)). So does a file holding a line the earlier collector withheld whole when the collector's record, `COLLECTION-SIDECAR.json`, is not sent with it: a collector output without its sidecar cannot be checked. The Action also needs the collector's `REDACTION-MANIFEST.json` from the same run beside `raw/`, to check in your runner that the sidecar belongs to these files; the manifest is never sent. Records from another run are caught only when a file that holds a withheld line differs, byte for byte, from that run's file, so always use the sidecar and manifest written by the same collector run as `raw/` ([DATA.md](DATA.md) states the limit). A direct API caller is responsible for sending the collector's own output from one run. The file digests a verdict records are those of the files as sent. A reading that compares a policy expression with your declared predicate still compares them exactly: equal literals get the same marker within one check.

Assure reads a PostgreSQL deployment and gives a reading for each of 41 reliability and safety obligations. Every premise (an input a reading used) comes from your observed system or from a pinned public baseline row, and each one names its source. You declare nothing.

The design treats a wrong "holds" as the worst possible outcome. When a fact is missing, the reading says so.

## What a check that meets the policy claims

Under the default policy (`fail-on: fails`), a check is green and exits 0 when nothing is disproven. A green check claims only this: within the bounds its first line states, nothing the rules Symbolia holds could check was disproven; every obligation that could not be established is named with what would establish it. Its first line states those bounds: the machines read, the declared premises and the version pins. Deviations from a recommendation are listed beside it. The claim covers these rules and these observations, and nothing beyond them. Uptime and behaviour under load are outside it, because no rule for them exists yet.

Every machine is read: an obligation the core cannot decide reads not established on its own row, and the run is green unless something is disproven. When no obligation holds, the first line says "nothing could be established". Only a run in which nothing could be read at all is yellow and exits 3.

## What a verdict claims

- **holds**: the obligation is met over the observed, non-empty domain, within the reading's qualifiers.
- **fails**: an unconditional vendor requirement, or an unconditional safety property computed from observation, is broken. The `witnesses` list shows where.
- **deviates**: a recommendation from the vendor or from the Assure baseline is not followed. The `authority` field says whose.
- **vacuous**: the observed domain is empty. The `domain_locator` shows where it was looked for.

Every verdict is tied to the exact engine (`engine.commit`) and the exact input files (`input.files`, by sha256). The same input and engine give the same readings.

## What a verdict leaves open

- Anything beyond the rules Symbolia holds today, including whether the database is fit for its purpose. Readings cover the 41 obligations and the CVE exposure rows (VERDICTS.md section 5) only.
- Anything about obligations that read needs intent, not observed, missing baseline, missing method or representation.
- Other databases in the cluster. Database-scoped obligations read only the database you connected to. This release reads no other database: PRIV-2-OB, the rule about other connectable databases, is not built yet and reads not established.
- Client authentication. The rules for `pg_hba.conf` (HBA-1-OB to HBA-6) are not built yet in this release, so each reads not established.
- Password presence and stored-hash type. This release does not observe them.
- The collection role. Assure tests that it holds nothing beyond CONNECT and membership in pg_monitor or the roles it includes. If it holds more, or the test cannot be made, REP-2-OB, LR-2-OB, LR-2-APPLY-OB and LR-4-OB read not observed. SU-4-OB and PRIV-1 set it aside only while no other role is a member of it. On a release they cover as affected, CVE-2026-2006, CVE-2026-2003, CVE-2023-5869 and CVE-2023-5868 read not observed when the collection role is the only login that is not a superuser. Use a new role for collection, so it hides none of your site's results.
- Connections from other machines. No rule in this release reads the addresses the server listens on. The rules for connections from other machines are not built yet, so each reads not established, whatever the server listens on.
- A populated production deployment. Qualification evidence today comes from the official PostgreSQL 18 image. A populated deployment has not yet been run.

## PostgreSQL versions

The collector and checker accept majors 14 to 18. The major comes from the observed `server_version_num`. A CVE rule reads missing baseline in two cases: outside majors 14 to 18 the baseline for this version is not pinned yet, and inside them the pinned baselines do not agree about this release. Real-run evidence exists for PostgreSQL 17 and 18.

## Managed PostgreSQL

Some facts live in configuration files: `postgresql.conf` and its includes, `postgresql.auto.conf`, `pg_hba.conf`, `pg_ident.conf` and `postmaster.opts`. With a connection and no data directory, those files cannot be read. This is the usual case for managed PostgreSQL services. On `postgresql-observed-baseline` this release reads no client-authentication rule: the rules for `pg_hba.conf` are not built yet, so each reads not established, whether the file or the `pg_hba_file_rules` view was collected or not. On `postgresql-declared-model`, when neither `postgresql.conf` nor `postgresql.auto.conf` was collected, this release takes the TLS settings' values from those files alone, so a TLS rule that needs one reads not established; the replication rules read `ssl`, `max_slot_wal_keep_size`, `synchronous_standby_names` and `synchronous_commit` from `pg_settings` (readable under `pg_read_all_settings`) when it holds all four, take `synchronous_commit` only from a row whose source is the server's, and still need `pg_hba.conf`. Then every reading that could not be made is named with its status and its reason, such as not observed or representation; the reason says which fact or file was missing. A run is green when nothing is disproven; its first line counts the not-established obligations, and the verdict file lists every one.

To fail a job when a needed fact was not collected or could not be read, set `fail-on` to `fails,not_collected`. It also fails the job on a rule Assure does not decide on this profile yet; that is for Assure to do.

The collector asks for a read-only session. A pooler may not pass the request on. The collector runs only fixed SELECT statements either way. The collector records whether the session was read-only, and the job summary says so: `The collection session was read-only: yes`, `no` or `not recorded`. It also states `TLS to the server:` as the server reported it for that session. Behind a connection pooler both describe the pooler's session to the server. Neither changes a reading.

A self-hosted runner, or a collection machine, that can read the files lifts this limit. Set `data-dir` to the data directory. Set `config-dirs` to any directory outside it that holds configuration files, such as `/etc/postgresql/<major>/<cluster>` on Debian and Ubuntu. The collector reads files only inside those directories.

## The declared profile

`postgresql-declared-model` reads against a declaration you write, `raw/declaration.json`. The collector does not write one: with an artefacts directory, add your declaration under `raw/`; with a connection in `mode: api`, commit it at `.assure/postgresql-declared-model.json` (or `.assure/declaration.json`, read second unless its `schema` is a string other than `assure.postgresql.declaration/v1`, such as python-auth's: that file is left to its own profile and named in one `::notice`; issue #3861) in the checkout (a link, or a file that is not a regular readable file, is refused `bad_input`; its `declared_predicate` literals are withheld like an artefacts directory's), and with none there (and a server major from 14 to 18) the Action checks on a declaration drafted from your database before withholding, bounded by that unaccepted draft (`declaration=unaccepted-draft`), and proposes it at `.assure/postgresql-declared-model.json` only in a pull request of its own on `assure/declaration-proposal`; merging it is the acceptance. In `mode: local` a connection alone reads `bad_input` for the missing declaration.

In v0.2.0, declared PostgreSQL leaves row-security rules (RLS-1, RLS-2) and HBA-6 undecided (not established); none are read as holds.

## An empty database

A new, default database reads mostly needs intent and vacuous. That means there is little to check. The 16 intent-bound obligations always need intent, and an empty database has few roles, tables or functions to look at.

## Checker status

The `postgresql-observed-baseline` checker is served. Some answers known to be wrong today are written up in [Known issues](KNOWN-ISSUES.md), which is not a complete list; release notes name known issues too.

## What v0.2.0 decides, by profile

Each count is how many of the rules in the profile's pinned claims table this release decides. A rule it does not decide reads "not established" with its reason; it is never read as holding. `GET /v1/profiles` serves the same counts as `decides` and `decides_by_stack`.

| Stack | Profile | Rules decided |
|---|---|---|
| Flask | `python-auth-declared-model`, stack `python/flask` | 8 of 8 |
| Django | `python-auth-declared-model`, stack `python/django` | 11 of 11 |
| FastAPI | `python-auth-declared-model`, stack `python/fastapi` | 1 of 11 |
| Python standard-library `http.server` | `python-auth-declared-model`, stack `python/stdlib-http` | 1 of 11 |
| Express | `typescript-express-declared-model` | 1 of 1 |
| Next.js App Router | `typescript-nextjs-declared-model` | 1 of 1 |
| PostgreSQL, declared | `postgresql-declared-model` | 27 of 40 |
| PostgreSQL, observed | `postgresql-observed-baseline` | 39 of 72 |
| HTTP endpoints, observed | `http-observed-baseline` | 9 of 16 |
| MySQL, declared | `mysql-declared-model` | 3 of 50 |

On Assure's own 11-file standard-library HTTP submission, the native v0.2.0 checker reached the 60-second deadline before returning a verdict. The profile can decide one identity rule on supported inputs. This submission produced no rule result. Assure's separate repository self-check passed with zero failing rows. The v0.2.1 work tracks native `http.server` runtime and qualification of a Pro-key Assure check on Assure's own repository as a replacement for that release gate.

## What each profile never detects

A check reads only what its checker opens, and the checker opens only files the row's `inputs` admits: `GET /v1/profiles` lists the input allow-list of every profile served to your account. A file the allow-list admits is not therefore read: the two PostgreSQL rows admit any non-JSON file under `raw/` for configuration includes, and a file the checker never opens is not a reading. So each profile has fault classes no reading of it can detect, whatever the verdict says. They are listed here per profile, from what the checker reads, so that a fault you found can be matched to a documented exclusion rather than to a gap. Each bullet names the artefact that would have to be collected for the class to be checkable, then the next step: a requirement sentence in your declaration, a different served profile, or "not a check Assure sells".

### What `postgresql-observed-baseline` never detects

The checker reads the collected catalog snapshot (`raw/catalog_snapshot.json`) and, when collected, the settings and configuration files the allow-list names. A present `raw/declaration.json` it takes to tighten a baseline (`tls_floor`, `sensitive_roles`, `forbidden_methods`), to record which objects are sensitive (`sensitive_objects`, a list of `"schema.table"`; read and recorded, decides nothing yet), to record a row-level security predicate (`declared_predicate` (one of `"tenant_eq"`, `"true"`, `"false"` or `"null"`; read and recorded, decides nothing yet)), to answer RLS-5-OB's "deny-all intended?" (`row_security_intent`) to answer SU-1 with your administrators and application logins (`administrators`, `applications`) and to answer PRIV-1 with the table privileges you intend each role to hold (`privilege_queries`); any other key is dropped with a `declared_ignored` warning ([VERDICTS.md](VERDICTS.md)). `permitted`, an object mapping `pg_read_all_data` or `pg_write_all_data` to the list of role names meant to be their members, is not read yet: the check drops it with a `declared_ignored` warning like any other key, and SU-3-OB reads `needs_intent` ("needs intent: out of scope for Assure") for a non-collection role that is a member of either, whatever the declaration says. It runs no SQL of its own and watches no server.

- Anything not in the collected snapshot or configuration files: the state of the server after collection, the rules the server has loaded (as opposed to the configured `pg_hba.conf`), password presence and stored-hash type, other databases in the cluster. Artefact: a fact the collector does not write into the snapshot or the configuration files; until the collector writes it, a reading that needs it reads not observed and names it. Next: not a check Assure sells today.
- Runtime behaviour: queries, uptime, behaviour under load, crashes, client or application errors and process exit codes. Artefact: a server log, a query trace or a load run; the input allow-list (`GET /v1/profiles`) admits non-JSON files under `raw/`, but the checker does not read them as runtime evidence. Next: not a check Assure sells.
- Anything outside the files the allow-list names: application code, deployment manifests, operating-system configuration, backups. Artefact: those files, which the checker never opens; the row's catch-all pattern admits any non-JSON file under `raw/` for configuration includes, and a file it does not read is not a reading. Next: `python-auth-declared-model` reads a Flask, FastAPI, Django or standard-library http.server repository's registered routes and guards; for the rest, not a check Assure sells.
- Whether the configuration is the one you intended: the 16 intent-bound obligations read needs intent, except SU-1 once `administrators` is declared and PRIV-1 once `privilege_queries` is declared. Artefact: your declaration, `raw/declaration.json`, which this profile takes to tighten a baseline and to answer RLS-5-OB, SU-1 and PRIV-1; it reads no other intent from it. Next: `postgresql-declared-model`.

### What `postgresql-declared-model` never detects

The checker reads the collected snapshot (`raw/catalog_snapshot.json`) against your declaration (`raw/declaration.json`), both from the artefacts directory. It runs no SQL of its own, proves nothing about the database software and certifies no deployment.

- Anything your declaration does not state and the snapshot does not hold: such an obligation is not established, and its row gives the reason. Artefact: a sentence in `raw/declaration.json` stating the obligation ([DECLARATIONS.md](DECLARATIONS.md)). Next: a requirement sentence in your declaration.
- Runtime behaviour: queries, uptime, behaviour under load, crashes, client or application errors and process exit codes. Artefact: a server log, a query trace or a load run; the input allow-list (`GET /v1/profiles`) admits non-JSON files under `raw/`, but the checker does not read them as runtime evidence. Next: not a check Assure sells.
- Anything outside the files the allow-list names: application code, deployment manifests, operating-system configuration, backups. Artefact: those files, which the checker never opens; the row's catch-all pattern admits any non-JSON file under `raw/` for configuration includes, and a file it does not read is not a reading. Next: `python-auth-declared-model` reads a Flask, FastAPI, Django or standard-library http.server repository's registered routes and guards; for the rest, not a check Assure sells.

### What `http-observed-baseline` never detects

The checker reads the endpoint manifest (`raw/HTTP-FACTS.json`), the collector's sidecar (`raw/COLLECTION-SIDECAR.json`) and one captured HEAD response per selected endpoint (`raw/response-heads/endpoint-NNN.txt`), and, when you send it, your declared redirect, response-header and cookie intent (`raw/HTTP-INTENT.json`). It sends no request of its own.

- Anything not in the collected heads: response bodies, the answer to GET, POST or any method but HEAD, an endpoint you did not select, a state change the request causes, and the server's behaviour after the capture. Artefact: a captured response for that endpoint and method under `raw/response-heads/`; the collector captures one HEAD per selected endpoint, and the allow-list (`GET /v1/profiles`) admits no body. Next: select the endpoint and collect again; for a body, another method or a state change, not a check Assure sells.
- Evidence freshness, response authenticity and same-selection replay: the heads are read as collected. Artefact: a server-side signature or timestamp over the response; the identity binding signs the runner's digests, not the server's answer. Next: not a check Assure sells.
- Runtime behaviour of the server behind the endpoint: application exceptions, handler exit codes, logs, the processes that answer. Artefact: the server's logs or its source, which this profile's `inputs` does not admit (it admits `raw/HTTP-FACTS.json`, `raw/COLLECTION-SIDECAR.json`, `raw/HTTP-INTENT.json` and the heads under `raw/response-heads/`). Next: `python-auth-declared-model` reads a Flask, FastAPI, Django or standard-library http.server repository's registered routes and guards from source; for the rest, not a check Assure sells.

### What `mysql-declared-model` never detects

The checker reads your submission (`raw/submission.json`), the collector's statement of the server state, under your declaration. It performs no SQL of its own and reads no server.

- Anything not in the submission: a machine whose section the submission lacks refuses typed, and the refusal is noted with the section's name; a fact no section carries is not observed. Artefact: the missing section of `raw/submission.json`, written by the Action's MySQL collector ([DECLARATIONS.md](DECLARATIONS.md), MySQL submissions). Next: collect again with that section; for a fact no section carries, not a check Assure sells.
- Anything your declaration does not state: such an obligation is not established, and its row gives the reason. Artefact: a sentence in your declaration file stating the obligation. Next: a requirement sentence in your declaration.
- Runtime behaviour: queries, uptime, behaviour under load, crashes, client or application errors and process exit codes. Artefact: a server log, a query trace or a load run; none is in the input allow-list (`GET /v1/profiles`). Next: not a check Assure sells.
- Anything outside the files the allow-list names: application code, deployment manifests, operating-system configuration, backups. Artefact: those files, which this profile's `inputs` does not admit. Next: `python-auth-declared-model` reads a Flask, FastAPI, Django or standard-library http.server repository's registered routes and guards; for the rest, not a check Assure sells.

### What `python-auth-declared-model` never detects

The checker reads the repository listing (`raw/REPOSITORY.json`), your declaration (`raw/declaration.json`) and the source files under `raw/repository/`. It reads route registrations (such as `route`, `add_url_rule` and `register_blueprint` calls) and imports from the source text, and runs no code of yours.

- Runtime behaviour of a handler: an exception a view raises, a `SystemExit` raised inside a handler, the process's exit code, what a request returns, and what the application does when started. Artefact: a request trace or a run of your application; neither is an input of this profile, and no served profile reads one. Next: not a check Assure sells.
- A route the source does not register literally: a path built from a string the checker cannot resolve, a route the framework registers for you (static files, framework error responses), an error-handler body. A use the checker cannot resolve refuses, on the sound side. Artefact: the registration written as a literal `route` decorator or `add_url_rule` call in the repository. Next: a requirement sentence stating the route, or not a check Assure sells for framework responses and error-handler bodies.
- Deployment and runtime configuration: the WSGI server, the database, the browser and deployment manifests. Artefact: deployment settings or a run of those systems; the input allow-list (`GET /v1/profiles`) admits a submitted manifest such as `raw/repository/deploy.yaml`, but the checker does not evaluate it as deployment evidence. A repository path sent directly as `raw/deploy.yaml` is one this profile's `inputs` does not admit. Next: `postgresql-observed-baseline` or `mysql-declared-model` for the database, `http-observed-baseline` for the endpoints as served; for the rest, not a check Assure sells.
- Whether the guards and session keys you declared are the right ones: the model is your declaration. Artefact: a sentence in `raw/declaration.json` stating the guard or key. Next: a requirement sentence in your declaration.

### What `typescript-express-declared-model` never detects

`GET /v1/profiles` lists the inputs. The check reads the public routes and middleware in `raw/declaration.json`, the file inventory in `raw/REPOSITORY.json`, and the selected JavaScript, TypeScript and npm files under `raw/repository/`. An Express guard verdict requires a matching, admitted OpenPremise reader. A service without that pin returns a refusal.

- Routes and middleware added at runtime by a plugin, computed mount or entry point that the submitted source cannot resolve. Artefact: the deployed entry point, router registrations and middleware order in readable source. Next: compare the draft with every deployed router before confirming `registrations_complete`, then record which routes the sign-in requirement covers.
- Differences between the submitted tree and the running service, such as another build, proxy or runtime setting exposing an endpoint. Artefact: the deployed revision, configuration and a request trace. This profile's `inputs` does not admit a standalone `raw/server.log`. Next: use `http-observed-baseline` for captured response heads. It leaves the live sign-in decision open.
- Build, compiler and runtime errors outside the supported registration and guard checks. Artefact: compiler diagnostics or an engine load of the exact sources. Next: run the project's build and startup tests. Full JavaScript or TypeScript conformance is not a check Assure sells.

### What `typescript-nextjs-declared-model` never detects

`GET /v1/profiles` lists the inputs. The check reads the public method and path declarations in `raw/declaration.json`, the file inventory in `raw/REPOSITORY.json`, optional `raw/NEXTJS-ROOTS.json`, and the selected App Router source files under `raw/repository/`. An App Router guard verdict requires a matching, qualified Next.js OpenPremise reader. A service without that pin returns a refusal.

- Dynamic routes, middleware redirects, or rewrites configured outside the submitted App Router files or resolved only at runtime. Artefact: the App Router handler files, `next.config` routing rules, and middleware in readable source. Next: compare the draft with every deployed App Router handler before confirming the declaration, then record which routes the sign-in requirement covers.
- Differences between the submitted tree and the running service, such as another build, CDN, proxy, or runtime setting exposing a handler. Artefact: the deployed revision, configuration, and a request trace. This profile's `inputs` does not admit a standalone `raw/server.log`. Next: use `http-observed-baseline` for captured response heads. It leaves the live sign-in decision open.
- Build, compiler, and runtime errors outside the supported App Router registration and guard checks. Artefact: compiler diagnostics or an engine load of the exact sources. Next: run the project's build and startup tests. Full Next.js or TypeScript conformance is not a check Assure sells.

The earlier TypeScript and JavaScript source readers for `typescript/express` and `typescript/nextjs` reported specific ECMAScript early errors, including duplicate declarations, a jump without a target and a strict-mode `with`. Other readings depended on the premise "the source has no ECMAScript early error outside the checked kinds". The earlier Express route census was decided per route; routes whose reach isn't fully read are listed as refused, with the reason, alongside unread mount chains and middleware per route, with the reasons and counts. An unresolved registration with an unknown prefix or position affected every route it could precede. The qualified Express profile above covers the private-route sign-in requirement.
