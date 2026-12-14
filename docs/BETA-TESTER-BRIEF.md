# First PostgreSQL evaluation

Use the [one-page workflow](FIRST-RUN-ACTION.md) for a PostgreSQL 14 to 18 server your GitHub runner can reach.

## Before running

1. Review [what leaves the runner](DATA.md). Confirm which database and configuration files the runner may read.
2. Use a dedicated collection role. Store its connection string in `ASSURE_PG_CONNECTION`. The workflow can use GitHub OIDC for Assure access, so you can leave the API key unset.
3. Start with `postgresql-observed-baseline`. The Action requests a written report by default. Set `report: false` to skip that request.

## Reading the result

A green run can still have gaps. Open the job summary to see what Assure read, which rules it could decide and which need more evidence. If a rule fails, check its example and assumptions. [Reading a verdict](VERDICTS.md) explains the result and the exit code.

## Common gaps in PostgreSQL checks

- **A refused machine (M2, client authentication) when the server has more than six databases or more than six users, as the checker counts them.** It counts the databases that allow connections, plus each one a `pg_hba.conf` rule names, and the login roles, plus each `+group`. The summary names the bound exceeded, for example "databases 7 (cap 6)" or "users 7 (cap 6)". Other checks can still run. M2 also reads "missing method" today when any `pg_hba.conf` line uses `peer`, `ident` or another external authentication method (the Debian and Ubuntu default `local all postgres peer` included), until the checker bounds those methods.
- **A `pg_hba.conf` rule with a quoted role name, an `@file` list or a regular-expression user reads `representation` or `missing method`, not a verdict.** By default such a run can pass; `fail-on: fails,not_collected` stops it, and any run with a rule Assure does not decide yet. A rule the collector has to withhold (an unclosed quote, for example) appears as `not observed: pg_hba.conf line N (<reason>)`.
- **Missing catalog access.** On every major the collection role cannot read `pg_hba_file_rules` or `pg_file_settings` (nor, from 15, `pg_ident_file_mappings`), and the collector never reads `pg_subscription.subconninfo`, so the readings that need them read not observed. The search-path readings consider each supported SECURITY DEFINER function and login pair; unread search-path facts or exceeded schema/writer bounds remain named gaps. When pg_hba.conf itself cannot be collected, `GRANT SELECT ON pg_catalog.pg_hba_file_rules TO <your collection role>; GRANT EXECUTE ON FUNCTION pg_catalog.pg_hba_file_rules() TO <your collection role>` lets the collector read the server's own parse of the rules; on a managed service that cannot grant on pg_catalog the rules stay out of scope.

## Reporting a problem

Include the check ID, PostgreSQL major version and the specific finding or refusal. Describe what you expected. Never send your configuration files, your connection string or your API key.

## What is kept

Per [DATA.md](DATA.md): Free-plan collected facts are deleted when the check ends. The verdict is kept 30 days. Checker telemetry, with counts and statuses and no names or values from your system, is kept 12 months. Improving the checks with your de-identified configuration data follows `product_data`: on by default on the Free plan (ask your contact to turn it off), off on paid plans. Under it, each run's fingerprint (the stack's shape, per DATA.md, never file contents) is kept 30 days, then only in an aggregate with no account link.

## Other profiles and supported inputs

**Served today:** seven profiles. `postgresql-observed-baseline`: intent-free, from a connection or an artefacts directory. `postgresql-declared-model`: an artefacts directory (`raw/declaration.json`) or a connection with `.assure/declaration.json`. `http-observed-baseline`: an artefacts folder holding an endpoint manifest and captured response heads; the Action produces the scope binding and passes the identity key by pipe. `mysql-declared-model`: a MySQL server, from a mysql:// connection plus your declaration file (`declaration`), or an artefacts directory holding `raw/submission.json`. `python-auth-declared-model`: a Python (Flask) repository, from the checkout in one step; the Action proposes a drafted declaration in a pull request the merge accepts; FastAPI, Django and standard-library http.server repositories with your declaration. **Requires reader qualification:** `typescript-express-declared-model`: Express route guards from a JavaScript or TypeScript checkout. Checks require a matching, admitted OpenPremise reader. Without one, the check is refused: report the check id to Symbolia. **Requires reader qualification:** `typescript-nextjs-declared-model`: App Router handler checks require a qualified Next.js OpenPremise reader.
