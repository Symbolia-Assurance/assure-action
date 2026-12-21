# Assure GitHub Action: first run on one page

This page gets a first run to a verdict for a PostgreSQL database. For a Flask, FastAPI, Django or standard-library Python repository, follow [Checking a Python (Flask) repository](QUICKSTART-ACTION.md#14-checking-a-python-flask-repository) in the quick start instead. The full reference is [QUICKSTART-ACTION.md](QUICKSTART-ACTION.md).

## 1. Get an API key

The Action can get one for each run itself, and you store nothing. The workflow in step 4 gives the job `id-token: write` under `permissions:`, with `contents: read` beside it. The Action then signs in with the workflow's GitHub identity and gets a key for that run only.

### Or store a key from your account page

Sign in with GitHub at `https://openpremise.com` and create a key on your account page. The key starts with `asr_`, and you see it once. In your repository, open **Settings → Secrets and variables → Actions → New repository secret**:

- Name: `ASSURE_API_KEY`
- Value: the key.

Then add `api-key: ${{ secrets.ASSURE_API_KEY }}` under `with:` in step 4. A key you pass is used, and the Action does not ask GitHub for an identity token.

## 2. Create the collection role

The Action connects as a role you create for it. Run this as a superuser or a role that can create roles:

```sql
CREATE ROLE assure_collector LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
  PASSWORD '<choose a long random password>';
GRANT pg_read_all_settings, pg_read_all_stats TO assure_collector;
GRANT CONNECT ON DATABASE <your database> TO assure_collector;
```

`<your database>` is the name of the database to check, or `postgres` for a local server that holds no other database. Use the role for nothing else, and grant it only those two roles. The collector refuses a broader role.

Then allow the role to log in from the runner. Add a line to `pg_hba.conf`, then reload the server with `SELECT pg_reload_conf();`:

```
host  <your database>  assure_collector  <the runner's address>/32  scram-sha-256
```

`<the runner's address>` is the address your database sees the runner connect from, which is fixed for a self-hosted runner. A GitHub-hosted runner has no fixed address: when your database admits no such runner, collect the files on a machine that can reach it and pass the folder as `artefacts` ([Using collected files instead of a connection](QUICKSTART-ACTION.md#9-using-collected-files-instead-of-a-connection)).

## 3. Store the connection as a secret

Add a second repository secret, `ASSURE_PG_CONNECTION`, holding a libpq connection string, for example:

```
host=db.example.internal port=5432 dbname=app user=assure_collector password=<the password> sslmode=require
```

Test it from the runner first. It must print `assure_collector`; if it prints an error instead, the Action cannot connect either: check the password, the `pg_hba.conf` line above and that the runner can reach the database.

```
psql 'host=db.example.internal port=5432 dbname=app user=assure_collector sslmode=require' -c 'SELECT current_user'
```

The connection stays in your runner. It is never sent to the API, put on a command line or logged.

## 4. Add the workflow

Create `.github/workflows/assure.yml`:

```yaml
name: Assure

on:
  push:
  pull_request:

concurrency:
  group: assure-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read
  id-token: write

jobs:
  assure:
    runs-on: ubuntu-latest
    steps:
      - name: Check out the repository
        uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09

      - name: Install the PostgreSQL client
        run: command -v psql || (sudo apt-get update && sudo apt-get install -y postgresql-client)

      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          profile: ${{ hashFiles('.assure/postgresql-declared-model.json') != '' && 'postgresql-declared-model' || 'postgresql-observed-baseline' }}
          connection: ${{ secrets.ASSURE_PG_CONNECTION }}
```

Use `@v0` on the `Symbolia-Assurance/assure-action` line. It moves to each new release when Symbolia publishes, so you get fixes without editing your workflow. To freeze, pin a full 40-character commit SHA of `Symbolia-Assurance/assure-action` in place of `@v0`; in a clone, `git -C assure-action rev-parse HEAD` prints it. If your repository requires SHA pins, pin the commit that `@v0` resolves to; `gh api repos/Symbolia-Assurance/assure-action/commits/v0 -q .sha` prints it. Pin every third-party action to the full commit SHA of the release you trust. If your repository admits only actions pinned to a commit SHA, set `tag` to the release tag you selected. Then `git ls-remote https://github.com/Symbolia-Assurance/assure-action "refs/tags/$tag" "refs/tags/$tag^{}"` prints the release's commit SHA (on the `^{}` line when the tag is annotated, else on its only line), and each release's notes print the line to copy. Write the `uses:` line as `Symbolia-Assurance/assure-action@<40-hex sha> # <selected release tag>`, so the comment names the release the SHA belongs to, and move both together to a newer release.

The `source:` line of `skills/assure/VERSION` names another commit: the Assure source commit the Action was built from. It is not a commit of the Action repository, so it never goes in a `uses:` line.

Change `main` if your default branch has another name. A pull request from a fork gets no identity token and no repository secrets from GitHub, so the Action stops there with exit 2.

## 5. Read the verdict

The first line of the job summary, and the Action's last log line, starts with a colour, then says how much was read ("N of 8 machines read, M refused") and the bounds of the result.

- **green** (exit 0): within these bounds, nothing disproven. Green never means more than this.
- **red** (exit 1): something is disproven, and your `fail-on` names it (`fails` by default). Exit 2 is also red: bad input, or an API key that is missing, unknown or revoked. Fix the inputs, the files or the key.
- **yellow** (exit 3): nothing could be read at all, or a typed outcome stopped the check. The failure file holds the reason and what to do.

The summary lists every reading under its status, with its text. The verdict file holds the same readings with their premises, and the Action keeps it as the run's `assure-check-verdict` artifact.

## What is sent

The Action sends the collector's output: catalog facts (roles, memberships, object ACLs, policies, functions, schemas, settings and similar) and, when the runner can read them, your configuration files. Comments in those files and string literals in policy expressions are withheld in the runner, except a setting name written as a standard-quoted `'name'` directly after `current_setting(`, which is sent as written. The collector never reads table contents, password hashes, key material or other sessions' statements. The server deletes the collected facts when the check ends and keeps the verdict for 30 days; on Assure Pro a sealed copy of the collected facts is kept beside the verdict for the paid formalisation, which alone reads it, and no API route returns it (see [DATA.md](DATA.md)).

The report is on by default in `mode: api`: after a verdict the Action asks for it, which sends the verdict record (never your files) through OpenRouter to a model, asking for zero data retention, and `report: false` turns it off; the Action reads the repository-root `requirements.md` by default and sends its text, your own promises; name another file in the `requirements` input, or set `requirements: none` to send none; by default, on every plan, a line of that text that does not match one of the profile's statements word for word also goes to a configured model through OpenRouter, unless an earlier reading of it is kept, drawn from your account's `formalisation` line (with no balance left there, none is sent), and `compile-requirements: false` keeps those lines from it. To turn either off, add it under `with:` in step 4:

```yaml
          report: false
          requirements: none
```

In `mode: api` the Action also sends your repository name and the commit; the server keeps them, and any requirements text it sends, with the check for 30 days.

For more detail, see [QUICKSTART-ACTION.md](QUICKSTART-ACTION.md), "What is sent, and what is never read", "6. Managed PostgreSQL and configuration files" (for managed servers, poolers and configuration files) and "7. The fail-on policy and exit codes".
