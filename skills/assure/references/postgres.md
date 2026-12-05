# Route 1: a connection to the server

## Managed PostgreSQL and connection poolers

On Supabase, the `postgres` role cannot grant `pg_read_all_settings` or `pg_read_all_stats`. It can grant `pg_monitor`, and the collector this Action ships refuses `pg_monitor` as broader than it needs (section 2). So this Action version cannot collect from a Supabase database.

If the database is on Supabase, tell the operator so before any grant; do not grant `pg_monitor` and do not set it in `collection-privileges`.

## What the runner needs

- Outbound HTTPS to `api.openpremise.com` (port 443).
- A network path to your database, for a check with `connection`.
- Python 3.11 or later as `python3` (the `ubuntu-latest` runner has it) and, for `connection`, the PostgreSQL client (`psql`).

## 1. Get an API key

The Action can get one for each run itself, and you store nothing. Give the job that runs Assure the permission `id-token: write`. The Action then asks GitHub for this workflow's identity token, made for Assure, and exchanges it at `POST /v1/auth/oidc` for a key that lives for this run only (at most one hour). A sign-in key never rotates into a longer-lived key (`POST /v1/keys/rotate` refuses it `rotate_too_early`); the next run signs in again. Your Assure account is your GitHub owner (the user or organisation that owns the repository), on the free plan the first time it signs in. The key is masked in the job log before it is used. The job summary of a keyless run carries no key-expiry or rotation line: the next run's sign-in replaces its key.

Naming one permission sets every other permission to none, so keep `contents: read` beside it, or `actions/checkout` fails on a private repository. The permission lets the job ask GitHub for an identity token for this repository; it gives no write access to the repository.

The smallest job, for files you collected and committed in `collected/` (references/postgres-local.md, section 9); put it under `jobs:` in a workflow that runs on `pull_request` and on `push` to your default branch:

```yaml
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

With no `api-key` and no `id-token: write`, the Action stops before it collects or sends anything, with `bad_input` (exit 2) and a reason that names the line to add. A sign-in the API refuses is `unauthenticated` (exit 2), and `detail.identity` in the failure file names the check that failed; run the job again.

### Or store a key from your account page

Sign in with GitHub at `https://openpremise.com` and create a key on your account page. It starts with `asr_`, and you receive it once. A key you pass is used, and the Action does not ask GitHub for an identity token.

In your repository, open **Settings → Secrets and variables → Actions → New repository secret**:

- Name: `ASSURE_API_KEY`
- Value: the key.

The Action masks the key in the job log before it prints anything. It sends the key only in the `Authorization` header to the API, over TLS, and never follows a redirect.

## 2. Create a collection role

The Action connects as a role you create for it. Give that role read access to settings and statistics, and nothing more.

Run this as a superuser or a role that can create roles:

```sql
CREATE ROLE assure_collector LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
  PASSWORD '<choose a long random password>';
GRANT pg_read_all_settings, pg_read_all_stats TO assure_collector;
GRANT CONNECT ON DATABASE <your database> TO assure_collector;
```

In these statements `<your database>` is the name of the database to check, or `postgres` for a local server that holds no other database.

The `CONNECT` grant matters when your database revokes `CONNECT` from `PUBLIC` (for example `REVOKE ALL ON DATABASE <your database> FROM PUBLIC`). Without it, the first run stops with `collector_cannot_connect` and the reason `permission denied for database`. Where `PUBLIC` still has `CONNECT`, the grant changes nothing.

Then allow the role to log in from the runner. Add a line to `pg_hba.conf` and reload the server:

```
host  <your database>  assure_collector  <the runner's address>/32  scram-sha-256
```

Rules for this role:

- Create a new role. Use it for nothing else. The checker leaves the collection role out of every reading, so a role your site also uses would hide its own results.
- Grant it only these two roles. The collector refuses a broader role: `pg_monitor` or `pg_stat_scan_tables` in `collection-privileges` stops the Action with exit 2 (`bad_input`) before anything runs, and a role that belongs to either stops it with exit 3 (`collector_refused`). The collector also refuses to run if the role is a superuser, has `CREATEDB`, `CREATEROLE`, `REPLICATION` or `BYPASSRLS`, or belongs to any other role.
- Allow it to log in through `pg_hba.conf` from the runner's address.

The collector runs a fixed, published set of `SELECT` queries. It writes nothing to your database. The collector asks for a read-only session. A pooler may not pass the request on. The collector runs only fixed SELECT statements either way. The collector records whether the session was read-only, and the job summary says so.

## 3. Store the connection as a secret

Add a second repository secret:

- Name: `ASSURE_PG_CONNECTION`
- Value: a libpq connection string or URI, for example:

```
host=db.example.internal port=5432 dbname=app user=assure_collector password=<the password> sslmode=require
```

`sslmode=require` encrypts the connection but does not check the server's certificate. It works with the self-signed certificate that the Debian and Ubuntu packages set up. `sslmode=verify-full` also checks that the certificate is signed by an authority the runner trusts and names the host you connect to. It is the stronger choice. It needs a certificate the runner trusts: a self-signed server certificate fails it. Give the authority's certificate with `sslrootcert`:

```
host=db.example.internal port=5432 dbname=app user=assure_collector password=<the password> sslmode=verify-full sslrootcert=/path/to/root.crt
```

Test the string from the runner before the first run. Leave the password out and type it at the prompt, so it stays out of your shell history:

```
psql 'host=db.example.internal port=5432 dbname=app user=assure_collector sslmode=require' -c 'SELECT current_user'
```

It prints `assure_collector`. If it does not, the Action cannot connect either.

The Action passes the connection to `psql` through environment variables. The connection stays in your runner: it is never sent to the API, put on a command line or logged.

## 4. Add the workflow

Create `.github/workflows/assure.yml`:

```yaml
name: Assure

on:
  pull_request:
  push:
    branches:
      - main
  workflow_dispatch:
  schedule:
    - cron: "0 3 * * 1"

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

      - name: Install the PostgreSQL client
        run: command -v psql || (sudo apt-get update && sudo apt-get install -y postgresql-client)

      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          profile: ${{ hashFiles('.assure/postgresql-declared-model.json') != '' && 'postgresql-declared-model' || 'postgresql-observed-baseline' }}
          connection: ${{ secrets.ASSURE_PG_CONNECTION }}
          collection-role: assure_collector
          collection-privileges: pg_read_all_settings,pg_read_all_stats
          fail-on: fails
          output: assure-verdict.json

      - name: Keep the verdict
        if: always()
        uses: actions/upload-artifact@<full commit sha of the release you trust>
        with:
          name: assure-verdict
          path: ${{ steps.assure.outputs.verdict-path }}
```

The job is named `assure`, so it never shares a name with your repository's own jobs, such as a `check` job that a ruleset requires. A workflow you added earlier whose Assure job is named `check` keeps working. Rename that job to `assure`, so your own required `check` reads only your own job; if a ruleset or branch protection requires Assure's job, require `assure`.

Use `@v0` on the `Symbolia-Assurance/assure-action` line. It moves to each new release when Symbolia publishes, so you get fixes without editing your workflow. A moving ref runs what Symbolia last published; every release is first served by production and reviewed before merge, and each release also has an immutable tag `v0.1.N`. If your repository admits only actions pinned to a commit SHA, set `tag` to the release tag you selected. Then `git ls-remote https://github.com/Symbolia-Assurance/assure-action "refs/tags/$tag" "refs/tags/$tag^{}"` prints the release's commit SHA (on the `^{}` line when the tag is annotated, else on its only line), and each release's notes print the line to copy. Write the `uses:` line as `Symbolia-Assurance/assure-action@<40-hex sha> # <selected release tag>`, so the comment names the release the SHA belongs to, and move both together to a newer release.

To freeze, pin a full 40-character commit SHA of `Symbolia-Assurance/assure-action` in place of `@v0`; in a clone, `git -C assure-action rev-parse HEAD` prints it. If your repository requires SHA pins, pin the commit that `@v0` resolves to; `gh api repos/Symbolia-Assurance/assure-action/commits/v0 -q .sha` prints it. Pin every third-party action to the full commit SHA of the release you trust. The `source:` line of `skills/assure/VERSION` names another commit: the Assure source commit the Action was built from. It is not a commit of the Action repository, so it never goes in a `uses:` line. The `pin:` line of `skills/assure/VERSION` says the same: the build cannot know which Action commit you pin, so it names none.

This workflow runs on every pull request, on every push to `main`, when you start it by hand, and once a week. Change `main` if your default branch has another name. A pull request from a fork gets no repository secrets from GitHub, so `api-key` is empty there and the Action stops with `bad_input` (exit 2). GitHub gives such a run no identity token either. With `id-token: write` under `permissions:` (section 1), you can leave out the `api-key` line. The template above already does: it signs in with the workflow's GitHub identity, so you store no key. To use a stored key instead, pass it to the step:

```yaml
      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          api-key: ${{ secrets.ASSURE_API_KEY }}
```

**A PostgreSQL your CI already starts.** When your workflow runs PostgreSQL as a service container and loads your schema, check that server: add the same `services:` block and schema step to this job, then create the collection role (section 2) in a step before the check, with a password that exists only in CI. Give the connection inline, for example `connection: host=localhost port=5432 dbname=postgres user=assure_collector password=<the CI-only password>`. That password guards a database that lives only for the length of the job, so it is not a secret; for any other database, pass `connection` from a secret (the inputs table). The runner cannot read the container's files, so copy the server's configuration files out of it in a step before the check and pass the folder as `data-dir`, for example `mkdir pgdata && d=$(docker exec ${{ job.services.postgres.id }} printenv PGDATA) && for f in postgresql.conf postgresql.auto.conf pg_hba.conf pg_ident.conf postmaster.opts PG_VERSION; do docker cp ${{ job.services.postgres.id }}:$d/$f pgdata/; done` (`postgres` is the service's name; the image's `PGDATA` is its data directory) and `data-dir: pgdata` in the step's `with:`. Without them the readings that need those files read as recorded gaps that name them (section 6, option c). The two grants on `pg_hba_file_rules` in the role step let the collector read the server's own parse of pg_hba.conf without `data-dir`, so the host authentication rules are still checked.

This workflow uses the intent-free profile, which needs no declaration. To check against a declaration you write, use `postgresql-declared-model` with collected files (references/postgres-local.md, section 9).

On `postgresql-observed-baseline`, a declaration committed at `.assure/postgresql-declared-model.json` (where merging Assure's proposal pull request puts it) or `.assure/declaration.json` (one of another profile's `schema` is passed over) makes the same run also check `postgresql-declared-model`. In `mode: api` that is two checks, each charged, and the job summary says "two checks charged". To run one check, set `profile: postgresql-declared-model` to run the declared profile alone, or leave the declaration out of the checkout to run the observed profile alone.

The runner must reach your database and `api.openpremise.com`. For a database on a private network, use a self-hosted runner inside that network with outbound HTTPS.

**A database your CI builds from your migrations.** This is the default for a private database: the runner never reaches your production database, and CI builds the same schema in a PostgreSQL that lives only for the job. The whole job, with a service container, your bootstrap SQL and your migrator, then the collection role (section 2), then the check:

```yaml
name: Assure

on:
  pull_request:
  push:
    branches:
      - main

permissions:
  contents: read

jobs:
  assure:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      id-token: write
      pull-requests: write
    services:
      postgres:
        image: postgres:18
        env:
          POSTGRES_PASSWORD: <the CI-only superuser password>
        ports:
          - 5432:5432
    env:
      DATABASE_URL: postgresql://postgres:<the CI-only superuser password>@localhost:5432/postgres
    steps:
      - name: Check out the repository
        uses: actions/checkout@<full commit sha of the release you trust>

      - name: Set up Python 3.14
        uses: actions/setup-python@<full commit sha of the release you trust>
        with:
          python-version: "3.14"

      - name: Install the PostgreSQL client
        run: command -v psql || (sudo apt-get update && sudo apt-get install -y postgresql-client)

      - name: Wait for PostgreSQL
        run: until pg_isready -d "$DATABASE_URL"; do sleep 1; done

      - name: Run the bootstrap SQL
        run: psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f <your bootstrap SQL file>

      - name: Apply the migrations
        run: <your migrator's command, reading DATABASE_URL>

      - name: Create the collection role
        run: psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "CREATE ROLE assure_collector LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '<the CI-only password>';" -c "GRANT pg_read_all_settings, pg_read_all_stats TO assure_collector;" -c "GRANT SELECT ON pg_catalog.pg_hba_file_rules TO assure_collector;" -c "GRANT EXECUTE ON FUNCTION pg_catalog.pg_hba_file_rules() TO assure_collector;"

      - name: Copy the server's configuration files
        run: mkdir pgdata && d=$(docker exec ${{ job.services.postgres.id }} printenv PGDATA) && for f in postgresql.conf postgresql.auto.conf pg_hba.conf pg_ident.conf postmaster.opts PG_VERSION; do docker cp ${{ job.services.postgres.id }}:$d/$f pgdata/; done

      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          profile: ${{ hashFiles('.assure/postgresql-declared-model.json') != '' && 'postgresql-declared-model' || 'postgresql-observed-baseline' }}
          connection: host=localhost port=5432 dbname=postgres user=assure_collector password=<the CI-only password>
          collection-role: assure_collector
          collection-privileges: pg_read_all_settings,pg_read_all_stats
          data-dir: pgdata
          fail-on: fails
          output: assure-verdict.json

      - name: Keep the verdict
        if: always()
        uses: actions/upload-artifact@<full commit sha of the release you trust>
        with:
          name: assure-verdict
          path: ${{ steps.assure.outputs.verdict-path }}
```

Leave out a step your CI does not have: with no bootstrap SQL, drop that step. The job grants `contents: write` beside `pull-requests: write` so that the first run proposes its draft: it opens `Assure: proposed intent — review and merge to accept` with the draft at `.assure/postgresql-declared-model.json`, each key to confirm with where it was read. Check each key, fix what is wrong on its branch, and merge it to accept it. GitHub lets the workflow token open the pull request only when the repository allows it: in Settings, Actions, General, tick "Allow GitHub Actions to create and approve pull requests". GitHub may hold the Assure check on that pull request as awaiting approval (`action_required`): someone with write access clicks **Approve and run** in the box at the bottom of the pull request's Conversation tab (or on the run's page under Actions). Once it is merged, the same workflow, with no edit, runs `postgresql-declared-model` against the committed `.assure/postgresql-declared-model.json` in place of the observed reading, and sends the committed `requirements.md` (the `requirements` input is left unset, so the Action reads the repository-root file); `contents: write` can then go back to `read`. On `pull_request` the checkout is the merge commit, so the run on the proposal pull request itself already reads its draft that way. Keep `actions/checkout` before the Assure step: in a job with no checkout nothing is proposed, and one notice after the verdict's notices and the job summary's "Declaration pull request" section say "not proposed: this job has no checkout; add actions/checkout before the Assure step".

## 6. Managed PostgreSQL and configuration files

> - [ ] The runner can read the server's configuration files, or has copies it can read (section 6). Managed PostgreSQL: skip this line.

Some facts live in configuration files: `postgresql.conf` and the files it includes, `postgresql.auto.conf`, `pg_hba.conf`, `pg_ident.conf` and `postmaster.opts`. The collector finds them through the server's own settings and reads them from the runner's filesystem.

With a connection and no data directory, the runner cannot read those files. This is the usual case for managed PostgreSQL. A reading that needs a fact from a file then reads **not observed**. Where the checker cannot represent the input without the file, as with a missing `pg_hba.conf` or `postgresql.conf`, the readings that use it read **representation**. When `pg_hba.conf` was not collected but the collection role can read `pg_hba_file_rules` (the server's own parse of the file), the checker reads the client-authentication rules from that view and cites `raw/catalog_snapshot.json#pg_hba_file_rules`; a collected `pg_hba.conf` wins over the view. The client-authentication and TLS obligations are the ones most affected.

To read the files, run the Action on a self-hosted runner that can read them:

- `data-dir`: the server's data directory, as the runner sees it.
- `config-dirs`: directories that hold configuration files outside the data directory.
  Give one directory per line, or separate them with colons. A path that holds a colon cannot be given here.

The collector reads files only inside `data-dir` and `config-dirs`.

The collector does not copy some include targets. It records each one as "not copied", and the readings that need it read **not observed** or **representation**. These are an absolute `include_dir` in `postgresql.conf`, any absolute include in `pg_hba.conf` or `pg_ident.conf` (an `include`, `include_if_exists` or `include_dir` line on PostgreSQL 16 and later, or an `@file` name), and a relative include that leads above the directory of the main file (`postgresql.conf`, `pg_hba.conf` or `pg_ident.conf`). An absolute `include` or `include_if_exists` in `postgresql.conf` is copied.

Never guess a data directory or a configuration directory: ask the server with `psql -c 'SHOW data_directory'`, `psql -c 'SHOW config_file'` and `psql -c 'SHOW hba_file'`.

The collector asks the server where each file is (`config_file`, `hba_file`, `ident_file`, `data_directory`) and reads each file at that path. One path is moved: a file inside the server's data directory is read from `data-dir` instead. A file outside the data directory, such as Debian's `/etc/postgresql/18/main/pg_hba.conf`, is read at the server's own path, which must lie inside `config-dirs`.

By default the runner cannot read these files. The data directory is mode 0700, and `pg_hba.conf` and `pg_ident.conf` are 0640, owned by `postgres`. There are three ways forward. The examples use Debian or Ubuntu, PostgreSQL 18 and a runner user named `runner`.

The commands for (a) and (b), the two ways to let the runner read the configuration files, are in section 6, with paths for Debian or Ubuntu; show them to the operator and let the operator choose and run one.

**(a) Run on the database host, with the runner in the `postgres` group.**

With the data directory at 0750 when the server starts, PostgreSQL writes `postgresql.auto.conf` and `postmaster.opts` group-readable (0640) from then on; `pg_hba.conf` and `pg_ident.conf` are already 0640 `postgres:postgres`. This gives every file, always current. The cost: the group also reads every table file in the data directory. Prefer (b).

**(b) Give the runner copies, or read access to these files only.** Copy the files inside the data directory to a directory the runner reads, and pass it as `data-dir`.

Inputs: `data-dir: /srv/assure-pgdata` and `config-dirs: /etc/postgresql/18/main`. In the Debian layout, `postgresql.conf` and the `conf.d` include directory are usually readable by every user; check with `ls -l`. The runner reads these configuration files and nothing else. The cost: the copies go stale. Copying the files to some other directory and naming it in `config-dirs` does not work: the collector looks for each file at the path the server reports.

For a runner on another host, put the copies at the same paths the server uses, and the data-directory files in the `data-dir` copy. Run this on the runner host, in a directory that holds copies of the server's files:

```
sudo install -d -m 0750 -o root -g runner /etc/postgresql/18/main /etc/postgresql/18/main/conf.d /srv/assure-pgdata
sudo install -p -m 0640 -o root -g runner postgresql.conf pg_hba.conf pg_ident.conf /etc/postgresql/18/main/
sudo install -p -m 0640 -o root -g runner conf.d/*.conf /etc/postgresql/18/main/conf.d/
sudo install -p -m 0640 -o root -g runner postgresql.auto.conf postmaster.opts /srv/assure-pgdata/
```

When the server keeps every configuration file in its data directory (the layout `initdb` writes), copy all of them, with any include directory at its relative path, into the `data-dir` copy, and leave out `config-dirs`.

**(c) Managed PostgreSQL.** The runner has no access to the server's files. Leave out `data-dir` and `config-dirs`. Every reading that needs a file reads **not observed** or **representation**, with the file named. The readings from the catalog still come back.

### Managed PostgreSQL and connection poolers

Some managed services put a connection pooler in front of the server, and the pooler routes on the login name. Supabase's pooler, for example, takes the login name `assure_collector.<project-ref>`; inside the database the role is `assure_collector`.

- The `user` in `connection` is the login name. Keep it as the service gives it.
- `collection-role` is the role's name inside the database. The collector checks it against `current_user` and `session_user`. When it is not set, it is the user in `connection`.

When the two differ, the Action logs in with the login name and the collector checks the role. If you leave `collection-role` unset behind such a pooler, the collector refuses with `collection_role_mismatch` (`collector_refused`, exit 3), and the reason says which name to set.

Use the session pooler. Assure has run through Supabase's session pooler on port 5432. The collector runs each query in its own `psql` process, one short session per query; a transaction pooler has not been tested.

The collector asks for a read-only session. A pooler may not pass the request on: through Supabase's session pooler the session was not read-only. The collector runs only fixed SELECT statements either way. The job summary states whether the session was read-only.

The runner cannot read a managed server's configuration files, so the readings that need them read **not observed** or **representation**, as above.

## Three things that will look odd today

- **A refused machine (M2, client authentication) when the server has more than six databases or more than six users, as the checker counts them.** It counts the databases that allow connections, plus each one a `pg_hba.conf` rule names, and the login roles, plus each `+group`. The summary names the bound exceeded, for example "databases 7 (cap 6)" or "users 7 (cap 6)". The other machines still read, and the run stays green unless something is disproven. M2 also reads "missing method" today when any `pg_hba.conf` line uses `peer`, `ident` or another external authentication method (the Debian and Ubuntu default `local all postgres peer` included), until the checker bounds those methods.
- **A `pg_hba.conf` rule with a quoted role name, an `@file` list or a regular-expression user reads `representation` or `missing method`, not a verdict.** By default such a run can pass; `fail-on: fails,not_collected` stops it, and any run with a rule Assure does not decide yet. A rule the collector has to withhold (an unclosed quote, for example) appears as `not observed: pg_hba.conf line N (<reason>)`.
- **Readings that read not observed or representation where you might expect a verdict.** On every major the collection role cannot read `pg_hba_file_rules` or `pg_file_settings` (nor, from 15, `pg_ident_file_mappings`), and the collector never reads `pg_subscription.subconninfo`, so the readings that need them read not observed. The search-path readings consider each supported SECURITY DEFINER function and login pair; unread search-path facts or exceeded schema/writer bounds remain named gaps. When pg_hba.conf itself cannot be collected, `GRANT SELECT ON pg_catalog.pg_hba_file_rules TO <your collection role>; GRANT EXECUTE ON FUNCTION pg_catalog.pg_hba_file_rules() TO <your collection role>` lets the collector read the server's own parse of the rules; on a managed service that cannot grant on pg_catalog the rules stay out of scope.
