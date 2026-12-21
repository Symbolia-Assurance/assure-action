## Instructions of this skill, not from the documents

- Choose the route from the repository and stated task; ask for the one data consent and only on an already-consented fallback for the separate GitHub-setting permission, each with its tradeoff.
- A section number in this skill names a numbered heading of the skill file the sentence names, or of the file the sentence is in; the skill folder carries every section it names.
- If the database is on Supabase, tell the operator so before any grant; do not grant `pg_monitor` and do not set it in `collection-privileges`.
- Show `docs/DATA.md` before the first run. Show the exact files and ask before committing collected files to the repository. On a yes, commit only approved, screened files. Anyone with repository access can read them in its history. On a no, keep them out of Git. Never commit secrets.
- Never guess a data directory or a configuration directory: ask the server with `psql -c 'SHOW data_directory'`, `psql -c 'SHOW config_file'` and `psql -c 'SHOW hba_file'`.
- If this folder was copied without its checkout, install the Action at `@v0`; never guess a commit.
- Replace the example endpoint values with the operator's own; keep the top-level keys and the seven flags as shown.
- Before the run, check that the first line of each captured head begins with `HTTP/1.1`.
- Set up the Assure GitHub Action on a repository and read its result.
- On the Python route, release checks are a separately requested feature outside initial setup, adding one run per release and needing `contents: write` to write the report into the release notes (references/python.md, "Check each release").
- The commands for (a) and (b), the two ways to let the runner read the configuration files, are in references/postgres.md, section 6, with paths for Debian or Ubuntu; show them to the operator and let the operator choose and run one.

## Rules for an agent

When an agent sets up or runs the Action for you, these rules hold for it, as they do for you.

- Before it submits a contribution (an adapter bridge, a proposed formal model, or a coverage request that carries code locations) it asks "Would you like to submit this data to improve Assure's coverage of your requirements?", naming the files, lines or model it would send.
- On a yes, send only the approved contribution for review. On a no, send nothing and continue.
- It asks nothing about the report or the requirements text: they are defaults with opt-outs.
- Do not fabricate facts, edit redacted evidence, change database permissions to accommodate the checker, or change the pins to conceal a gap.
- Report the first line and each reading as the summary states it: a missing fact is reported as missing, with the place it was looked for.
- It shows you every command that changes your server, its files or its roles, and you run it.
- During normal served setup it uses its own GitHub access to open the setup pull request and changes no repository setting. Only on the fallback, after the initial data yes and a 404 or oversized setup request, it asks whether to turn on "Allow GitHub Actions to create and approve pull requests" when that setting is off. This is permission to change a repository setting, separate from the one data consent; it does not ask again to send the files. It reads the setting with `gh api repos/{owner}/{repo}/actions/permissions/workflow` and changes it only on that permission yes, with existing access, using `gh api -X PUT repos/{owner}/{repo}/actions/permissions/workflow -F can_approve_pull_request_reviews=true`. A setting no keeps it off: the job summary carries the drafts and a Commit this draft link instead. Release checks are a separately requested feature, outside initial setup. A contribution question is separate, only for an actual coverage gap, and names what would be sent.
- A run that read nothing never goes green: it is yellow and exits 3. When no obligation on the machines read holds, the first line says "nothing could be established". It never means "no issues".
- Outside the files and sends covered by your DATA.md consent, this rule holds: Never send your configuration files, your connection string or your API key.
- Create a new role. Use it for nothing else. The checker leaves the collection role out of every reading, so a role your site also uses would hide its own results.
- Grant it only these two roles. The collector refuses a broader role: `pg_monitor` or `pg_stat_scan_tables` in `collection-privileges` stops the Action with exit 2 (`bad_input`) before anything runs, and a role that belongs to either stops it with exit 3 (`collector_refused`). The collector also refuses to run if the role is a superuser, has `CREATEDB`, `CREATEROLE`, `REPLICATION` or `BYPASSRLS`, or belongs to any other role.

## Local MCP setup

In an agent with the v1 `assure` tool, use `/assure` to check a question or the repository requirements. Review the files and get permission before sharing them. With approval, set up both checks in this session. Keep GitHub Actions on OIDC with `id-token: write` and leave the `api-key` input unset. Register `assure` in the current coding agent's local MCP configuration. Open the latest release page at `https://github.com/Symbolia-Assurance/assure-action/releases/latest`. Download assure-mcp.pyz and its SHA-256 checksum into the same directory. Run `shasum -a 256 -c assure-mcp.pyz.sha256` and continue when it prints `assure-mcp.pyz: OK`. For local setup, see `docs/MCP.md`. Resolve `ASSURE_MCP_ARCHIVE` and `ASSURE_REPO_ROOT` to the actual absolute paths before registering. With Claude Code, run:

```sh
claude mcp add assure -- python3.14 -I -B "$ASSURE_MCP_ARCHIVE" --repo "$ASSURE_REPO_ROOT" --keyless --api-url https://api.openpremise.com
```

Use the same stdio command in another agent's MCP configuration. Pass the same explicit `--api-url` to that command. Use keyless mode for initial setup and leave GitHub identity in the Actions runner. Keep local MCP registration out of the pull request. If the archive is unavailable, finish the pull request and report the file needed to complete local setup.

After the data yes and before handing back, use the registered MCP server to run `assure_check` for the agreed source scope. If the agent cannot reload its MCP configuration in this session, run the archive with `start` and the same local repository and endpoint arguments. Apply the same path selection with `--only` when consent covers a subset. Use `assure_check_diff` after edits. Report the first local result with the pull request result. Only when the limit is reached or credit runs out, relay the returned next step and link. Get approval before connecting an account.

MCP excludes `.env` and credential files, refuses recognized GitHub tokens and private keys in inputs, and never uses GitHub CLI credentials. GitHub Actions OIDC stays in the runner.

To use these account endpoints, sign in with GitHub and use your account's API access. Eligible charges can draw from the shared starter credit. Add prepaid credit when needed. To switch the registered local MCP server to account access, remove `--keyless` and configure its `ASSURE_API_KEY` in the local agent environment.

## Approving a request in your tool

Your coding tool may ask you to approve sending the setup files to Assure, or reading Assure's reply from a saved file, even after your yes. That is a normal one-time approval, like any tool that asks before it sends files. The agent stops and names the one request: `POST /v1/setup` at `https://api.openpremise.com` (or your `api-url`) with the files you agreed to send, or the saved reply it reads. Approve that one request in your tool and setup carries on; nothing else is sent and nothing else changes. The agent makes the request exactly as it named it and never reworks a command to get around the approval.
