"""The Action's client of the hosted Assure API (DIRECTOR-DIRECTION-SERVE-003; DD-054). The only module of the Action
that opens a network connection.

    c = Client(base_url, api_key)
    listing = c.profiles()                                  # GET /v1/profiles
    envelope = c.submit(profile_id, files, fail_on)          # POST /v1/checks, then GET /v1/checks/{id} while 202
    record = c.report(check_id)                               # serve-014: POST, then GET /v1/checks/{id}/report while 202
    status, doc = GitHub(api_url, token).call('POST', path, doc)  # serve-102 r2: the declaration proposal's pull request

Rules:
- `base_url` is `https://<host>[:port][/prefix]` with no userinfo, query or fragment; `http://` only for a loopback host
  (127.0.0.1, ::1, localhost). TLS verification is the default context's and is never turned off. A redirect is never
  followed (the key could otherwise reach another host): a 3xx answer is `api_error`. Loopback requests use no proxy.
- The key goes only in `Authorization: Bearer`. No error text holds the key, a request body or a response header.
- One submit sends one `Idempotency-Key` (32 hex) and reuses it on every retry, so the server creates and charges the
  check once. By default it is random; `key_from_bundle=True` (serve-023, the Action's default) derives it from the
  request's content with `check_key`, so a later submit of the same request gets the stored check back (the server's
  idempotency: 200 with the stored envelope, not charged again) and a changed byte is a new check. serve-035 (DD-094
  §7 (4)): fail-on is applied at render on the stored verdict, so the key leaves it out: one bundle under any policy is
  one key, one check and one charge, and each answer is decided under the fail-on this submit sends.
- Delivery failures (refused or reset connection, DNS, TLS, timeout, a 5xx with no failure envelope, a body that is not
  bounded JSON or has no known schema, a body over 128 MiB: the server's 64 MiB stored-result bound and as much again for
  what serving adds to a stored verdict, issue #2595) are retried on the same route with bounded backoff (3
  attempts by default), then raised as `api_unreachable` (connection) or `api_error` (bad answer). On the check's POST
  and on the poll of a sent check, a connection-level failure or a 5xx without a failure envelope means the API is
  unavailable (issues #2589 #2590 #2591 #2598 #2603, REG-045/046/047/054/059: the API away for twenty seconds while
  the server kept the verdicts): past the attempts the Action keeps retrying with `UNAVAILABLE_WAIT_S` backoff while
  those waits, summed over the check's send and all its polls, stay within `total_wait_s` (one budget per check, so a
  later poll never opens a second window), the check's wall bound does not run during them, and the outcome names stay
  as they are; the reason then names the attempts and the seconds waited. `server_busy` is
  retried the same way, except that a `Retry-After` of at most 60 s is waited in place of the backoff (issue #2298:
  a full queue names `check_timeout_s`), and so is a longer one while the call's server_busy waits stay within
  `total_wait_s` (issue #2475: a check wall bound above 60 s). On the check's POST a named server_busy wait of at least
  1 s is also kept past the attempts while the call's server_busy waits plus that one stay within `total_wait_s`
  (issue #2479: a queue full for more than two windows); the sign-in and the other routes keep the attempts. `rate_limited` waits for `Retry-After` when it is at most 60 s, and sends
  again while the waits it honoured stay within `total_wait_s` (each counted as at least 1 s; issue #2450: another job
  of the account can take the slot the first wait freed; issue #2465: a herd of them can outlast `attempts` waits).
  A typed failure envelope is raised as a Refusal with the server's outcome, reason and check id (an outcome name
  this client does not know is `api_error`), and `detail.answered` naming the request the API answered: 'profiles', 'check' or 'poll' (a refused
  poll also carries `detail.sent_check_id`, the id from the 202); `unauthenticated`, `key_expired`, `bad_input`, `oversize_input`, `unknown_profile`, `credit_exhausted`,
  `profile_not_servable` and every outcome of a check that ran are never retried.
- A 202 is polled with bounded backoff until a final envelope or `total_wait_s`, then `checker_timeout`; a poll that
  could not reach the API (`api_unreachable` after its attempts) is polled again while that wait lasts, and raised once
  it is spent (issue #2599, REG-055: a short outage while a sent check runs is not the run's end); that wait is
  counted from the submit, less the `rate_limited` and `server_busy` `Retry-After` waits the check's POST honoured
  (issue #2456, issue #2475: the waits that got the check admitted do not eat the time it is given to finish).
- `fail_on` is sent in its canonical form (`canonical_fail_on`, serve-025's, carried by serve-035: lower case, no
  spaces, each word once, sorted); the server checks it against the profile and decides the exit. The poll of a 202
  sends it too (`GET /v1/checks/{id}?fail_on=...`), so the verdict is decided under it.
  `allow_partial=True` adds `allow_partial=1` to the query; false sends nothing (the server's default).
- `scope`, `scope_binding` (the body's form, {<map>: {id: token}[, <record>: {...}]}, serve-010) and
  `accepted_scope_ref` are request-body fields when given, never `files` entries; unset, the body is byte for byte what
  it was. The server checks them against the profile row (serve-006 gap 1).
- `report(check_id)` (serve-014) asks for a verdict's claim-tree report: `POST /v1/checks/{id}/report` with an empty
  body, then `GET` the same route while 202, with the same backoff and `total_wait_s` bound (past it, `api_error`); a
  typed refusal carries `detail.answered = 'report'`. The answer must be a report record (`assure.serve.report/v1`,
  status written or withheld), else `api_error`. `allowance_exhausted` is never retried.
Every failure is a typed Refusal; nothing here returns a pass that did not come from the server.

`allow_list(listing, profile_id)` builds a profile's allow-list from `GET /v1/profiles`: exact paths and full-match
patterns, each with a byte cap, plus the API's global limits. It has the attributes `serve.bundle` reads (`id`,
`required`, `optional`, rules with `path`, `pattern`, `max_bytes`, `matches`), so `serve.bundle.from_directory` and
`check_files` bound an upload in the runner with the same rules the server applies again. Its `scope` is the listing's
`{max_ids, binding[, records]}` for a row whose scope comes with the request (the binding map's name and the record
names, so the Action can check the keys of the `scope_binding` it sends), else None.
"""
from __future__ import annotations

import datetime
import hashlib
import http.client
import json
import os
import re
import secrets
import ssl
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from serve import bundle, is_development
from serve.outcomes import EARLIER_API, OUTCOMES, UNBOUND, UPGRADE_URL, Refusal
from serve.secrets import KEY_RE

VERDICT_SCHEMA = 'assure.serve.verdict/v1'
FAILURE_SCHEMA = 'assure.serve.failure/v1'
REPORT_SCHEMA = 'assure.serve.report/v1'
SHADOW_SCHEMA = 'assure.serve.shadow-graph/v1'
LINT_SCHEMA = 'assure.serve.lint/v1'
FEEDBACK_SCHEMA = 'assure.serve.feedback/v1'
FEEDBACK_BODY_BYTES = 16384
FEEDBACK_RESPONSE_BYTES = 65536
FEEDBACK_LIMITS = bundle.Limits(body_bytes=FEEDBACK_BODY_BYTES, json_depth=32)
FEEDBACK_RESPONSE_LIMITS = bundle.Limits(body_bytes=FEEDBACK_RESPONSE_BYTES, json_depth=32)
FEEDBACK_ID_RE = re.compile(r'fb-([0-9]{8})-[0-9a-f]{16}')
DEFAULT_URL = 'https://api.openpremise.com'
STDLIB_PROFILE = 'python/stdlib-http'
LOOPBACK = frozenset({'127.0.0.1', '::1', 'localhost'})
# issue #2592 (REG-048): at least serve/worker.py MAX_RESULT_BYTES (serve/store.py MAX_VERDICT_BYTES), the largest stored
# result; issue #2595 (REG-051): the API serves a stored verdict with more on it (the replay marker, a fail-on
# re-decision, a free account's upgrade line), so the bound is twice the stored one
MAX_RESPONSE = 2 * 64 * 2 ** 20
RESPONSE_LIMITS = bundle.Limits(body_bytes=MAX_RESPONSE, file_bytes=MAX_RESPONSE, files=1, json_depth=128)
UNAVAILABLE_WAIT_S = (1, 2, 4, 8, 15)                 # waits past the attempts while the API is unavailable (REG-045..059)
UNAVAILABLE_ROUTES = frozenset({'check', 'poll'})     # the routes that wait: an unsent check (same idempotency key), a sent one
MAX_KEY = 512
MAX_RETRY_AFTER_S = 60
RETRY_TYPED = frozenset({'server_busy'})
CHECK_ID_RE = re.compile(r'[0-9a-f]{32}')
SHADOW_JOB_ID_RE = re.compile(r'[0-9a-f]{64}')
SHADOW_WAIT_SECONDS = 300
SHADOW_RESPONSE_TIMEOUT = 90
_KEY_OK = re.compile(r'[\x21-\x7e]+')
_TEXT_CAP = 300
_CLIENT_KEYS = frozenset({'check_id', 'answered', 'sent_check_id', 'server_charged', 'exit_code'})    # set by the client only, never by a server
# issue #1263 (GitHub OIDC sign-in): with no api-key, the Action asks GitHub for this job's OIDC token with this
# audience and exchanges it at OIDC_PATH for a key that lives for the run (at most an hour)
OIDC_AUDIENCE = 'assure'
OIDC_PATH = '/v1/auth/oidc'
MAX_OIDC_TOKEN = 8192
MAX_OIDC_ANSWER = 65536
OIDC_TIMEOUT_S = 10
_JWT_RE = re.compile(r'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+')
_ASSURE_KEY_RE = KEY_RE  # issue #1819: serve/secrets.py holds the one key pattern
_ISO_Z_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
_GH_ACCOUNT_RE = re.compile(r'gh-[a-z0-9][a-z0-9-]{0,59}')
API_KEY_DIR_NAME = 'openpremise'
API_KEY_FILE_NAME = 'api_key'


_SHADOW_META_BASENAMES = frozenset({
    'COLLECTION-SIDECAR.json', 'REPOSITORY.json', 'LOOKED.json', 'LIBRARY-VERSIONS.json', 'SCOPE.json',
})


def shadow_inline_files(collected_files):
    """Extract UTF-8 repo-relative {'path': '<utf8-text>'} from collected bundle files for ZDR shadow formalisation."""
    if not isinstance(collected_files, dict) or not collected_files:
        return {}
    repo_prefix = 'raw/repository/'
    has_repo = any(isinstance(k, str) and k.startswith(repo_prefix) for k in collected_files)
    out = {}
    for name, raw in collected_files.items():
        if not isinstance(name, str):
            continue
        if has_repo:
            if not name.startswith(repo_prefix):
                continue
            rel = name[len(repo_prefix):]
        elif name.startswith('raw/'):
            rel = name[4:]
            if rel in _SHADOW_META_BASENAMES:
                continue
        else:
            rel = name
        if not rel or rel.startswith('/') or '\\' in rel:
            continue
        try:
            text = bytes(raw).decode('utf-8') if isinstance(raw, (bytes, bytearray)) else str(raw)
        except UnicodeDecodeError:
            continue
        out[rel] = text
    return out


def shadow_request_mode(mode, plan, verdict, requirements):
    """Choose a shadow request from the advertised tier and the completed check."""
    if mode == 'false' or not isinstance(plan, dict) or plan.get('tier') not in ('pro', 'enterprise'):
        return None
    if mode == 'cold-start':
        return mode
    if not isinstance(requirements, str) or not requirements.strip():
        return None
    if verdict.get('cold_start_async_available') is True:
        return 'async'
    rows = verdict.get('requirements')
    if not rows or any(isinstance(row, dict) and row.get('state') not in ('holds', 'disproven')
                       for row in rows):
        return 'shadow'
    return None


def api_key_path(env=None, home=None):
    """Default user-local API key path: `${XDG_CONFIG_HOME:-$HOME/.config}/openpremise/api_key`."""
    mapping = os.environ if env is None else env
    xdg = str(mapping.get('XDG_CONFIG_HOME') or '').strip()
    if xdg:
        return Path(xdg).expanduser() / API_KEY_DIR_NAME / API_KEY_FILE_NAME
    base = Path(home) if home is not None else Path(mapping.get('HOME') or Path.home()).expanduser()
    return base / '.config' / API_KEY_DIR_NAME / API_KEY_FILE_NAME


def resolve_api_key(env=None, home=None, *, warn=None):
    """Resolve an Assure API key across projects:
    1. `ASSURE_API_KEY` environment variable (if non-empty).
    2. `${XDG_CONFIG_HOME:-$HOME/.config}/openpremise/api_key` (regular file, `O_NOFOLLOW`, stripped of `\\r\\n`).
    3. `None` (keyless mode).
    """
    mapping = os.environ if env is None else env
    direct = str(mapping.get('ASSURE_API_KEY') or '').strip()
    if direct:
        return direct
    path = api_key_path(env=mapping, home=home)
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None
    except OSError:
        if callable(warn):
            warn('Ignoring unreadable or symlinked API key file: %s\n' % path)
        return None
    try:
        with os.fdopen(fd, 'rb') as src:
            st = os.fstat(src.fileno())
            if not stat.S_ISREG(st.st_mode):
                return None
            if hasattr(os, 'getuid') and st.st_uid != os.getuid():
                return None
            if st.st_mode & 0o077:
                msg = 'Warning: %s has loose permissions (%04o); run chmod 600 %s\n' % (
                    path, stat.S_IMODE(st.st_mode), path)
                if callable(warn):
                    warn(msg)
                else:
                    sys.stderr.write(msg)
            data = src.read(MAX_KEY + 64)
    except OSError:
        return None
    try:
        key = data.decode('utf-8').strip()
    except UnicodeDecodeError:
        return None
    if not key or len(key) > MAX_KEY or not _KEY_OK.fullmatch(key):
        return None
    return key


def save_api_key(key, env=None, home=None):
    """Atomically persist `key` to `${XDG_CONFIG_HOME:-$HOME/.config}/openpremise/api_key` (dir 0o700, file 0o600)."""
    cleaned = str(key or '').strip()
    if not cleaned or len(cleaned) > MAX_KEY or not _KEY_OK.fullmatch(cleaned):
        raise Refusal('bad_input', 'api-key must be one line of printable text')
    path = api_key_path(env=env, home=home)
    if path.is_symlink() or path.parent.is_symlink():
        raise Refusal('bad_input', 'refusing to write api_key through a symbolic link')
    if path.exists() and not path.is_file():
        raise Refusal('bad_input', 'api_key target must be a regular file')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    tmp = path.parent / ('.api_key.%s.tmp' % secrets.token_hex(8))
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(tmp, flags, 0o600)
    try:
        try:
            os.write(fd, (cleaned + '\n').encode('utf-8'))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.chmod(tmp, 0o600)
        if path.is_symlink():
            raise Refusal('bad_input', 'refusing to write api_key through a symbolic link')
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Every 3xx stays an HTTPError: nothing is re-sent to another location."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _Delivery(Exception):
    """A delivery failure: `kind` is 'unreachable' (connection level) or 'error' (a bad answer)."""

    def __init__(self, kind, reason):
        super().__init__(reason)
        self.kind, self.reason = kind, reason


#: Customer feedback 18 Oct 2026: the rows of a declaration refusal's `detail.faults` the Action keeps (the server
#: serves at most 50), each with these string fields only, every value clipped.
MAX_FAULT_ROWS = 50
FAULT_ROW_KEYS = ('pointer', 'keyword', 'expected', 'text')
UPGRADE_TEXT_CAP = 1000     # issue #4577: a failure's `upgrade` line ends in its url, kept whole (render checks it)
FAULT_TEXT_CAP = 1000       # a row's text names its pointer, keyword and expected shape (at most 240) whole


def _fault_rows(value):
    """The server's `detail.faults` as rows of FAULT_ROW_KEYS strings (each clipped), at most MAX_FAULT_ROWS; a row
    without a string pointer and keyword is left out; [] for anything that is not a list."""
    if not isinstance(value, list):
        return []
    rows = [{k: _clip(f[k], FAULT_TEXT_CAP) for k in FAULT_ROW_KEYS if isinstance(f.get(k), str)}
            for f in value[:MAX_FAULT_ROWS]
            if isinstance(f, dict) and isinstance(f.get('pointer'), str) and isinstance(f.get('keyword'), str)]
    return rows


def _clip(value, cap=_TEXT_CAP):
    s = '' if value is None else str(value)
    s = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', s)
    return s if len(s) <= cap else s[:cap - 1] + '…'


def _digest_of(value):
    """sha256 hex of a JSON value encoded as the request body encodes it, or None for None."""
    if value is None:
        return None
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def canonical_fail_on(text):
    """serve-025, carried by serve-035 (DD-094 §7 (3)): the fail-on words as one canonical query value: each
    comma-separated word stripped of spaces and lower-cased, each once, sorted, joined with commas, so "fails,deviates",
    "fails, deviates" and "deviates,fails" are one policy. An empty word stays (the server still refuses it); None and
    '' are returned as given (no query)."""
    if not text:
        return text
    return ','.join(sorted({w.strip().lower() for w in str(text).split(',')}))


def check_key(profile_id, files, query, *, scope=None, scope_binding=None, requirements=None, repository=None,
              commit=None, provenance=None, compile_requirements=None, requirement_goals=None, release_tag=None):
    """serve-023: the Idempotency-Key of one request, derived from its content: the first 32 hex of
    sha256(canonical JSON of {bundle_sha256, profile, scope_sha256, scope_binding_sha256, requirements_sha256,
    repository, commit, provenance, query}).
    `bundle_sha256` is the digest of the bundle's manifest ([{path, bytes, sha256}] sorted by path, the manifest the
    server computes); `scope_sha256` and `scope_binding_sha256` are the digests of those body fields (null when unset);
    `requirements_sha256` is the sha256 of the requirements text's UTF-8 bytes (the digest the server keeps with the
    check), null when no text is sent; `repository`, `commit` and `provenance` are the body's own values, null when
    unset (serve-025 merge with serve-019), so a new commit on an unchanged bundle is a new check; `query` is the query
    string the server's key compares: serve-035 (DD-094 §7 (4)), every parameter as sent but `fail_on` (`allow_partial`;
    `submit` passes it), so the key never holds the fail-on words. The server compares the body and that query and
    answers a repeated key whose request differs with `bad_input`; fail-on is applied at render on the stored verdict,
    so a repeat under another fail-on is the same check, decided under the fail-on it sends. The key is a digest of the
    whole document, never the bundle digest itself. Issue #2252: `compile_requirements`, when sent, joins the document
    (absent otherwise, so every key made before it is unchanged): the same request with the reading off is another
    check. Issue #2651: `requirement_goals_sha256` (`_digest_of` the goal map), when one is sent, joins it the same way."""
    manifest = [{'path': n, 'bytes': len(files[n]), 'sha256': hashlib.sha256(bytes(files[n])).hexdigest()}
                for n in sorted(files)]
    req = None if requirements is None else hashlib.sha256(requirements.encode('utf-8')).hexdigest()
    doc = {'bundle_sha256': bundle.bundle_sha256(manifest), 'profile': profile_id, 'scope_sha256': _digest_of(scope),
           'scope_binding_sha256': _digest_of(scope_binding), 'requirements_sha256': req, 'repository': repository,
           'commit': commit, 'provenance': provenance, 'query': query or ''}
    if compile_requirements is not None:
        doc['compile_requirements'] = compile_requirements
    if requirement_goals is not None:
        doc['requirement_goals_sha256'] = _digest_of(requirement_goals)
    if release_tag is not None:                  # issue #3850: joins the document only when sent
        doc['release_tag'] = release_tag
    return hashlib.sha256(bundle.canonical_json(doc)).hexdigest()[:32]


def check_base_url(text):
    """(scheme, host, base URL without a trailing slash) or `bad_input`."""
    reason = 'api-url must be https://<host> with no user, query or fragment (http:// only for a loopback host)'
    if not isinstance(text, str) or not text or len(text) > 2048 or re.search(r'[\x00-\x20\x7f-\x9f]', text):
        raise Refusal('bad_input', reason)
    try:
        parts = urllib.parse.urlsplit(text)
        host = parts.hostname
        parts.port                                    # a malformed port raises ValueError
    except ValueError:
        raise Refusal('bad_input', reason) from None
    if (parts.scheme not in ('https', 'http') or not host or '@' in parts.netloc or parts.query or parts.fragment
            or '?' in text or '#' in text):
        raise Refusal('bad_input', reason)
    if parts.scheme == 'http' and host not in LOOPBACK:
        raise Refusal('bad_input', 'api-url must use https:// (http:// is accepted only for a loopback host)')
    return parts.scheme, host, text.rstrip('/')


def request_oidc_token(request_url, request_token, *, audience=OIDC_AUDIENCE, timeout_s=OIDC_TIMEOUT_S, opener=None,
                       attempts=2, sleep=time.sleep):
    """Issue #1263: this job's GitHub Actions OIDC token, from `ACTIONS_ID_TOKEN_REQUEST_URL` (with `audience` added
    to its query) and `ACTIONS_ID_TOKEN_REQUEST_TOKEN` as the bearer. The URL is https (http only for a loopback host);
    a redirect is never followed; one retry on a delivery failure. The answer is bounded JSON with a string `value` of
    three base64url segments, at most MAX_OIDC_TOKEN bytes. Failures are `api_unreachable` / `api_error`; no error text
    holds the request token or the answer."""
    reason = 'GitHub did not return a workflow OIDC token'
    try:
        parts = urllib.parse.urlsplit(request_url)
        host = parts.hostname
    except (ValueError, TypeError, AttributeError):
        raise Refusal('api_error', reason + ' (the request URL is malformed)') from None
    if not host or parts.scheme not in ('https', 'http') or (parts.scheme == 'http' and host not in LOOPBACK) \
            or '@' in parts.netloc or not isinstance(request_token, str) or not request_token \
            or not _KEY_OK.fullmatch(request_token):
        raise Refusal('api_error', reason + ' (the request URL or token is malformed)')
    query = (parts.query + '&' if parts.query else '') + urllib.parse.urlencode({'audience': audience})
    url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, query, ''))
    if opener is None:
        handlers = [_NoRedirect()]
        if host in LOOPBACK:
            handlers.append(urllib.request.ProxyHandler({}))
        if parts.scheme == 'https':
            handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + request_token,
                                               'Accept': 'application/json', 'User-Agent': 'assure-action'})
    outcome, why = 'api_unreachable', 'connection'
    for attempt in range(max(1, int(attempts))):
        if attempt:
            sleep(1)
        try:
            with opener.open(req, timeout=timeout_s) as resp:
                status, data = resp.status, resp.read(MAX_OIDC_ANSWER + 1)
        except urllib.error.HTTPError as e:
            e.close()
            raise Refusal('api_error', '%s (GitHub answered %d)' % (reason, e.code)) from None
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            outcome, why = 'api_unreachable', type(e).__name__
            continue
        if status != 200 or len(data) > MAX_OIDC_ANSWER:
            raise Refusal('api_error', '%s (GitHub answered %d)' % (reason, status))
        try:
            value = json.loads(data.decode('utf-8')).get('value')
        except (ValueError, UnicodeDecodeError, AttributeError):
            value = None
        if not isinstance(value, str) or len(value) > MAX_OIDC_TOKEN or not _JWT_RE.fullmatch(value):
            raise Refusal('api_error', reason + ' (the answer holds no token)')
        return value
    raise Refusal(outcome, '%s (it could not be reached: %s)' % (reason, why))


class Client:
    def __init__(self, base_url, api_key, *, timeout_s=30, total_wait_s=300, attempts=3, opener=None,
                 sleep=time.sleep, clock=time.monotonic, backoff_s=(1, 2, 4), poll_s=(1, 2, 4, 8, 15),
                 max_response=MAX_RESPONSE, sign_in=False):
        self.scheme, self.host, self.base = check_base_url(base_url)
        if sign_in:                              # issue #1263: the one keyless exchange, POST /v1/auth/oidc
            self._auth = None
        elif not isinstance(api_key, str) or not api_key or len(api_key) > MAX_KEY or not _KEY_OK.fullmatch(api_key):
            raise Refusal('bad_input', 'api-key is required in api mode, as one line of printable text; pass it '
                                       'from a secret')
        else:
            self._auth = 'Bearer ' + api_key
        self.key_expires = None                     # issue #1262: the last answer's Assure-Key-Expires, when it had one
        self.plan_bytes = None                      # #4907: the plan's input limit the last listing published, or None
        self._rate_slept = 0.0                      # issue #2456: seconds the last `_call` slept in rate_limited waits
        self._busy_slept = 0.0                      # issue #2475: seconds it slept in honoured server_busy waits
        self._unavailable_slept = 0.0               # REG-045..059: seconds it slept while the API was unavailable
        self._unavailable_waited = 0                # REG-045..059: one budget of those waits per submitted check (<= total_wait_s)
        self.timeout_s = float(timeout_s)
        self.total_wait_s = float(total_wait_s)
        self.attempts = max(1, int(attempts))
        self.sleep, self.clock = sleep, clock
        self.backoff_s, self.poll_s = tuple(backoff_s) or (1,), tuple(poll_s) or (1,)
        self.max_response = int(max_response)
        if opener is None:
            handlers = [_NoRedirect()]
            if self.host in LOOPBACK:
                handlers.append(urllib.request.ProxyHandler({}))
            if self.scheme == 'https':
                handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            opener = urllib.request.build_opener(*handlers)
        self.opener = opener

    def __repr__(self):                       # never the key
        return 'Client(%r)' % self.base

    # ---------- one HTTP exchange ----------
    def _note_key_expires(self, headers):
        value = headers.get('Assure-Key-Expires') if headers is not None else None
        if isinstance(value, str) and value:
            self.key_expires = value

    def _read(self, fp, max_response=None):
        cap = self.max_response if max_response is None else max_response
        try:
            data = fp.read(cap + 1)
        except (OSError, http.client.HTTPException) as e:
            raise _Delivery('unreachable' if isinstance(e, OSError) else 'error',
                            'the answer could not be read (%s)' % type(e).__name__) from None
        if len(data) > cap:
            raise _Delivery('error', 'the answer is larger than %d bytes' % cap)
        return data

    def _exchange(self, method, path, body=None, headers=None, *, timeout_s=None, max_response=None):
        """(status, Retry-After text or None, body bytes); _Delivery on a connection or read failure."""
        h = {'Accept': 'application/json', 'User-Agent': 'assure-action'}
        if self._auth is not None:
            h['Authorization'] = self._auth
        if body is not None:
            h['Content-Type'] = 'application/json'
        h.update(headers or {})
        req = urllib.request.Request(self.base + path, data=body, headers=h, method=method)
        try:
            resp = self.opener.open(req, timeout=self.timeout_s if timeout_s is None else timeout_s)
        except urllib.error.HTTPError as e:
            try:
                self._note_key_expires(e.headers)
                return e.code, e.headers.get('Retry-After') if e.headers is not None else None, self._read(e, max_response)
            finally:
                e.close()
        except urllib.error.URLError as e:
            why = e.reason
            kind = 'TLS' if isinstance(why, ssl.SSLError) else type(why).__name__ if isinstance(why, BaseException) \
                else 'connection'
            raise _Delivery('unreachable', 'the API could not be reached (%s)' % kind) from None
        except (OSError, ValueError) as e:            # timeout, reset, refused; ValueError: a malformed answer line
            raise _Delivery('unreachable', 'the API could not be reached (%s)' % type(e).__name__) from None
        except http.client.HTTPException as e:
            raise _Delivery('error', 'the API answer is malformed (%s)' % type(e).__name__) from None
        try:
            self._note_key_expires(resp.headers)
            return resp.status, resp.headers.get('Retry-After'), self._read(resp, max_response)
        finally:
            resp.close()

    @staticmethod
    def _doc(data):
        try:
            return bundle.parse_json(data, RESPONSE_LIMITS)
        except Refusal:
            raise _Delivery('error', 'the API answer is not bounded JSON') from None

    @staticmethod
    def _typed(doc, status, route):
        """The Refusal for a failure envelope. A known outcome carries `detail.answered = route`, the request the API
        answered: 'profiles' (`GET /v1/profiles`, before anything is collected or sent), 'precheck' (the size
        pre-check `GET /v1/profiles?request_bytes=`, #4907: nothing of the upload was sent), 'check' (`POST /v1/checks`,
        the upload left the runner) or 'poll' (`GET /v1/checks/{id}`, the check was sent). It is set last, so the
        server's own detail can neither unset nor change it; a server `sent_check_id` is dropped (only the client's
        own 202 gives one) (refutation-010 G1, round 2 G1)."""
        name = doc.get('outcome')
        cid = doc.get('check_id')
        detail = {}
        if isinstance(cid, str) and CHECK_ID_RE.fullmatch(cid):
            detail['check_id'] = cid
        if not isinstance(name, str) or name not in OUTCOMES or name in ('api_unreachable', 'api_error'):
            return Refusal('api_error', 'the API answered %s with an outcome this Action does not know: %s'
                           % (status, _clip(name)[:64]), **detail)
        extra = doc.get('detail')
        if isinstance(extra, dict):
            for k, v in list(extra.items())[:16]:
                if isinstance(k, str) and re.fullmatch(r'[a-z_]{1,32}', k) and k not in _CLIENT_KEYS \
                        and (v is None or isinstance(v, (bool, int, float)) or isinstance(v, str)):
                    detail[k] = _clip(v) if isinstance(v, str) else v
            faults = _fault_rows(extra.get('faults'))
            if faults:
                detail['faults'] = faults
            up = extra.get('upgrade')         # issue #4578: a free account's payment link, the server's buy.stripe.com
            if isinstance(up, dict) and isinstance(up.get('url'), str) and UPGRADE_URL.fullmatch(up['url']) \
                    and isinstance(up.get('line'), str) and up['line'].endswith(' ' + up['url']):
                detail['upgrade'] = {'url': up['url'], 'line': _clip(up['line'])}
        if isinstance(doc.get('charged'), bool):
            detail['server_charged'] = doc['charged']    # issue #1103: the charge the server stated, for the failure file
        detail['answered'] = route       # which request the API answered: the page says what left the runner
        refusal = Refusal(name, _clip(doc.get('reason')), **detail)
        upgrade = doc.get('upgrade')     # issue #4577: the server's upgrade line, for the failure file and its renderers
        if isinstance(upgrade, dict):
            kept = {k: _clip(upgrade[k], UPGRADE_TEXT_CAP) for k in ('url', 'line', 'notice')
                    if isinstance(upgrade.get(k), str)}
            if kept:
                refusal.upgrade = kept
        return refusal

    def _call(self, method, path, body=None, headers=None, *, route, deadline=None, timeout_s=None, retry_delivery=True):
        """Send with retries on the same route (`route` names it for `_typed`). Returns (status, doc) for 200 and 202 with a parsed object; raises the
        typed Refusal for a failure envelope, `api_unreachable` or `api_error` once the attempts are spent."""
        rate_waited = 0         # issue #2465 (REG-027): seconds of rate_limited Retry-After honoured, at most `total_wait_s`
        self._rate_slept = 0.0  # issue #2456: the clock's seconds in those waits (submit moves its poll bound past them)
        busy_waited = 0         # issue #2475 (REG-037): seconds of server_busy Retry-After honoured
        self._busy_slept = 0.0  # issue #2475: the clock's seconds in those waits (submit moves its poll bound past them)
        self._unavailable_slept = 0.0   # REG-045..059: the clock's seconds in unavailability waits (submit moves its bound)
        unavailable_waits = 0   # the UNAVAILABLE_WAIT_S backoff spent past the attempts is one budget per check
                                # (self._unavailable_waited, reset by submit), so a second poll never opens a second window
        def remaining():
            if deadline is None:
                return float('inf')
            wait = deadline - self.clock()
            if wait <= 0:
                raise Refusal('checker_timeout', 'the formalisation did not finish within its wait limit',
                              answered=route)
            return wait

        def pause(delay):
            self.sleep(min(delay, remaining()))

        attempt = 0
        last = None
        while True:
            attempt += 1
            try:
                if deadline is None and timeout_s is None:
                    status, retry_after, data = self._exchange(method, path, body, headers)
                else:
                    timeout = min(self.timeout_s if timeout_s is None else timeout_s, remaining())
                    status, retry_after, data = self._exchange(method, path, body, headers, timeout_s=timeout)
                    remaining()
                if 300 <= status < 400:
                    raise Refusal('api_error', 'the API answered with a redirect (%d), which the Action never follows'
                                  % status)
                try:
                    doc = self._doc(data)
                except _Delivery as d:
                    if status >= 500 or status in (200, 202):
                        d.status = status           # a 5xx whose body is not the API's JSON: the API is unavailable
                        raise
                    raise Refusal('api_error', 'the API answered %d without a failure envelope' % status) from None
                if isinstance(doc, dict) and doc.get('schema') == FAILURE_SCHEMA:
                    refusal = self._typed(doc, status, route)
                    if refusal.outcome == 'rate_limited':
                        wait = _retry_after(retry_after)
                        if wait is not None and wait <= MAX_RETRY_AFTER_S \
                                and rate_waited + max(wait, 1) <= self.total_wait_s:
                            rate_waited += max(wait, 1)
                            before = self.clock()
                            pause(wait)
                            self._rate_slept += self.clock() - before
                            attempt -= 1                 # the honoured wait is not a delivery attempt
                            continue
                    wait = _retry_after(retry_after)         # issue #2298: the server's wait, when it names one
                    # issue #2479 (REG-041): past the attempts, the check's POST keeps a named wait of at least 1 s
                    # while this call's server_busy waits plus that one stay within total_wait_s
                    kept = route == 'check' and wait is not None and 0 < wait \
                        and busy_waited + wait <= self.total_wait_s
                    if refusal.outcome in RETRY_TYPED and (attempt < self.attempts or kept):
                        last = refusal
                        # issue #2475 (REG-037): a wait past 60 s (a server whose check wall bound is above 60 s) is
                        # waited while this call's server_busy waits stay within total_wait_s
                        if wait is not None and (wait <= MAX_RETRY_AFTER_S or busy_waited + wait <= self.total_wait_s):
                            busy_waited += wait
                            before = self.clock()
                            pause(wait)
                            self._busy_slept += self.clock() - before
                        else:
                            pause(self._backoff(attempt))
                        continue
                    raise refusal
                if status in (200, 202) and isinstance(doc, dict):
                    return status, doc
                if status >= 500 or status in (200, 202):
                    raise _Delivery('error', 'the API answered %d without a known envelope' % status)
                raise Refusal('api_error', 'the API answered %d without a failure envelope' % status)
            except _Delivery as d:
                last = d
                if not retry_delivery:
                    break
                if attempt >= self.attempts:
                    # REG-045..059: the API is unavailable (a connection failure, or a 5xx without the API's JSON) on the
                    # check's POST or a sent check's poll: keep retrying with backoff while the waits stay within total_wait_s
                    unavailable = route in UNAVAILABLE_ROUTES \
                        and (d.kind == 'unreachable' or getattr(d, 'status', 0) >= 500)
                    wait = UNAVAILABLE_WAIT_S[min(unavailable_waits, len(UNAVAILABLE_WAIT_S) - 1)]
                    if not unavailable or self._unavailable_waited + wait > self.total_wait_s:
                        break
                    self._unavailable_waited += wait
                    unavailable_waits += 1
                    before = self.clock()
                    pause(wait)
                    self._unavailable_slept += self.clock() - before
                    continue
                pause(self._backoff(attempt))
        if isinstance(last, Refusal):
            raise last
        outcome = 'api_unreachable' if last.kind == 'unreachable' else 'api_error'
        waited = ' and %d s waiting for the API' % self._unavailable_waited if self._unavailable_waited else ''
        raise Refusal(outcome, '%s, after %d attempts%s' % (last.reason, attempt, waited), attempts=attempt,
                      **({'waited_s': self._unavailable_waited} if self._unavailable_waited else {}))

    def _backoff(self, attempt):
        return self.backoff_s[min(attempt - 1, len(self.backoff_s) - 1)]

    # ---------- the routes ----------
    def exchange_oidc(self, token):
        """Issue #1263: `POST /v1/auth/oidc` {"token": token}; {key, expires_at, account_id} from the answer, each
        checked for shape (else `api_error`, never quoting the answer). A refused proof is the server's typed
        refusal (`unauthenticated` with `detail.identity`, or `server_busy`)."""
        body = json.dumps({'token': token}, separators=(',', ':')).encode('ascii')
        status, doc = self._call('POST', OIDC_PATH, body, route='sign_in')
        got = {k: doc.get(k) for k in ('key', 'expires_at', 'account_id')}
        if status != 200 or not isinstance(got['key'], str) or not _ASSURE_KEY_RE.fullmatch(got['key']) \
                or not isinstance(got['expires_at'], str) or not _ISO_Z_RE.fullmatch(got['expires_at']) \
                or not isinstance(got['account_id'], str) or not _GH_ACCOUNT_RE.fullmatch(got['account_id']):
            raise Refusal('api_error', 'the sign-in answer is not {key, expires_at, account_id}')
        return got

    def profiles(self):
        """The `GET /v1/profiles` answer (the served profiles' input allow-lists and the global limits)."""
        status, doc = self._call('GET', '/v1/profiles', route='profiles')
        lim = doc.get('limits') if isinstance(doc, dict) else None
        n = lim.get('body_bytes') if isinstance(lim, dict) else None
        self.plan_bytes = n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None
        if status != 200:
            raise Refusal('api_error', 'the profile list answered %d' % status)
        return doc

    def precheck(self, body):
        """#4907 (the Director, 19 Oct 2026): the size pre-check before a file-carrying upload (`submit`,
        `declaration_proposal`). When the listing published the plan's limit (`plan_bytes`) and `body` is over it, the
        byte count alone is sent first, `GET /v1/profiles?request_bytes=<n>`, and the API's answer decides: its
        `oversize_input` (the plan, its limit, the next step and the free tier's upgrade link) is raised here, before
        any content byte leaves the runner; a listing (the plan reads it) lets the upload proceed. A body within the
        published limit is sent as today, with no second request; with no listing read, the server's body limit
        bounds the upload (the backstop)."""
        if self.plan_bytes is None or len(body) <= self.plan_bytes:
            return None
        status, doc = self._call('GET', '/v1/profiles?request_bytes=%d' % len(body), route='precheck')
        return doc

    def usage(self):
        """Issue #3219: the `GET /v1/usage` answer (the account's plan, checks and check credit); no work is submitted."""
        status, doc = self._call('GET', '/v1/usage', route='usage')
        if status != 200 or not isinstance(doc, dict):
            raise Refusal('api_error', 'the usage document answered %d' % status)
        return doc

    def declaration_proposal(self, files, stack=None, *, library_versions=None):
        """Draft with the server's identity proposer; never run a second reader in the Action. `library_versions`: the
        bytes of the derived raw/LIBRARY-VERSIONS.json (issue #3128), sent beside the repository files. Issue #3376:
        `stack` names the identity stack to draft for, sent as the body's `stack`; None sends main's body (no `stack`,
        drafted python/flask). Issue #7595: python/flask named is sent. The answer must be that stack's record."""
        sent = {'raw/repository/' + n: d for n, d in files.items()}
        if library_versions is not None:
            sent['raw/LIBRARY-VERSIONS.json'] = library_versions
        profile = {'typescript/express': 'typescript-express-declared-model',
                   'typescript/nextjs': 'typescript-nextjs-declared-model'}.get(stack, 'python-auth-declared-model')
        body = bundle.request_body(profile, sent)
        if stack is not None:   # issue #7595: a stack the caller names is sent, python/flask included
            body = json.dumps(dict(json.loads(body), stack=stack), separators=(',', ':')).encode('ascii')
        stack = stack or 'python/flask'
        self.precheck(body)                       # #4907: the size first; nothing of the repository on a refusal
        status, doc = self._call('POST', '/v1/declaration-proposal', body, route='declaration_proposal')
        if (status != 200 or doc.get('schema') != 'assure.identity.declaration-proposal/v1'
                or doc.get('stack') != stack or not isinstance(doc.get('declaration'), dict)
                or not isinstance(doc.get('sources'), dict) or not isinstance(doc.get('confirm'), list)):
            raise Refusal('api_error', 'the API answered without a declaration proposal record')
        return doc

    def submit(self, profile_id, files, fail_on=None, *, body=None, allow_partial=False, scope=None,
               scope_binding=None, accepted_scope_ref=None, limits=None, requirements=None, repository=None,
               commit=None, provenance=None, compile_requirements=None, requirement_goals=None,
               key_from_bundle=False, release_tag=None, idempotency_namespace=None):
        """Send one check and return the final verdict envelope (a dict with schema assure.serve.verdict/v1). Every
        other end is a Refusal. `body` is the encoded upload when the caller has already built it; otherwise it is
        built here under `limits` (default the serving limits) with the scope fields and the serve-019 requirements
        fields (requirements, repository, commit, provenance) that are not None.
        `key_from_bundle=True` sends `check_key` of the request (it needs `files`), else a random key."""
        self._feedback_check_id = None            # private provenance; never changes an existing failure envelope
        started = self.clock()
        if key_from_bundle and (files is None or body is not None):
            raise ValueError('a key from the bundle is derived from the files and the scope fields, not a built body')
        if body is None:
            body = bundle.request_body(profile_id, files, limits if limits is not None else bundle.LIMITS, scope=scope,
                                       scope_binding=scope_binding, accepted_scope_ref=accepted_scope_ref,
                                       requirements=requirements, repository=repository, commit=commit,
                                       provenance=provenance, compile_requirements=compile_requirements,
                                       requirement_goals=requirement_goals, release_tag=release_tag)
        elif (scope, scope_binding, accepted_scope_ref, requirements, repository, commit,
              provenance, compile_requirements, requirement_goals, release_tag) != (None,) * 10:
            raise ValueError('pass the scope fields or a built body, not both')
        path = '/v1/checks'
        query = {}
        if fail_on:
            query['fail_on'] = canonical_fail_on(fail_on)
        if allow_partial is True:
            query['allow_partial'] = '1'
        query_text = urllib.parse.urlencode(query) if query else ''
        if query_text:
            path += '?' + query_text
        poll_query = '?' + urllib.parse.urlencode({'fail_on': query['fail_on']}) if 'fail_on' in query else ''
        if key_from_bundle:      # serve-035: the key's query leaves fail_on out (check_key)
            keyed = urllib.parse.urlencode({k: v for k, v in query.items() if k != 'fail_on'})
            idem = check_key(profile_id, files, keyed, scope=scope, scope_binding=scope_binding,
                             requirements=requirements, repository=repository, commit=commit, provenance=provenance,
                             compile_requirements=compile_requirements, requirement_goals=requirement_goals,
                             release_tag=release_tag)
        else:
            idem = secrets.token_hex(16)
        if idempotency_namespace is not None:
            if not key_from_bundle or not isinstance(idempotency_namespace, str) or not re.fullmatch(
                    r'[a-f0-9]{64}', idempotency_namespace):
                raise ValueError('a revision-bound check requires a digest namespace and a bundle-derived key')
            idem = hashlib.sha256((idempotency_namespace + idem).encode('ascii')).hexdigest()[:32]
        self.precheck(body)                          # #4907: the size first; nothing of the upload on a refusal
        self._unavailable_waited = 0                 # REG-045..059: one budget of unavailability waits for this check
        status, doc = self._call('POST', path, body, {'Idempotency-Key': idem}, route='check')
        started += self._rate_slept                  # issue #2456: the check's wait starts after the rate_limited waits
        started += self._busy_slept                  # issue #2475: and after the server_busy waits that got it admitted
        started += self._unavailable_slept           # REG-045..059: and after the waits while the API was unavailable
        polls = 0
        while status == 202:
            cid = doc.get('check_id')
            if not isinstance(cid, str) or not CHECK_ID_RE.fullmatch(cid):
                raise Refusal('api_error', 'the API answered 202 without a check id')
            self._feedback_check_id = cid
            if self.clock() - started >= self.total_wait_s:
                raise Refusal('checker_timeout', 'the check did not finish within %d s; check %s'
                              % (int(self.total_wait_s), cid), check_id=cid)
            self.sleep(self.poll_s[min(polls, len(self.poll_s) - 1)])
            polls += 1
            try:
                status, doc = self._call('GET', '/v1/checks/' + cid + poll_query, route='poll')
                started += self._unavailable_slept   # REG-045..059: the API's absence does not spend the check's bound
            except Refusal as e:
                # issue #2599 (REG-055): the check was sent; a poll that could not reach the API is polled again
                # while the check's wait stays within total_wait_s
                if e.outcome == 'api_unreachable' and self.clock() - started < self.total_wait_s:
                    continue
                if e.detail.get('answered') == 'poll' and 'check_id' not in e.detail:
                    e.detail['sent_check_id'] = cid          # the poll was refused; the 202 named the check
                raise
        if doc.get('schema') != VERDICT_SCHEMA:
            raise Refusal('api_error', 'the API answered without a verdict envelope')
        if is_development(doc):                          # serve-105: the API never serves a development verdict
            raise Refusal('api_error', 'the API answered with a development verdict')
        return doc

    def feedback(self, note):
        """One deliberate note, one exchange, no retry even after Retry-After or an uncertain delivery.

        Return only the validated receipt fields. Customer text and the server's reason never enter a refusal.
        The five-second timeout and 64 KiB response ceiling apply to this request alone.
        """
        try:
            if not isinstance(note, dict):
                raise Refusal('bad_input', 'the feedback body must be one JSON object')
            body = json.dumps(note, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
            if len(body) > FEEDBACK_BODY_BYTES:
                raise Refusal('oversize_input', 'the feedback body exceeds its byte limit')
        except Refusal:
            raise
        except Exception:
            raise Refusal('bad_input', 'the feedback input is invalid') from None
        try:
            status, ignored, data = self._exchange('POST', '/v1/feedback', body,
                                                  timeout_s=5, max_response=min(self.max_response, FEEDBACK_RESPONSE_BYTES))
            if 300 <= status < 400:
                raise Refusal('api_error', 'the feedback receipt was not confirmed')
            try:
                doc = bundle.parse_json(data, FEEDBACK_RESPONSE_LIMITS)
            except Refusal:
                raise Refusal('api_error', 'the feedback receipt was not confirmed') from None
            if isinstance(doc, dict) and doc.get('schema') == FAILURE_SCHEMA:
                outcome = doc.get('outcome')
                outcome = outcome if isinstance(outcome, str) and outcome in OUTCOMES else 'api_error'
                raise Refusal(outcome, 'the feedback receipt was not confirmed')
            fid = doc.get('id') if isinstance(doc, dict) else None
            match = FEEDBACK_ID_RE.fullmatch(fid) if isinstance(fid, str) else None
            if (status != 200 or not isinstance(doc, dict) or doc.get('schema') != FEEDBACK_SCHEMA or not match
                    or type(doc.get('duplicate')) is not bool or not isinstance(doc.get('kind'), str)
                    or doc['kind'] != note.get('kind')):
                raise Refusal('api_error', 'the feedback receipt was not confirmed')
            datetime.datetime.strptime(match[1], '%Y%m%d')
            return {'id': fid, 'duplicate': doc['duplicate'], 'kind': doc['kind']}
        except _Delivery as e:
            raise Refusal('api_unreachable' if e.kind == 'unreachable' else 'api_error',
                          'the feedback receipt was not confirmed') from None
        except Refusal as e:
            raise Refusal(e.outcome, 'the feedback receipt was not confirmed') from None
        except Exception:
            raise Refusal('api_error', 'the feedback receipt was not confirmed') from None

    def lint(self, profile_id, files, fail_on=None, *, allow_partial=False, scope=None, scope_binding=None,
             accepted_scope_ref=None, limits=None, requirements=None, repository=None, commit=None, provenance=None,
             compile_requirements=None, requirement_goals=None, release_tag=None):
        """serve-043: the free pre-flight of one upload (`POST /v1/lint`, serve/lint.py): the lint document (schema
        assure.serve.lint/v1) the API answers with. Nothing is charged and no check runs. Every other end is a Refusal."""
        body = bundle.request_body(profile_id, files, limits if limits is not None else bundle.LIMITS, scope=scope,
                                   scope_binding=scope_binding, accepted_scope_ref=accepted_scope_ref,
                                   requirements=requirements, repository=repository, commit=commit,
                                   provenance=provenance, compile_requirements=compile_requirements,
                                   requirement_goals=requirement_goals, release_tag=release_tag)
        query = {}
        if fail_on:
            query['fail_on'] = canonical_fail_on(fail_on)
        if allow_partial is True:
            query['allow_partial'] = '1'
        path = '/v1/lint' + ('?' + urllib.parse.urlencode(query) if query else '')
        status, doc = self._call('POST', path, body, route='lint')
        if status != 200 or doc.get('schema') != LINT_SCHEMA or not isinstance(doc.get('findings'), list):
            raise Refusal('api_error', 'the API answered without a lint record')
        return doc

    def tree(self, check_id):
        """Read this account's stored tree, including its formal model; no work is submitted."""
        if not isinstance(check_id, str) or not CHECK_ID_RE.fullmatch(check_id):
            raise Refusal('bad_input', 'a proof tree needs the check id of a verdict')
        status, doc = self._call('GET', '/v1/checks/%s/tree' % check_id, route='tree')
        header = doc.get('header') if isinstance(doc, dict) else None
        if status != 200 or not isinstance(doc, dict) or doc.get('schema') != 'assure.proof-tree/v1' \
                or doc.get('check_id') != check_id or not isinstance(header, dict) \
                or header.get('check_id') != check_id:
            raise Refusal('api_error', 'the API answered without the proof tree of this check')
        return doc

    def shadow_formalisation(self, check_id, requirements, files=None, *, auto_maintain=None,
                             asynchronous=False, decompile_tests=False, progress=None, wait_s=None):
        """Submit shadow formalisation once and poll its ticket on the same authenticated route."""
        if not isinstance(check_id, str) or not CHECK_ID_RE.fullmatch(check_id):
            raise Refusal('bad_input', 'shadow formalisation needs the check id of a verdict')
        if self._auth is None:
            raise Refusal('tier_required', 'Hosted formalisation requires an authenticated Pro account.')
        if decompile_tests and requirements:
            raise Refusal('bad_input', 'cold-start discovery takes test files instead of requirements')
        payload = {'decompile_tests': True} if decompile_tests else {'requirements': str(requirements)}
        if files is not None:
            payload['files'] = dict(files)
        if auto_maintain is not None:
            payload['auto_maintain'] = bool(auto_maintain)
        asynchronous = asynchronous or decompile_tests
        path = '/v1/checks/%s/formalisation?mode=shadow' % check_id
        deadline = self.clock() + (self.total_wait_s if wait_s is None else wait_s)
        if progress is not None:
            progress('Requesting continuous formalisation.')
        status, doc = self._call('POST', path + ('&async=1' if asynchronous else ''), bundle.dumps(payload),
                                 route='formalisation', deadline=deadline, timeout_s=SHADOW_RESPONSE_TIMEOUT,
                                 retry_delivery=asynchronous)
        job_id = None
        while status == 202:
            ticket = doc.get('job_id')
            delay = doc.get('poll_after_seconds')
            if not isinstance(ticket, str) or not SHADOW_JOB_ID_RE.fullmatch(ticket) \
                    or (job_id is not None and ticket != job_id) or doc.get('status') != 'running' \
                    or type(delay) not in (int, float) or not 0 < delay <= SHADOW_WAIT_SECONDS:
                raise Refusal('api_error', 'the API answered without a valid formalisation ticket')
            job_id = ticket
            remaining = deadline - self.clock()
            if delay >= remaining:
                raise Refusal('checker_timeout', 'the formalisation did not finish within its wait limit',
                              answered='formalisation')
            if progress is not None:
                progress('Continuous formalisation is running. Polling again in %g s.' % delay)
            self.sleep(delay)
            status, doc = self._call('POST', path + '&job_id=' + job_id, b'{}',
                                     route='formalisation', deadline=deadline)
        rows = doc.get('requirements')
        if (status != 200 or doc.get('schema') != SHADOW_SCHEMA or not isinstance(rows, list)
                or any(not isinstance(row, dict) for row in rows)):
            raise Refusal('api_error', 'the API answered without a shadow formalisation record')
        if progress is not None:
            progress('Received the continuous formalisation result.')
        return doc

    def report(self, check_id, *, allow_overage=False):
        """Request the claim-tree report of one verdict. serve-015: the body `{"allow_overage":true}` only when the
        caller explicitly chose it (the Action's `allow-overage` input); no body otherwise."""
        body = b'{"allow_overage":true}' if allow_overage is True else b''
        return self._request_report(check_id, body)

    def _request_report(self, check_id, body):
        if not isinstance(check_id, str) or not CHECK_ID_RE.fullmatch(check_id):
            raise Refusal('bad_input', 'a report needs the check id of a verdict')
        started = self.clock()
        path = '/v1/checks/%s/report' % check_id
        status, doc = self._call('POST', path, body, route='report')
        polls = 0
        while status == 202:
            if self.clock() - started >= self.total_wait_s:
                raise Refusal('api_error', 'the report did not finish within %d s' % int(self.total_wait_s),
                              report_running=True)     # serve-015: still being written; the page will hold it
            self.sleep(self.poll_s[min(polls, len(self.poll_s) - 1)])
            polls += 1
            status, doc = self._call('GET', path, route='report')
        if doc.get('schema') != REPORT_SCHEMA or doc.get('status') not in ('written', 'withheld') \
                or (doc.get('status') == 'written' and not isinstance(doc.get('body_md'), str)):
            raise Refusal('api_error', 'the API answered without a report record')
        return doc

    def requirement_history(self, rid, repository, profile=None):
        """The release report (18 Oct 2026): `GET /v1/requirements/{id}/history?repository=&limit=200[&profile=]`,
        this account's stored states of one requirement in one repository, newest check first. Free: listed records
        only, nothing runs and nothing is charged. With `profile` the answer is {profile, count, entries}."""
        if not isinstance(rid, str) or not _HISTORY_ID.fullmatch(rid) or not isinstance(repository, str) \
                or not _HISTORY_REPO.fullmatch(repository):
            raise Refusal('bad_input', 'a requirement history needs a requirement id and owner/name')
        query = 'repository=%s&limit=200' % urllib.parse.quote(repository, safe='')
        if profile is not None:
            if not isinstance(profile, str) or not ID_RE.fullmatch(profile):
                raise Refusal('bad_input', 'a requirement history profile must be a profile id')
            query += '&profile=%s' % profile
        status, doc = self._call('GET', '/v1/requirements/%s/history?%s' % (rid, query), route='history')
        if status != 200 or not isinstance(doc, dict) or not isinstance(doc.get('entries'), list):
            raise Refusal('api_error', 'the requirement history answered without entries')
        return doc


_HISTORY_ID = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,63}|req-[0-9a-f]{64}')
_HISTORY_REPO = re.compile(r'[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}')


# ---------- the allow-list from GET /v1/profiles ----------
MAX_NAME = 200
MAX_PATTERN = 512
MAX_RULES = 256
ID_RE = re.compile(r'[a-z0-9][a-z0-9-]{0,63}')
# Ceilings on the limits a listing may announce: a listing beyond them is a malformed answer, never a wider gate.
CEILING = {'body_bytes': 64 * 2 ** 20, 'file_bytes': 64 * 2 ** 20, 'files': 4096, 'json_depth': 128}


@dataclass(frozen=True)
class Rule:
    path: str | None
    pattern: str | None
    max_bytes: int
    _re: object = field(default=None, compare=False, repr=False)

    def matches(self, name):
        if self.path is not None:
            return name == self.path
        return self._re.fullmatch(name) is not None


@dataclass(frozen=True)
class AllowList:
    id: str
    required: tuple
    optional: tuple
    limits: bundle.Limits = bundle.LIMITS
    scope: dict | None = None


def _bad_listing(why):
    return Refusal('api_error', 'the API profile list is malformed: %s' % why)


def _safe_path(p):
    return (isinstance(p, str) and p.startswith('raw/') and len(p) <= MAX_NAME and '\\' not in p
            and not any(ord(c) < 32 or ord(c) == 127 for c in p)
            and all(seg not in ('', '.', '..') for seg in p.split('/')))


def _rule(r, required):
    keys = set(r) if isinstance(r, dict) else None
    allowed = ({'path', 'max_bytes'},) if required else ({'path', 'max_bytes'}, {'pattern', 'max_bytes'})
    if keys not in allowed:
        raise _bad_listing('an input rule has unexpected keys')
    mb = r['max_bytes']
    if type(mb) is not int or mb <= 0:
        raise _bad_listing('max_bytes must be a positive integer')
    if 'path' in r:
        if not _safe_path(r['path']):
            raise _bad_listing('an input path is not a safe raw/ path')
        return Rule(r['path'], None, mb)
    pat = r['pattern']
    if not isinstance(pat, str) or not pat.startswith('raw/') or len(pat) > MAX_PATTERN:
        raise _bad_listing('a pattern must begin raw/ and be at most %d characters' % MAX_PATTERN)
    try:
        rx = re.compile(pat)
    except re.error:
        raise _bad_listing('a pattern does not compile') from None
    return Rule(None, pat, mb, rx)


def _limits(doc):
    if doc is None:
        return bundle.LIMITS
    if not isinstance(doc, dict) or set(doc) != set(CEILING):
        raise _bad_listing('limits must hold exactly %s' % ', '.join(sorted(CEILING)))
    for k, v in doc.items():
        if type(v) is not int or v <= 0 or v > CEILING[k]:
            raise _bad_listing('limit %s is not a positive integer within its ceiling' % k)
    return bundle.Limits(**doc)


SCOPE_NAME_RE = re.compile(r'[a-z][a-z0-9_]{0,31}')


def _scope(doc):
    """serve-006 gap 1: a listed row's `scope` ({max_ids, binding[, records]}), or None when the row lists none.
    `records` (serve-010) is the list of binding-record names the wrapper must carry beside the map."""
    if doc is None:
        return None
    if (not isinstance(doc, dict) or not {'max_ids', 'binding'} <= set(doc) <= {'max_ids', 'binding', 'records'}
            or type(doc['max_ids']) is not int or not 1 <= doc['max_ids'] <= 256
            or not (doc['binding'] is None or (isinstance(doc['binding'], str) and SCOPE_NAME_RE.fullmatch(doc['binding'])))):
        raise _bad_listing('a profile scope must be {max_ids: 1 to 256, binding: a lower-case name or null[, records]}')
    out = {'max_ids': doc['max_ids'], 'binding': doc['binding']}
    if 'records' in doc:
        rec = doc['records']
        if (doc['binding'] is None or not isinstance(rec, list) or not rec or len(set(rec)) != len(rec)
                or not all(isinstance(n, str) and SCOPE_NAME_RE.fullmatch(n) and n != doc['binding'] for n in rec)):
            raise _bad_listing('a profile scope records list must name distinct binding records')
        out['records'] = list(rec)
    return out


def allow_list(listing, profile_id):
    """The allow-list of `profile_id` from a `GET /v1/profiles` answer. `unknown_profile` when the API does not list
    it; `api_error` when the answer is malformed."""
    if not isinstance(profile_id, str) or not ID_RE.fullmatch(profile_id):
        raise Refusal('unknown_profile', 'no profile with that id')
    if not isinstance(listing, dict) or not isinstance(listing.get('profiles'), list):
        raise _bad_listing('no profiles list')
    limits = _limits(listing.get('limits'))
    for row in listing['profiles']:
        if not isinstance(row, dict) or row.get('id') != profile_id:
            continue
        inputs = row.get('inputs')
        if (not isinstance(inputs, dict) or not isinstance(inputs.get('required'), list)
                or not isinstance(inputs.get('optional'), list)
                or len(inputs['required']) + len(inputs['optional']) > MAX_RULES):
            raise _bad_listing('profile %s has no inputs {required, optional}' % profile_id)
        return AllowList(profile_id, tuple(_rule(r, True) for r in inputs['required']),
                         tuple(_rule(r, False) for r in inputs['optional']), limits, _scope(row.get('scope')))
    refused = _refused_profile(listing, profile_id)
    if refused is not None:
        raise refused
    raise Refusal('unknown_profile', 'the API serves no profile %s' % profile_id)


def _refused_profile(listing, profile_id):
    """NO-OFF-ARM-1: the API's typed refusal of a profile it names and does not read (`GET /v1/profiles`
    `refused_profiles`), raised before anything is collected; None when the listing names no such row. Only an outcome
    this client knows (serve/outcomes.py UNBOUND) is taken, with the row's rule when that outcome has it, its action,
    and `earlier_api` only when the listing's equals this client's EARLIER_API (the address its sentence names)."""
    rows = listing.get('refused_profiles')
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict) or row.get('id') != profile_id or row.get('outcome') not in UNBOUND:
            continue
        rules = UNBOUND[row['outcome']]['rules']
        rule = row['rule'] if row.get('rule') in rules else 'profile'
        detail = {'rule': rule, 'profile': profile_id}
        if row.get('earlier_api') == EARLIER_API:       # the sentence names this client's constant; never another
            detail['earlier_api'] = EARLIER_API
        refused = Refusal(row['outcome'], UNBOUND[row['outcome']]['rules'][rule]['action'], **detail)
        refused.checker_started = False
        return refused
    return None


def _retry_after(text):
    if text is None:
        return None
    t = str(text).strip()
    return int(t) if re.fullmatch(r'[0-9]{1,6}', t) else None


# ------------------------------------------------------------------------------------------------ the GitHub REST API
GITHUB_API_URL = 'https://api.github.com'
GITHUB_MAX_RESPONSE = 2 ** 20


class GitHub:
    """serve-102 r2 (the Director's rule of 11 Oct 2026: Assure never writes into the repository, it opens a pull
    request): the Action's one use of the GitHub REST API, with the workflow's own token (`github.token`, which
    action.yml passes as GITHUB_TOKEN). `call(method, path, doc)` sends one request and returns (status, parsed JSON
    or None); it never raises on an HTTP status, so the caller reads a 403 as a missing permission. The same rules as
    `Client`: https only (http only for a loopback host), no redirect followed, the token only in `Authorization`,
    no error text holding the token or a body; a connection failure is `api_unreachable`. Answers over 1 MiB are
    `api_error`."""

    def __init__(self, api_url, token, *, timeout_s=30, opener=None):
        self.scheme, self.host, self.base = check_base_url(api_url or GITHUB_API_URL)
        if not isinstance(token, str) or not token or len(token) > MAX_KEY or not _KEY_OK.fullmatch(token):
            raise Refusal('bad_input', 'no workflow token reached the Action')
        self._auth = 'Bearer ' + token
        self.timeout_s = float(timeout_s)
        if opener is None:
            handlers = [_NoRedirect()]
            if self.host in LOOPBACK:
                handlers.append(urllib.request.ProxyHandler({}))
            if self.scheme == 'https':
                handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            opener = urllib.request.build_opener(*handlers)
        self.opener = opener

    def __repr__(self):                       # never the token
        return 'GitHub(%r)' % self.base

    def call(self, method, path, doc=None):
        body = None if doc is None else json.dumps(doc).encode('utf-8')
        h = {'Authorization': self._auth, 'Accept': 'application/vnd.github+json', 'User-Agent': 'assure-action',
             'X-GitHub-Api-Version': '2022-11-28'}
        if body is not None:
            h['Content-Type'] = 'application/json'
        req = urllib.request.Request(self.base + path, data=body, headers=h, method=method)
        try:
            resp = self.opener.open(req, timeout=self.timeout_s)
        except urllib.error.HTTPError as e:
            resp = e
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise Refusal('api_unreachable', 'the GitHub API could not be reached (%s)' % type(e).__name__) from None
        except http.client.HTTPException as e:
            raise Refusal('api_error', 'the GitHub API answer is malformed (%s)' % type(e).__name__) from None
        try:
            status = resp.code if isinstance(resp, urllib.error.HTTPError) else resp.status
            data = resp.read(GITHUB_MAX_RESPONSE + 1)
        except (OSError, http.client.HTTPException) as e:
            raise Refusal('api_error', 'the GitHub API answer could not be read (%s)' % type(e).__name__) from None
        finally:
            resp.close()
        if len(data) > GITHUB_MAX_RESPONSE:
            raise Refusal('api_error', 'the GitHub API answer is larger than %d bytes' % GITHUB_MAX_RESPONSE)
        try:
            return status, (json.loads(data.decode('utf-8')) if data else None)
        except (UnicodeDecodeError, ValueError):
            return status, None

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.
