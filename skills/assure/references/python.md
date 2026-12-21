# Route 5: a Python (Flask) repository

## 14. Checking a Python (Flask) repository

`python-auth-declared-model` checks how a Flask app signs people in and guards its routes. It reads your code as text and never runs it. It contacts no server of yours, and like every check it is charged by what it sends: USD 0.10 per million input tokens at 4 bytes of file per token.

A whole workflow. It grants `id-token: write` so the Action signs in with your workflow's GitHub identity and you store no key, and `contents: write` and `pull-requests: write` so the Action can open its proposal (below). Set `profile`; leave `artefacts` and `connection` empty:

```yaml
name: Assure

on:
  pull_request:
  push:
    branches:
      - main

permissions:
  contents: write
  id-token: write
  pull-requests: write

jobs:
  assure:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09

      - name: Set up Python 3.14
        uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1
        with:
          python-version: "3.14"

      - name: Assure check
        id: assure
        uses: Symbolia-Assurance/assure-action@v0
        with:
          api-url: https://api.openpremise.com
          profile: python-auth-declared-model

      - name: Keep the verdict
        if: always()
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a
        with:
          name: assure-verdict
          path: ${{ steps.assure.outputs.verdict-path }}
```

If your repository admits only actions pinned to a commit SHA, set `tag` to the release tag you selected. Then `git ls-remote https://github.com/Symbolia-Assurance/assure-action "refs/tags/$tag" "refs/tags/$tag^{}"` prints the release's commit SHA (on the `^{}` line when the tag is annotated, else on its only line), and each release's notes print the line to copy. Write the `uses:` line as `Symbolia-Assurance/assure-action@<40-hex sha> # <selected release tag>`, so the comment names the release the SHA belongs to, and move both together to a newer release.

The Action reads the checked-out repository: its tracked Python files and `requirements.md`, at most 2000 Python files of 512 KiB each and 48 MiB of Python in total, within 2048 upload entries including manifests and a 64 MiB encoded request body. It writes `raw/REPOSITORY.json` (each file's bytes, sha256 and git mode, the commit and the tree id) itself. On the first run, before a declaration exists, when the checkout's read is within its limits and its Python files import no web framework and do not serve HTTP with the standard library, it also reads each tracked `go.mod` outside vendored, `testdata` and virtual-environment folders that is a regular file of at most 1 MiB, in the runner, and never sends it: when one requires `github.com/gin-gonic/gin`, the checkout is a go/gin application, which this profile does not serve, and the run stops with `bad_input` naming that `go.mod` before any file is sent.

### Point Assure at your app

Name the folders that hold your app in `app_roots` in `.assure/declaration.json`, for example `"app_roots": ["app"]`. The first run has no declaration yet, so it reads the whole repository; the draft it proposes fills in `app_roots` from where your app is created. Check that list when you review the draft.

With `app_roots` set, only the Python files in those folders and in your `resource_roots` leave your runner, with `requirements.md` and the few files the check loads by name from outside them. Without it, every tracked Python file in the repository is sent. A declaration whose `app_roots` names no usable folder (such as `"app"`, `["../app"]`, `[]`, `[1]` or `["."]`) is refused before any file is sent: the run stops in your runner with `bad_input`, naming the value and that `app_roots` must be a list of relative folder paths inside the checkout, and the job fails. The failure file at the `output` path (the `verdict-path` output) carries the same refusal in `detail`, for an agent to read: `received` (the `app_roots` value as declared), `accepted_shape` (the form `app_roots` must take), `entries` (what is wrong with each entry, by `index`, or with the value as a whole) and `suggested_app_roots` (the folders where Assure found your Flask app object, an empty list when it found none). The check never needs your tests, fixtures, vendored libraries or virtual environments, so keep them outside the folders you name. An app built by a factory function is read whole, as before, because the check reads every place the factory is called.

Only send files within the approved scope. Use `app_roots` to limit uploads and review the receipt for metered usage. Assure v1 targets 25 free keyless checks per hour per IP. No account is needed. One GitHub owner shares $5 in free credit (50M uncached input tokens) across GitHub Actions and agent checks, including every commit and edits before commit. After that, prepaid use costs $0.10 per million uncached input tokens. Ring-1 cache hits cost $0.00. There are no seat fees.

**The declaration arrives as a proposal.** The check reads your app against a declaration at `.assure/declaration.json`: your app objects, the session key that means "signed in", your guard decorators, the views that sign people in, raise privilege and sign out, and the routes that are public on purpose. On the first run there is none, so the Action sends the bounded repository bytes to the free declaration proposal route, whose drafter uses the checker's own readers, and runs the check on the returned draft. When the repository's Python files import FastAPI or Django and no other web framework, the Action asks the route for that stack's draft (`stack: python/fastapi` or `python/django`) and the pull request says which stack it was drafted for; any other repository is drafted as Flask, except one whose Python files import none of these frameworks and serve HTTP with the standard library's `http.server`: Assure drafts a candidate for `python/stdlib-http` when a module constructs an HTTP server with a named request handler or calls `wsgiref.simple_server.make_server` with a named application. Review the startup location and the credential carrier in the proposal. If the constructor cannot be read, write the assure.identity.declaration/v1 declaration at `.assure/declaration.json`. Assure reads one standard-library shape natively: a module-level literal route table and one dispatcher that calls one guard before it answers, the shape of Assure's own API. For another standard-library app, describe the mapping with an adapter bridge in the same file. The free local self-check verifies the mapping against your code. Hosted bridge checks incur the input charge when they lay out files and launch the native kernel, including checks that return `no_verdict`. Assure waives a `declaration_invalid` refusal even after the kernel executes ([ADAPTER-BRIDGE.md](adapter-bridge.md)). A repository whose Python files import no web framework and whose checkout tracks a `go.mod` that requires `github.com/gin-gonic/gin` (not only `// indirect`) is a go/gin application, which this profile does not serve: Assure drafts nothing for it, and the run stops with `bad_input` naming that `go.mod`. A field the bytes do not give remains unread in the proposal for you to review. When your Flask app loads its configuration by name (`from_pyfile`, `from_object`, `from_envvar`) from a file or module the check reads as outside the repository (flaskr's `app.config.from_pyfile("config.py")` with no `instance/config.py`, or `from_envvar`; a `from_pyfile` or `from_object` name that is not a literal is not read, and drafts nothing), the draft proposes `instance_config: "constants-only"` as a field to confirm, read at that call: keep it only if that configuration assigns constants.

Assure never commits to your branches; it opens one pull request proposing each profile's draft at its own path under .assure/; merging it is the acceptance. The pull request, `Assure: proposed intent — review and merge to accept`, comes from Assure's own branch `assure/declaration-proposal` into your base branch (the pull request's base, or your default branch on a push), and changes only the drafts' files: python-auth's `.assure/declaration.json` and `postgresql-declared-model`'s `.assure/postgresql-declared-model.json`, side by side when both profiles run on one repository, its description holding one section per file. Its description and the job summary list each field to confirm with the file and line it was read from. A later run updates the same pull request, keeping the other profile's file, in the shallow checkout `actions/checkout` leaves too; it never opens a second one. Its description opens by naming each file this run is proposing (the draft, and any file committed with it). A branch on an older base tip, or one holding a file its description does not name (a proposal opened before one pull request carried both profiles), is rebuilt from the base branch's tip, carrying over each file on the branch (each draft, and any file committed with a draft) whose section its description holds and the base branch lacks (with that section); a file it does not name is left behind.

Which profiles draft intent: `python-auth-declared-model` drafts `.assure/declaration.json`; `postgresql-declared-model` reads the declaration supplied with the run, and drafts one only on its own connection run with no PostgreSQL declaration at `.assure/declaration.json` in the checkout (a file of another schema there is not one), proposing it in Assure's pull request (the job summary of a run not bounded by a draft says so in an "Intent" section); `postgresql-observed-baseline` writes its proposal beside the verdict (`assure-declaration-proposal.json`) and, inside a git checkout with a workflow token, proposes it at `.assure/postgresql-declared-model.json` in Assure's pull request; `http-observed-baseline` and `mysql-declared-model` have no intent drafter yet, and the job summary of a run of either that reaches a verdict says so in an "Intent" section: an `http-observed-baseline` check reads only what was observed, a `mysql-declared-model` check reads the declaration supplied with the run.

Read the draft in that pull request. Edit any field that is wrong on its branch. Merge it to accept.

When your Flask repository has no `requirements.md`, the same pull request also proposes a starter one: the promises your app makes, drafted from what Assure read in your code, one per line, such as `- R1 [auth]: No route outside the declared public routes is reachable without signing in.` It holds only promises the check decides on your app: sign-in on every route that is not public, role guards when your app has one, sign-out when it has a sign-out view, and the second factor and step-up only when your app declares them. Its last line, "Add your own promises below, one per line.", invites your own. Edit it on the branch; merging the pull request accepts it. A repository that already has a `requirements.md` gets no starter. Once it is merged, every api-mode check that leaves the `requirements` input unset, or names `requirements.md`, reads it: the Action reads the repository-root `requirements.md` by default (docs/DATA.md); `requirements: none` or another file, and local mode, do not read it.

GitHub may hold the Assure check on that pull request as awaiting approval (`action_required`): someone with write access clicks **Approve and run** in the box at the bottom of the pull request's Conversation tab (or on the run's page under Actions).

Until the declaration is on your base branch, the result is bounded by the draft. The log says "bounded by an unaccepted declaration draft", the job summary says where the draft is, and the step output `declaration` is `unaccepted-draft`. After the merge, every run reads the accepted file and the bound goes.

GitHub lets the workflow token open a pull request only when the repository allows it: in Settings, Actions, General, tick "Allow GitHub Actions to create and approve pull requests". When the workflow lacks `contents: write` or `pull-requests: write`, that setting is off, or the run is on a pull request from a fork, the check still runs, bounded, and the job summary carries the draft in full with one sentence naming the two permission lines. The summary also carries a **Commit this draft** link: GitHub's prefilled new-file form (`https://github.com/<owner>/<repo>/new/<branch>` with the path and the draft filled in, on the branch the proposal targets: the pull request's base branch, else the repository's default branch), so accepting the draft stays one click with no setting changed. When that branch cannot be read (a push run with no workflow token, or the repository could not be read) or the link would pass 8000 characters, the summary instead names the path at which to commit the draft shown below it. The observed PostgreSQL profile's summary carries such a link only when withholding left its draft unchanged; a draft holding your policy literals gets none, since the summary never shows them.

## Check each release

When you publish a release, the Action can check the release commit and write a release report: every promise in your `requirements.md`, read as holds, broken or not established, and each broken one with its one-line fix. From the second release on, the report compares with the previous release and adds a **Fixed since** section named for the previous release's tag (each promise that went from broken to holds) and a **Newly broken since** section.

Add `release` to the workflow's triggers, beside the triggers it has:

```yaml
on:
  pull_request:
  push:
    branches:
      - main
  release:
    types:
      - published
```

The job's `permissions:` need `contents: write` for the report to be added to the release notes; the Python route's workflow grants it already. Without it the report is in the job summary only, and the log carries one notice naming the line. The check is the same check as on a pull request, on the commit the release tag names. It is charged as any check is. A release returns the stored verdict when its full request basis matches the earlier check; recollected files, changed inputs or a fresh HTTP identity binding can create a new check on the same commit. The notes the maintainer wrote are kept: the report is added after them, and when they cannot be read (the releases list fails to answer and the event carries none) the report stays in the job summary only, with one warning in the log.

The report finds the previous release by its publication time (drafts never count). It reads that release's states from the last line the report left in its notes, a hidden HTML comment. When the notes have no report, it reads the states Assure stored for the previous tag's commit, through `GET /v1/requirements/{id}/history` with the same key. That route is free, and Assure keeps a check for 30 days. A release published more than 30 days after the previous one compares through the notes only. When that route answers for none of the promises, the report says the previous release could not be read and makes no comparison, with one warning in the log. Editing the report's lines in the notes changes what the next release compares with. The Action reads one page of the releases list, 100 releases, drafts included: a repository with 100 or more releases gets no comparison. When the previous release cannot be read the report says so and makes no comparison, and the log carries one warning naming the reason, such as the 100 or more releases, a publication time with no timezone, a release row that cannot be read, or the current release missing from the list.

A tag pushed with no release (`push` with `tags:`) gets the same report in the job summary. There are no release notes to write it to.
