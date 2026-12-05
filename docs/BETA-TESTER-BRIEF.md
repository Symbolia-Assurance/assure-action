# Beta tester brief

## Who this is for

You administer one self-hosted PostgreSQL server, major 14 to 18, reachable from GitHub Actions.

**Served today:** seven profiles. `postgresql-observed-baseline`: intent-free, from a connection or an artefacts directory. `postgresql-declared-model`: an artefacts directory (`raw/declaration.json`) or a connection with `.assure/declaration.json`. `http-observed-baseline`: an artefacts folder holding an endpoint manifest and captured response heads; the Action produces the scope binding and passes the identity key by pipe. `mysql-declared-model`: a MySQL server, from a mysql:// connection plus your declaration file (`declaration`), or an artefacts directory holding `raw/submission.json`. `python-auth-declared-model`: a Python (Flask) repository, from the checkout in one step; the Action proposes a drafted declaration in a pull request the merge accepts; FastAPI, Django and standard-library http.server repositories with your declaration. **Requires reader qualification:** `typescript-express-declared-model`: Express route guards from a JavaScript or TypeScript checkout. Checks require a matching, admitted OpenPremise reader. Without one, the check is refused: report the check id to Symbolia. **Requires reader qualification:** `typescript-nextjs-declared-model`: App Router handler checks require a qualified Next.js OpenPremise reader.

**Checking HTTP endpoints.** `http-observed-baseline` reads the response heads you captured for the endpoints you select, offline: give the Action an artefacts folder holding an endpoint manifest and the heads, and it produces the scope binding itself. The steps below are for PostgreSQL.

## What you get

A reading for each obligation Assure checks: holds, fails, deviates, vacuous, or why it could not be read. A green run claims this: within the bounds its first line states, nothing the rules Symbolia holds could check was disproven; every obligation that could not be established is named with what would establish it. It is a record of what was checked, never a seal of approval. [SCOPE.md](SCOPE.md) states the limits.

## Your first run

1. Create the collection role, grant it `CONNECT` on your database, and allow it in `pg_hba.conf` ([quick start](QUICKSTART-ACTION.md), section 2).
2. Let the runner read the server's configuration files, preferably copies (section 6, option b).
3. From the runner, test the connection string with `psql` and `sslmode=require` (section 3). Store it as the secret `ASSURE_PG_CONNECTION`, and your key as `ASSURE_API_KEY`.
4. Add the workflow from section 4. Leave `profile` at its default.
5. Run it, and read the first line of the job summary. Reports are on by default in `mode: api`; `report: false` turns them off. Reports are written for every served profile; a report that states anything the verdict's record does not hold is withheld.

If the key is wrong or revoked, or you hit a rate limit, the API refuses the first request, for the profile list, before anything is collected or sent; the summary's last line says so.

## What the first line means

"green: 8 of 8 machines read; ..." means all eight parts of the check were read and nothing was disproven in what was read (exit 0). Red (exit 1) means something is disproven, and the line names it. Yellow (exit 3) means nothing could be read at all.

## Three things that will look odd today

- **A refused machine (M2, client authentication) when the server has more than six databases or more than six users, as the checker counts them.** It counts the databases that allow connections, plus each one a `pg_hba.conf` rule names, and the login roles, plus each `+group`. The summary names the bound exceeded, for example "databases 7 (cap 6)" or "users 7 (cap 6)". The other machines still read, and the run stays green unless something is disproven. M2 also reads "missing method" today when any `pg_hba.conf` line uses `peer`, `ident` or another external authentication method (the Debian and Ubuntu default `local all postgres peer` included), until the checker bounds those methods. The bounded RLS methods read supported `current_setting()` and `auth.uid()` session-identity forms and declared SELECT policies. Their results retain the application-setting premise and, for observed Supabase identity, the collected provenance requirement; tell us where you disagree.
- **A `pg_hba.conf` rule with a quoted role name, an `@file` list or a regular-expression user reads `representation` or `missing method`, not a verdict.** By default such a run can pass; `fail-on: fails,not_collected` stops it, and any run with a rule Assure does not decide yet. A rule the collector has to withhold (an unclosed quote, for example) appears as `not observed: pg_hba.conf line N (<reason>)`.
- **Readings that read not observed or representation where you might expect a verdict.** On every major the collection role cannot read `pg_hba_file_rules` or `pg_file_settings` (nor, from 15, `pg_ident_file_mappings`), and the collector never reads `pg_subscription.subconninfo`, so the readings that need them read not observed. The search-path readings consider each supported SECURITY DEFINER function and login pair; unread search-path facts or exceeded schema/writer bounds remain named gaps. When pg_hba.conf itself cannot be collected, `GRANT SELECT ON pg_catalog.pg_hba_file_rules TO <your collection role>; GRANT EXECUTE ON FUNCTION pg_catalog.pg_hba_file_rules() TO <your collection role>` lets the collector read the server's own parse of the rules; on a managed service that cannot grant on pg_catalog the rules stay out of scope.

## What to send back

Through your Symbolia contact:

- the check id (below the summary heading: "Profile ..., check \<id>.");
- the first line;
- the summary text of any reading that looks wrong, or the failure reason;
- your PostgreSQL major and the longest setup step.

Never send your configuration files, your connection string or your API key.

## What is kept

Per [DATA.md](DATA.md): Free-plan collected facts are deleted when the check ends. The verdict is kept 30 days. Checker telemetry, with counts and statuses and no names or values from your system, is kept 12 months. Improving the checks with your de-identified configuration data follows `product_data`: on by default on the Free plan (ask your contact to turn it off), off on paid plans. Under it, each run's fingerprint (the stack's shape, per DATA.md, never file contents) is kept 30 days, then only in an aggregate with no account link.

## Contact

Your Symbolia contact.
