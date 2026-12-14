"""The repository manifest `raw/REPOSITORY.json`, computed in the runner (serve-099; issue #322).

For profile python-auth-declared-model the bundle carries `raw/REPOSITORY.json`: `schema`
(assure.codeauth.repository/v1), `commit` (40 hex), `tree` (the git tree id of the exact file set sent), one
`{path, bytes, sha256, mode}` row per `raw/repository/<path>` file sent, and the seven flags; with a declaration of
schema assure.identity.declaration/v1 naming its `stack` in raw/declaration.json, also `declaration_sha256`, that file's
SHA-256 (#3840). Everything in it is
mechanical, so when the customer's artefacts do not hold one the Action writes it here, after the files are read and
the withholding pass has run, over exactly the bytes that will be uploaded. No customer input and no acceptance step.
A supplied `raw/REPOSITORY.json` is kept byte for byte; the server checks it as it checks any upload.

- `path`: the name under `raw/repository/`; `bytes` and `sha256`: of the bytes sent.
- `mode`: `100755` when the file under the artefacts directory has its owner execute bit, else `100644` (git's rule
  for a regular file; links and other entries never reach here, `serve.bundle.from_directory` refuses them).
- `tree`: git's object hashing, the checker's own (its stage-1 ingest, `git_blob_id` / `git_tree_id`): a blob is
  sha1(`blob <n>\\0` + bytes); a tree lists `<mode> <name>\\0<20-byte id>` with subdirectories as mode `40000`, sorted
  as git sorts them (a directory's name compares as `name/`). It equals `git rev-parse HEAD:<dir>` for a committed
  directory, and it is what the checker recomputes from the files and compares to `tree`.
- `commit`: the checkout's HEAD (`git rev-parse --verify HEAD` in the artefacts directory, read only, an argument
  list), else GITHUB_SHA when that is 40 hex; neither is `bad_input` naming both ways to go on.

serve-102: with neither artefacts nor a connection, `from_checkout` reads the repository from the checkout itself (its
tracked Python files and requirements.md, listed by `git ls-files -s`, read only), with git's index modes. Issue #3841:
when the checkout's `.assure/declaration.json` names `app_roots`, only the Python files under those directories are
read (requirements.md always); a request that would still pass the body limit stops in the runner naming its size, the
limit and `app_roots`, the one setting that narrows it, or, when `app_objects` names a `factory` (read wide, #3882),
that the factory reads every tracked Python file and `app_roots` does not narrow it (issue #4748).
Issue #3128: it also reads the tracked dependency files (requirements*.txt / *.in, constraints*.txt, Pipfile.lock,
poetry.lock, uv.lock, pyproject.toml) in the runner and sends the derived `raw/LIBRARY-VERSIONS.json`,
one entry per package the checker reads a guard of (flask-login; flask-httpauth, issue #3320; flask-jwt-extended, issue #3253) or a pass-through
decorator of (flask-apispec, issue #3331) or the routes of (flask-restful, issue #3330),
`{version | range | unread, source: path:line}`. Issue #7714: for a declaration whose stack is go/gin the runner also
reads the tracked go.mod and go.sum files, and the record holds one more entry, golang.org/x/oauth2
(`GO_LIBRARY_PACKAGES`): the version go.mod requires, with the file and line it was read at, and the `h1:` digest the
go.sum beside that go.mod records for that version, with its file and line (`h1`, `sum_source`; round 2, the go/gin
reader decides on it); or `unread`, with the reason, when a `replace` names it, go.mod requires it at a version Assure
does not read, go.mod files require different versions, or go.sum files record different digests for it; no other
go.mod or go.sum content is kept, and no record of any other stack changes. Issue #5727: with a Django or FastAPI declaration (schema
assure.identity.declaration/v1) in the checkout, the requirements files its `lock_locator`s name (`pin_files`) are
also sent, as `raw/repository/<path>`, byte for byte: those adapters read each declared library's version from the pin
file itself. The full lock files it names (Pipfile.lock, poetry.lock, uv.lock, pdm.lock) are sent only with the
customer's `send-lock-files` (by default only when the check needs one: `lock_choice`).

Standard library, `serve` (the seven flags, serve.bundle's names) and serve.outcomes only; the child processes are
those two read-only git commands.
execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false;
physical_validation false; simulation true; self_approved false."""
from __future__ import annotations

import ast
import errno
import hashlib
import json
import os
import posixpath
import re
import shlex
import stat
import subprocess
from pathlib import Path

from serve import FLAGS
from serve.outcomes import Refusal

from . import withhold

PROFILE = 'python-auth-declared-model'
from action import nextjs_collect

NEXTJS_PROFILE = nextjs_collect.PROFILE
EXPRESS_PROFILE = withhold.EXPRESS_PROFILE
NAME = 'raw/REPOSITORY.json'
PREFIX = 'raw/repository/'
SCHEMA = 'assure.codeauth.repository/v1'
DECLARATION = 'raw/declaration.json'
IDENTITY_SCHEMA = 'assure.identity.declaration/v1'
_HEX40 = re.compile(r'[0-9a-f]{40}')
GIT_TIMEOUT_S = 30
CHECKOUT_DECLARATION = '.assure/declaration.json'      # action.declaration_draft.CHECKOUT_PATH


def git_blob_id(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def git_tree_id(entries):
    """Tree id of `entries` {relative posix path: (mode, blob id)}, as the checker computes it."""
    def build(prefix):
        rows = {}
        for path, (mode, blob) in entries.items():
            if prefix and not path.startswith(prefix):
                continue
            head, sep, _tail = path[len(prefix):].partition('/')
            if sep:
                rows.setdefault(head, ('40000', None))
            else:
                rows[head] = (mode, blob)
        body = b''
        for name in sorted(rows, key=lambda n: n + '/' if rows[n][0] == '40000' else n):
            mode, blob = rows[name]
            oid = build('%s%s/' % (prefix, name)) if mode == '40000' else blob
            body += ('%s %s' % (mode, name)).encode('utf-8') + b'\0' + bytes.fromhex(oid)
        return hashlib.sha1(b'tree %d\0' % len(body) + body).hexdigest()
    return build('')


def raw_dir(root):
    """The directory `serve.bundle.from_directory` read as raw/ under `root`."""
    root = Path(root)
    return root / 'raw' if (root / 'raw').is_dir() or root.name != 'raw' else root


def head_commit(root, env):
    """The checkout's HEAD commit, else GITHUB_SHA; None when neither is a 40-hex commit."""
    child_env = {k: env[k] for k in ('PATH', 'HOME', 'SYSTEMROOT') if env.get(k)}
    child_env.setdefault('PATH', '/usr/bin:/bin')
    try:
        p = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify', '--quiet', 'HEAD'], env=child_env,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=GIT_TIMEOUT_S)
        sha = p.stdout.strip() if p.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        sha = ''
    if _HEX40.fullmatch(sha):
        return sha
    sha = str(env.get('GITHUB_SHA') or '').strip().lower()
    return sha if _HEX40.fullmatch(sha) else None


def manifest(files, root, commit, modes=None):
    """The manifest document for the `raw/repository/` files in `files` ({name: bytes}) read from `root`; `modes`
    ({path: git mode}) when the files were read from git's index (the checkout, serve-102), else from lstat."""
    base = raw_dir(root) / 'repository'
    rows, entries = [], {}
    for name in sorted(n for n in files if n.startswith(PREFIX)):
        rel = name[len(PREFIX):]
        data = bytes(files[name])
        try:
            if modes is not None:
                mode = '100755' if modes.get(rel) == '100755' else '100644'
            else:
                st = os.lstat(base / rel)
                mode = '100755' if stat.S_ISREG(st.st_mode) and st.st_mode & stat.S_IXUSR else '100644'
        except OSError:
            mode = '100644'
        rows.append({'path': rel, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'mode': mode})
        entries[rel] = (mode, git_blob_id(data))
    return {'schema': SCHEMA, 'commit': commit, 'tree': git_tree_id(entries), 'files': rows, **FLAGS}


def complete(collected, profile, root, env, modes=None, *, commit=None):
    """Add `raw/REPOSITORY.json` for a Python or Express checkout when none was supplied. Returns the
    document written, or None when nothing was added. A snapshot may supply its pinned commit directly."""
    if profile not in (PROFILE, EXPRESS_PROFILE, NEXTJS_PROFILE) or NAME in collected.files:
        return None
    commit = head_commit(root, env) if commit is None else commit
    if not isinstance(commit, str) or not _HEX40.fullmatch(commit):
        raise Refusal('bad_input', '%s is not in the artefacts and the commit could not be read: run actions/checkout '
                      'before this step so the artefacts directory is inside the git checkout, or send %s yourself'
                      % (NAME, NAME), path=NAME)
    doc = manifest(collected.files, root, commit, modes)
    decl = collected.files.get(DECLARATION)
    if decl is not None and _declared_stack(decl) is not None:
        doc['declaration_sha256'] = hashlib.sha256(bytes(decl)).hexdigest()
    roots = None
    if profile == NEXTJS_PROFILE and nextjs_collect.ROOT_RECORD in collected.files:
        roots = json.loads(collected.files[nextjs_collect.ROOT_RECORD])
        doc['nextjs_roots_sha256'] = nextjs_collect.roots_sha256(roots)
    collected.files[NAME] = (json.dumps(doc, indent=1, sort_keys=True) + '\n').encode('utf-8')
    if roots is not None:
        roots['manifest_sha256'] = hashlib.sha256(collected.files[NAME]).hexdigest()
        collected.files[nextjs_collect.ROOT_RECORD] = json.dumps(roots, sort_keys=True).encode('utf-8')
    return doc

# ------------------------------------------------------------------ issue #3128: the derived library-version record
#: The one derived fact the runner sends about the repository's dependency files (the Director's standing direction of
#: 16 Oct, "free tier reads wide, sends minimal"): the lock and requirement files are read here and never sent.
LIBRARY_VERSIONS = 'raw/LIBRARY-VERSIONS.json'
#: The packages whose version the Python checker reads (its LIBRARY_GUARDS); no other Python package name is ever sent
#: (the one other name, a go/gin declaration's, is GO_LIBRARY_PACKAGES). Issue #3253:
#: flask-jwt-extended, whose guards and identity claim the checker reads by version; #3331: flask-apispec, whose
#: use_kwargs / marshal_with the checker reads as argument parsing and response shaping by version; #3330:
#: flask-restful, whose Api / Resource routes the checker reads by version; #3320: flask-httpauth, whose guards the
#: checker reads by version; #5770: flask-user, whose login_required the checker reads at 1.0.1.5.
LIBRARY_PACKAGES = ('flask-apispec', 'flask-httpauth', 'flask-jwt-extended', 'flask-login', 'flask-restful',
                    'flask-user')
#: Production wave, seat a4-pins2 (the Director, 21 Oct): package -> the versions at which the checker reads a library
#: helper row (its LIBRARY_HELPER_VERSION_ROWS / HELPER_VERSION_PACKAGES). A read set apart from LIBRARY_PACKAGES, sent
#: minimal: an entry is recorded only as an exact pin at one of these versions (`{"version", "source"}`), after every
#: LIBRARY_PACKAGES entry and only while the record stays within its 4096 bytes; another version, a range, an unread
#: pin or no room leaves it out, and the helper keeps the refusal it has with no version. #5769 (R, the Director's
#: "R, then V"): exact pins that disagree are kept as an `unread` entry naming each pin's file and line (no version), so
#: the checker's refusal names both pins and files rather than reading as if the package were never pinned.
HELPER_VERSION_PACKAGES = {'flask-pagedown': ('0.2.2',)}
#: seat a4-pins2, commit 2 (the Director's ruling): flask-sqlalchemy, whose 2.2 pin gates the checker's
#: AFTER_RESPONSE_QUERY_LOG_READ rule
HELPER_VERSION_PACKAGES['flask-sqlalchemy'] = ('2.2',)
LOCK_FILE = re.compile(r'(?i)^(requirements[^/]*\.(txt|in)|constraints[^/]*\.txt|pipfile\.lock|poetry\.lock|uv\.lock|'
                       r'pyproject\.toml)$')
LOCK_FILE_BYTES = 16 * 1024 * 1024
#: Issue #7714: stack -> the Go modules whose release the stack's reader depends on. The go/gin reader reads
#: golang.org/x/oauth2's OAuth client sign-in by the release go.mod requires; recorded only for a declaration whose stack
#: is go/gin (the tracked go.mod files are read in the runner and never sent), so no Python record changes: the Python
#: checker refuses a whole record holding a key that is not one of its packages.
GO_LIBRARY_PACKAGES = {'go/gin': ('golang.org/x/oauth2',)}
GO_MOD = 'go.mod'
#: Round 2: the go.sum beside each go.mod, read in the runner for the module's `h1:` digest only, never sent.
GO_SUM = 'go.sum'
#: The go.sum digest form the record keeps: `h1:` and a base64 SHA-256 (the go.sum line's third word).
_GO_SUM_H1 = re.compile(r'h1:[A-Za-z0-9+/]{43}=')
#: The Go versions the record keeps: `vMAJOR.MINOR.PATCH` and an optional pre-release / build suffix, the leading `v` kept.
_GO_VERSION = re.compile(r'v[0-9]+\.[0-9]+\.[0-9]+[0-9A-Za-z.+-]{0,48}')


def is_dependency_file(rel):
    """A dependency file the runner reads for the record: a LOCK_FILE name, or a .txt / .in under a `requirements/`
    directory."""
    parts = rel.split('/')
    return bool(LOCK_FILE.match(parts[-1])) or (len(parts) > 1 and parts[-2].lower() == 'requirements'
                                                 and parts[-1].lower().endswith(('.txt', '.in')))
_EXACT_KINDS = ('pipfile.lock', 'poetry.lock', 'uv.lock')

#: Issue #5727: the stacks whose identity adapters read the declared libraries' versions from the pin file's own bytes
#: (python_django / python_fastapi `resolve_library_pins`, `lock_read_library`); a declared version alone is no pin.
PIN_STACKS = ('python/django', 'python/fastapi')
#: The pin forms those readers read (`_lock_pin`): requirements files are sent by default; the full lock files
#: (Pipfile.lock and the TOML locks, which carry every package's hashes) as `lock_choice` decides.
PIN_FILE = re.compile(r'(?i)^requirements[^/]*\.txt$')
LOCK_PIN_FILE = re.compile(r'(?i)^(pipfile\.lock|poetry\.lock|uv\.lock|pdm\.lock)$')
SEND_LOCK_FILES = 'INPUT_SEND_LOCK_FILES'


def send_lock_files(env):
    """Issue #5727 (remodel 3780): the `send-lock-files` input (`INPUT_SEND_LOCK_FILES`): None when unset (the default:
    a named lock file is sent only when the check needs it, `lock_choice`), True (`true`: every named lock file), False
    (`false`: none); any other word is `bad_input`."""
    v = str((env or {}).get(SEND_LOCK_FILES) or '').strip().lower()
    if v == '':
        return None
    if v in ('true', '1'):
        return True
    if v in ('false', '0'):
        return False
    raise Refusal('bad_input', 'send-lock-files must be true or false')


def pin_files(doc, locks=False):
    """Issue #5727: the repository paths of the dependency pin files a Django or FastAPI declaration (schema
    assure.identity.declaration/v1) points the checker at, by each `lock_locator` (`<path>:<line>`) anywhere in it.
    Only a relative path inside the checkout whose name is a requirements file (`requirements*.txt`, or a .txt under a
    `requirements/` directory) is kept, and with `locks` (true unless the customer sets `send-lock-files: false`) a LOCK_PIN_FILE too;
    the bytes sent are the file's own, and the checker compares them to the declared version."""
    if not isinstance(doc, dict) or doc.get('schema') != IDENTITY_SCHEMA or doc.get('stack') not in PIN_STACKS:
        return set()
    out, todo = set(), [doc]
    while todo:
        node = todo.pop()
        if isinstance(node, list):
            todo.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        todo.extend(node.values())
        loc = node.get('lock_locator')
        if not isinstance(loc, str):
            continue
        m = re.fullmatch(r'(.+?)(?::[0-9]+)?', loc.strip())
        parts = m.group(1).split('/') if m else []
        if not parts or any(p in ('', '.', '..') for p in parts) or '\\' in m.group(1):
            continue
        if PIN_FILE.match(parts[-1]) or (locks and LOCK_PIN_FILE.match(parts[-1])) \
                or (len(parts) > 1 and parts[-2].lower() == 'requirements' and parts[-1].lower().endswith('.txt')):
            out.add('/'.join(parts))
    return out


def _lock_locators(doc):
    """{repository path: {library names}} of every `lock_locator` in a Django or FastAPI declaration whose path is a
    relative path inside the checkout (the rails `pin_files` reads paths with)."""
    out, todo = {}, [doc] if isinstance(doc, dict) and doc.get('schema') == IDENTITY_SCHEMA \
        and doc.get('stack') in PIN_STACKS else []
    while todo:
        node = todo.pop()
        if isinstance(node, list):
            todo.extend(node)
            continue
        if not isinstance(node, dict):
            continue
        todo.extend(node.values())
        loc = node.get('lock_locator')
        if not isinstance(loc, str):
            continue
        m = re.fullmatch(r'(.+?)(?::[0-9]+)?', loc.strip())
        parts = m.group(1).split('/') if m else []
        if not parts or any(p in ('', '.', '..') for p in parts) or '\\' in m.group(1):
            continue
        names = out.setdefault('/'.join(parts), set())
        if isinstance(node.get('name'), str):
            names.add(_norm(node['name']))
    return out


_PIP_HASH = re.compile(r'(?:^|\s)--hash(?:=|\s+)[A-Za-z0-9_]+:[0-9A-Fa-f]+(?=\s|$)')


def _requirement_pins(top, paths, cap):
    """The canonical names an exact `name==version` requirement pins in the requirements files at `paths` (read through
    `checkout_path`; backslash continuations joined, pip `--hash` options dropped)."""
    pinned = set()
    for rel in sorted(paths):
        full = checkout_path(top, rel)
        if not isinstance(full, Path):
            continue
        try:
            if os.lstat(full).st_size > cap:
                continue
            text = full.read_bytes().decode('utf-8', 'replace')
        except OSError:
            continue
        for logical in re.sub(r'\\\r?\n', ' ', text).splitlines():
            body = _PIP_HASH.sub(' ', logical.split('#')[0])
            m = re.match(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*===?\s*[0-9][^\s;,]*\s*(?:;.*)?$', body)
            if m:
                pinned.add(_norm(m.group(1)))
    return pinned


def lock_choice(top, doc, mode, cap):
    """Issue #5727, remodel 3780 (the Director's rulings reconciled: "If it's just lock files I don't see why it's a
    problem at all"; free tier opt-in by default, consent at the start; minimalist): (paths to send, [(lock path,
    reason kept)]). The requirements files a Django or FastAPI declaration's lock_locators name are always sent. A named
    lock file (Pipfile.lock, poetry.lock, uv.lock, pdm.lock) is sent when `mode` is True; never when False; and by
    default (None) only when the check needs it: some library its lock_locators name is pinned by no requirements file
    the declaration names."""
    locs = _lock_locators(doc)
    reqs = {p for p in locs if PIN_FILE.match(p.split('/')[-1])
            or (p.count('/') and p.split('/')[-2].lower() == 'requirements' and p.lower().endswith('.txt'))}
    locks = {p for p in locs if LOCK_PIN_FILE.match(p.split('/')[-1])}
    send, kept = set(reqs), []
    pinned = _requirement_pins(top, reqs, cap) if mode is None and locks else set()
    for lock in sorted(locks):
        if mode is True or (mode is None and (not locs[lock] or not locs[lock] <= pinned)):
            send.add(lock)
        else:
            kept.append((lock, 'send-lock-files: false' if mode is False
                         else 'its versions are pinned in ' + ', '.join(sorted(reqs))))
    return send, kept


REQUIREMENTS_DRAFT_BYTES = 1 << 20


#: The framework library each identity stack's first-run draft needs pinned (remodel 3864)
FRAMEWORK_LIBRARIES = {'python/django': {'django'}, 'python/fastapi': {'fastapi', 'starlette'}}


def requirement_files(top, env, stack, *, listing=None):
    """Issue #5778 (remodel 3864): {path: bytes} of the tracked requirements files (`requirements*.txt`,
    `requirements/<x>.txt`) that pin `stack`'s framework library (`django`, `fastapi`) with `==`, read through
    `checkout_path`, each within REQUIREMENTS_DRAFT_BYTES: what a Django or FastAPI first-run draft reads its
    lock_locators from. No other requirements file, and nothing for any other stack."""
    libraries = FRAMEWORK_LIBRARIES.get(stack)
    if libraries is None:
        return {}
    out = {}
    for row in (listing if listing is not None else _ls_files(top, env)).split(b'\0'):
        meta, _tab, path = row.partition(b'\t')
        try:
            rel = path.decode('utf-8')
        except UnicodeDecodeError:
            continue
        parts = rel.split('/')
        if meta.split(b' ', 1)[0] not in (b'100644', b'100755') or not (
                (len(parts) == 1 and PIN_FILE.match(parts[0]))
                or (len(parts) > 1 and parts[-2].lower() == 'requirements' and parts[-1].lower().endswith('.txt'))):
            continue
        if not libraries.intersection(_requirement_pins(top, [rel], REQUIREMENTS_DRAFT_BYTES)):
            continue
        full = checkout_path(top, rel)
        if isinstance(full, Path):
            out[rel] = full.read_bytes()
    return out


def draft_dependency_files(top, env, cap=REQUIREMENTS_DRAFT_BYTES, *, listing=None):
    """Issue #5816: {path: bytes} of the dependency files a Flask first-run draft reads, the set setup selects
    (#5780/#5800): the tracked dependency files (`is_dependency_file`: requirements*.txt / *.in, constraints*.txt,
    .txt / .in under a `requirements/` directory, pyproject.toml) and the files their -r / -c lines include
    (`_dependency_paths`), each a tracked regular file read through `checkout_path` within `cap`. Lock files
    (LOCK_PIN_FILE: Pipfile.lock, poetry.lock, uv.lock, pdm.lock) stay in the runner: the draft does not need them."""
    pool = {}
    for row in (listing if listing is not None else _ls_files(top, env)).split(b'\0'):
        meta, _tab, path = row.partition(b'\t')
        try:
            rel = path.decode('utf-8')
        except UnicodeDecodeError:
            continue
        if meta.split(b' ', 1)[0] not in (b'100644', b'100755') or LOCK_PIN_FILE.match(rel.split('/')[-1]):
            continue
        if not (is_dependency_file(rel) or rel.lower().endswith(('.txt', '.in'))):
            continue
        full = checkout_path(top, rel)
        if not isinstance(full, Path):
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and st.st_size <= cap:
            pool[rel] = full.read_bytes()
    return {rel: pool[rel] for rel in sorted(_dependency_paths(pool))}


#: issue #7474: gin's Go module path, and the directories whose go.mod is not the repository's own module
GIN_MODULE = 'github.com/gin-gonic/gin'
GO_MODULE_SKIP = frozenset({'vendor', 'testdata', '.git', 'node_modules', 'venv', '.venv', 'site-packages'})


def requires_gin(data):
    """Issue #7474: whether go.mod bytes require GIN_MODULE: a `require <path> <version>` line or a line of a
    `require (` block names it, other than `// indirect` (the module does not import it). A `//` comment, or a
    replace, exclude or retract line naming it, does not."""
    block = None
    for line in bytes(data).decode('utf-8', 'replace').splitlines():
        code, _sep, comment = line.partition('//')
        words = [w.strip('"') for w in code.split()]
        if not words:
            continue
        direct = comment.split()[:1] != ['indirect']
        if block is not None:
            if words[0] == ')':
                block = None
            elif block == 'require' and words[0] == GIN_MODULE and len(words) > 1 and direct:
                return True
        elif words[-1] == '(' or words[0].endswith('('):
            block = words[0].rstrip('(')
        elif words[0] == 'require' and len(words) > 2 and words[1] == GIN_MODULE and direct:
            return True
    return False


def is_own_go_module(rel):
    """Issue #7474: `rel` names a go.mod that is not under a vendored, testdata or virtual-environment directory."""
    parts = rel.split('/')
    return parts[-1] == 'go.mod' and not any(p in GO_MODULE_SKIP for p in parts[:-1])


def gin_module_names(files):
    """Issue #7474: the sorted names among `files` ({path: bytes}, as a proposal body carries them) that are the
    repository's own go.mod (`is_own_go_module`) and require gin (`requires_gin`)."""
    return tuple(sorted(n for n, d in files.items() if is_own_go_module(n) and requires_gin(d)))


def gin_modules(top, env, cap=REQUIREMENTS_DRAFT_BYTES, *, listing=None):
    """Issue #7474: the tracked go.mod files of the checkout at `top` that require gin (`requires_gin`), sorted, each a
    regular file read through `checkout_path` within `cap`; a go.mod under a vendored, testdata or virtual-environment
    directory is not read. () when the checkout cannot be listed: main's reading then holds."""
    try:
        listing = listing if listing is not None else _ls_files(top, env)
    except Refusal:
        return ()
    out = []
    for row in listing.split(b'\0'):
        meta, _tab, path = row.partition(b'\t')
        try:
            rel = path.decode('utf-8')
        except UnicodeDecodeError:
            continue
        if not is_own_go_module(rel) or meta.split(b' ', 1)[0] not in (b'100644', b'100755'):
            continue
        full = checkout_path(top, rel)
        if not isinstance(full, Path):
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and st.st_size <= cap and requires_gin(full.read_bytes()):
            out.append(rel)
    return tuple(sorted(out))


#: issue #7434: the npm package whose presence in a package.json's dependencies makes the repository an Express application
EXPRESS_PACKAGE = 'express'


def depends_on_express(data):
    """Issue #7434: whether package.json bytes parse to a JSON object whose `dependencies` or `devDependencies` object
    names EXPRESS_PACKAGE. Anything else, invalid JSON included, is False."""
    try:
        doc = json.loads(bytes(data).decode('utf-8'))
    except (ValueError, RecursionError):   # a nesting too deep to parse is no dependency list
        return False
    if not isinstance(doc, dict):
        return False
    return any(isinstance(doc.get(k), dict) and EXPRESS_PACKAGE in doc[k] for k in ('dependencies', 'devDependencies'))


def is_own_package_json(rel):
    """Whether this is a package.json in the Express collector's allowed source tree."""
    return withhold.express_repository_kind(rel) == 'package' and posixpath.basename(rel) == 'package.json'


def _express_entries(top, env, *, require_complete=False, listing=None):
    """Index entries with allowed paths, before any filesystem read of a candidate."""
    for row in (listing if listing is not None else _ls_files(top, env, profile=EXPRESS_PROFILE)).split(b'\0'):
        if not row:
            continue
        meta, _, raw_path = row.partition(b'\t')
        rel = os.fsdecode(raw_path)
        if require_complete and withhold.express_inventory_omission(rel):
            raise Refusal('bad_input', 'the Express source inventory is incomplete because a source or package '
                          'path was withheld; nothing was sent')
        if withhold.express_path_allowed(rel):
            mode, _, stage = meta.split()
            yield rel, mode, stage


def checkout_file_bytes(top, rel, cap, *, prefix=False, skip_leaf_link=False, with_mode=False):
    """Open each checkout-relative component from its parent descriptor, then read a stable regular file.
    An open root directory descriptor anchors every component to the same checkout. With with_mode, return
    (data, Git mode) from the same file descriptor. An absent component returns None.
    The PostgreSQL reader requests a cap-plus-one prefix so its existing
    size check can distinguish an oversized file. Only its observed-intent path passes over a linked leaf."""
    parts = rel.split('/')
    if any(part in ('', '.', '..') or '\\' in part or '\x00' in part for part in parts):
        raise Refusal('bad_input', 'invalid checkout-relative file name', path=rel)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    component = None
    at_leaf = False
    opened = False
    try:
        parent = os.dup(top) if isinstance(top, int) else os.open(os.path.realpath(top), directory_flags)
        try:
            for component in parts[:-1]:
                child = os.open(component, directory_flags, dir_fd=parent)
                os.close(parent)
                parent = child
            component = parts[-1]
            at_leaf = True
            leaf = os.open(component, flags, dir_fd=parent)
            opened = True
            try:
                before = os.fstat(leaf)
                if not stat.S_ISREG(before.st_mode):
                    raise Refusal('bad_input', '%s is a link or not a regular file' % rel, path=rel)
                if before.st_size > cap and not prefix:
                    raise Refusal('oversize_input', '%s exceeds its %d-byte limit' % (rel, cap), path=rel)
                with os.fdopen(leaf, 'rb', closefd=False) as source:
                    data = source.read(cap + 1)
                after = os.fstat(leaf)
            finally:
                os.close(leaf)
        finally:
            os.close(parent)
    except FileNotFoundError:
        if opened:
            raise Refusal('bad_input', '%s could not be read' % rel, path=rel) from None
        return None
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR, errno.EISDIR):
            if skip_leaf_link and at_leaf and exc.errno == errno.ELOOP:
                return None
            raise Refusal('bad_input', '%s is a link or not a regular file' % rel,
                          path=rel, component=component) from None
        raise Refusal('bad_input', '%s could not be read' % rel, path=rel) from None
    if (len(data) != min(before.st_size, cap + 1) or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns or before.st_ctime_ns != after.st_ctime_ns):
        raise Refusal('bad_input', '%s changed during collection' % rel, path=rel)
    if with_mode:
        return data, ('100755' if before.st_mode & stat.S_IXUSR else '100644')
    return data


def _express_read(top, rel, cap):
    data = checkout_file_bytes(top, rel, cap)
    if data is None:
        raise Refusal('bad_input', 'the selected Express input is missing', path=rel)
    return data


def express_packages(top, env, cap=REQUIREMENTS_DRAFT_BYTES, *, listing=None):
    """Tracked own regular package.json files which name Express, read only for local detection."""
    out = []
    try:
        for rel, mode, stage in _express_entries(top, env, listing=listing):
            if not is_own_package_json(rel) or mode not in (b'100644', b'100755') or stage != b'0':
                continue
            try:
                data = _express_read(top, rel, cap)
            except Refusal:
                continue
            if depends_on_express(data):
                out.append(rel)
    except Refusal:
        return ()
    return tuple(sorted(out))


def has_express_sources(top, env, packages=()):
    """Whether an eligible tracked JS/TS implementation exists under an Express package root."""
    roots = {posixpath.dirname(path) for path in packages} or {''}
    try:
        for rel, mode, stage in _express_entries(top, env):
            if (rel.endswith(withhold.EXPRESS_SOURCE_SUFFIXES) and not rel.endswith(('.d.ts', '.d.mts', '.d.cts'))
                    and mode in (b'100644', b'100755') and stage == b'0'
                    and any(not root or rel.startswith(root + '/') for root in roots)
                    and isinstance(checkout_path(top, rel), Path)):
                return True
    except Refusal:
        return False
    return False


def python_app_candidates(top, env):
    """Bounded local-only Python candidates for the competing-framework first-run check."""
    result, total = {}, 0
    try:
        for rel, mode, stage in _express_entries(top, env):
            if not rel.endswith('.py') or _skipped(rel):
                continue
            if mode not in (b'100644', b'100755') or stage != b'0' or len(result) >= 1024:
                return None
            data = _express_read(top, rel, min(REQUIREMENTS_DRAFT_BYTES, 8 * REQUIREMENTS_DRAFT_BYTES - total))
            total += len(data)
            result[rel] = data
    except Refusal:
        return None
    return result


def add_declared_pins(collected, top, doc, env, limits, modes, allow):
    """Issue #5778: the first run, whose declaration the Action drafts in the runner after the checkout read: add the
    pin files that declaration's lock_locators name, under the rules a committed declaration's are read by
    (`lock_choice`, the conditional lock-file default; tracked regular files only, through `checkout_path`; a pin over
    the per-file limit stays in the runner; the allow-list applies). Returns the paths added."""
    from serve import bundle
    send = lock_choice(top, doc, send_lock_files(env), limits.file_bytes)[0]
    raw_stack = doc.get('stack') if isinstance(doc, dict) and doc.get('schema') == IDENTITY_SCHEMA else None
    python_stack = raw_stack is None or (isinstance(raw_stack, str) and raw_stack.startswith('python/'))
    extra_places = looked_places({} if doc is None else doc)[1:] if python_stack else []
    collected.files.pop(LOOKED_RECORD, None)
    encoded = _collection_size(collected.files)
    extra_interp = {p + '/' + k for p in extra_places for k in LOOKED_PLACE_KINDS}
    if not send and not extra_interp:
        if python_stack:
            _refresh_looked(collected, top, doc, limits, encoded)
        return []
    tracked = {}
    for row in _ls_files(top, env).split(b'\0'):
        meta, _tab, path = row.partition(b'\t')
        try:
            tracked[path.decode('utf-8')] = meta.split(b' ', 1)[0].decode('ascii', 'replace')
        except UnicodeDecodeError:
            continue
    added = []
    for rel in sorted(set(send) | extra_interp):
        is_pin = rel in send
        name = PREFIX + rel
        if name in collected.files or tracked.get(rel) not in ('100644', '100755'):
            continue
        try:
            bundle.check_name(name, allow)
        except Refusal:
            collected.ignored.append(name)
            continue
        full = checkout_path(top, rel)
        if full is ABSENT:
            continue
        if full is None:
            collected.ignored.append(name)
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if (not stat.S_ISREG(st.st_mode) or st.st_size > limits.file_bytes
                or encoded + _encoded(name, st.st_size) > limits.body_bytes):
            continue
        try:
            with full.open('rb') as source:
                data = source.read(limits.file_bytes + 1)
        except OSError:
            continue
        cost = _encoded(name, len(data))
        if len(data) > limits.file_bytes or encoded + cost > limits.body_bytes:
            continue
        encoded += cost
        collected.files[name] = data
        modes[rel] = tracked[rel]
        if is_pin:
            added.append(rel)
    if python_stack:
        _refresh_looked(collected, top, doc, limits, encoded)
    collected.ignored.sort()
    return added


def kept_lock_line(top, env, cap):
    """The runner's log line naming each named lock file kept in the runner, and the flag that sends it; None when
    every named lock file is sent."""
    _send, kept = lock_choice(top, _declaration(top, cap), send_lock_files(env), cap)
    if not kept:
        return None
    return ('Assure: kept %s in your runner (%s); set send-lock-files: true to send %s'
            % (', '.join(p for p, _r in kept), '; '.join(sorted({r for _p, r in kept})),
               'it' if len(kept) == 1 else 'them'))


_REQ = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*((?:[<>=!~]=?|===)\s*[^;#\s,]+'
                  r'(?:\s*,\s*(?:[<>=!~]=?|===)\s*[^;#\s,]+)*)?\s*(?:;.*)?$')


def _dependency_paths(files):
    """Existing dependency names plus their literal, received -r/-c targets.

    This is no dependency resolver: only complete include lines (short flags,
    attached short arguments, or long flags with space/=) name more input.
    Quoted local names are accepted; environment expansion, URLs, backslashes
    and paths outside the repository are not. No path is opened here.
    """
    pending = {p for p in files if is_dependency_file(p) and len(files[p]) <= LOCK_FILE_BYTES}
    seen = set()
    while pending:
        rel = pending.pop()
        if rel in seen:
            continue
        seen.add(rel)
        # Structured locks are still read by _read_lock, never as include text.
        if posixpath.basename(rel).lower() in _EXACT_KINDS + ('pyproject.toml',):
            continue
        for line in files[rel].decode('utf-8', 'replace').splitlines():
            body = re.split(r'\s+#', line, maxsplit=1)[0].strip()
            if not body.startswith('-') or '\\' in body or '$' in body:
                continue
            try:
                words = shlex.split(body, comments=False)
            except ValueError:
                continue
            target = None
            if len(words) == 2 and words[0] in ('-r', '-c', '--requirement', '--constraint'):
                target = words[1]
            elif len(words) == 1:
                for flag in ('--requirement=', '--constraint=', '-r', '-c'):
                    if words[0].startswith(flag):
                        target = words[0][len(flag):]
                        break
            if not target or target.startswith('/') or re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', target) \
                    or any(ord(c) < 32 or ord(c) == 127 for c in target):
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(rel), target))
            if path == '..' or path.startswith('../') or path not in files or path in seen:
                continue
            if len(files[path]) <= LOCK_FILE_BYTES:
                pending.add(path)
    return seen


#: The range form the checker reads (`extract._RANGE_RE`): comparator-led clauses joined by commas.
_RANGE = re.compile(r'(?:(?:===|==|!=|~=|>=|<=|>|<)[0-9][0-9A-Za-z.*+!-]{0,31})(?:,(?:===|==|!=|~=|>=|<=|>|<)'
                    r'[0-9][0-9A-Za-z.*+!-]{0,31}){0,7}')


def _norm(name):
    return re.sub(r'[-_.]+', '-', str(name)).lower()


def _spec(text):
    """(version, None) for one exact `==X` pin, else (None, range) with spaces removed."""
    spec = re.sub(r'\s+', '', text or '')
    m = re.fullmatch(r'===?([0-9][0-9A-Za-z.+!-]*)', spec)
    if m and '*' not in spec:
        return m.group(1), None
    return None, spec


def _caret(spec):
    """Poetry's version constraint as PEP 440: `^X.Y.Z` / `~X.Y.Z` as a range, a bare `X.Y.Z` as the exact pin
    `==X.Y.Z` (Poetry's meaning), `*` as no bound; any other text as it is."""
    text = (spec or '').strip()
    if text == '*':
        return ''
    if re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', text):
        return '==' + text
    m = re.fullmatch(r'\s*([\^~])\s*([0-9]+(?:\.[0-9]+)*)\s*', spec or '')
    if not m:
        return spec
    parts = [int(x) for x in m.group(2).split('.')]
    if m.group(1) == '~':
        upper = parts[:2] if len(parts) > 1 else parts[:1]
        upper[-1] += 1
    else:
        i = next((k for k, v in enumerate(parts) if v), len(parts) - 1)
        upper = parts[:i + 1]
        upper[-1] += 1
    return '>=%s,<%s' % (m.group(2), '.'.join(str(x) for x in upper))


def _line_of(text, pattern, start=0):
    m = re.compile(pattern, re.M).search(text, start)
    return (text.count('\n', 0, m.start()) + 1, m) if m else (None, None)


def _read_lock(rel, text):
    """[(package, version | None, range | None, line, unread | None)] for the named libraries."""
    base = rel.rsplit('/', 1)[-1].lower()
    out = []
    read = LIBRARY_PACKAGES + tuple(HELPER_VERSION_PACKAGES)
    if base in ('poetry.lock', 'uv.lock'):
        for m in re.finditer(r'^\[\[package\]\]\s*$', text, re.M):
            end = text.find('\n[', m.end())
            block = text[m.end():end if end >= 0 else len(text)]
            name = re.search(r'^name\s*=\s*"([^"]+)"\s*$', block, re.M)
            ver = re.search(r'^version\s*=\s*"([^"]+)"\s*$', block, re.M)
            if name and ver and _norm(name.group(1)) in read:
                line = text.count('\n', 0, m.end() + ver.start()) + 1
                out.append((_norm(name.group(1)), ver.group(1), None, line, None))
    elif base == 'pipfile.lock':
        try:
            doc = json.loads(text)
        except (ValueError, RecursionError):
            return out
        if not isinstance(doc, dict) or not isinstance(doc.get('default'), dict):
            return out
        for name, row in sorted(doc['default'].items()):
            if _norm(name) in read and isinstance(row, dict) and isinstance(row.get('version'), str):
                start = _line_of(text, r'^\s*"%s"\s*:\s*\{' % re.escape(name))[1]
                line, _m = _line_of(text, r'"version"\s*:', start.end() if start else 0)
                version, rng = _spec(row['version'])
                out.append((_norm(name), version, rng, line or 1, None))
    elif base == 'pyproject.toml':
        text = _toml_without_comments(text)   # sol-a3 bus 457: a comment quoting an older pin is no pin
        for m in re.finditer(r'["\']([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*([^"\';]*)(?:;[^"\']*)?["\']', text):
            if _norm(m.group(1)) in read and (not m.group(2).strip() or m.group(2).strip()[0] in '<>=!~'):
                version, rng = _spec(m.group(2))
                out.append((_norm(m.group(1)), version, rng, text.count('\n', 0, m.start()) + 1, None))
        for m in re.finditer(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=\s*(?:"([^"]*)"|\{[^}\n]*version\s*=\s*"([^"]*)")', text, re.M):
            if _norm(m.group(1)) in read:
                version, rng = _spec(_caret(m.group(2) if m.group(2) is not None else m.group(3)))
                out.append((_norm(m.group(1)), version, rng, text.count('\n', 0, m.start()) + 1, None))
    else:
        pending, start = '', None
        for n, line in enumerate(text.splitlines(), 1):
            body = re.split(r'\s+#', line, maxsplit=1)[0].strip()
            if not body or body.startswith('#'):
                continue
            if start is None:
                start = n
            continued = body.endswith('\\')
            pending += (' ' if pending else '') + (body[:-1].rstrip() if continued else body)
            if continued:
                continue
            body, pending, first = pending, '', start
            start = None
            # Hash options change pip's integrity check, never the requirement's version. Retain the first line.
            body = re.sub(r'\s+--hash(?:=|\s+)[A-Za-z0-9_-]+:[0-9A-Fa-f]+(?=\s|$)', '', body).strip()
            # An option after an environment marker remains an option; quoted marker values remain values.
            unquoted = re.sub(r'''"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*' ''', '', body, flags=re.X)
            m = None if re.search(r'(?:^|\s)--', unquoted) else _REQ.match(body)
            if m and _norm(m.group(1)) in read:
                version, rng = _spec(m.group(2))
                out.append((_norm(m.group(1)), version, rng, first, None))
            elif (name := re.match(r'^([A-Za-z0-9][A-Za-z0-9._-]*)\b', body)) \
                    and _norm(name.group(1)) in read:
                out.append((_norm(name.group(1)), None, None, first,
                            '%s requirement syntax is outside the read set' % _norm(name.group(1))))
        if pending and (name := re.match(r'^([A-Za-z0-9][A-Za-z0-9._-]*)\b', pending)) \
                and _norm(name.group(1)) in read:
            out.append((_norm(name.group(1)), None, None, start,
                        '%s requirement syntax is outside the read set' % _norm(name.group(1))))
    return out


def _toml_without_comments(text):
    """`text` with each TOML comment (a `#` outside a basic or literal string, to the end of its line) blanked to spaces,
    so offsets and line numbers stay those of the file."""
    out, quote, triple, i, n = [], None, False, 0, len(text)
    while i < n:
        c = text[i]
        if quote is None:
            if c == '#':
                j = text.find('\n', i)
                j = n if j < 0 else j
                out.append(' ' * (j - i))
                i = j
                continue
            if c in '"\'':
                triple = text.startswith(c * 3, i)
                quote = c
                out.append(c * 3 if triple else c)
                i += 3 if triple else 1
                continue
        else:
            if c == '\\' and quote == '"' and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            if triple and text.startswith(quote * 3, i):
                out.append(quote * 3)
                quote, triple = None, False
                i += 3
                continue
            if not triple and (c == quote or c == '\n'):
                quote = None
        out.append(c)
        i += 1
    return ''.join(out)


def library_versions(files, stack=None):
    """The derived record {package: entry} from the dependency files among `files` ({path: bytes}, read in the runner):
    for each package in LIBRARY_PACKAGES a file names, `{"version", "source"}` when every exact pin agrees (a lock
    file's resolved version, or `==X`), else `{"range", "source"}` for the one range the requirement files give, else
    `{"unread", "source"}` with the reason (pins or ranges that disagree, or a requirement with no bound). `source` is
    the `path:line` read. Nothing else of any file is kept. A HELPER_VERSION_PACKAGES package is added last, only as a
    `{"version", "source"}` entry at one of its read versions, with a readable locator, where the record still fits.
    Issue #7714: only for a `stack` in GO_LIBRARY_PACKAGES (go/gin), the go.mod files among `files` add the entries of
    its Go packages last (`_add_go_versions`); any other `stack` (the default None) leaves the record as it was."""
    found = {}
    for rel in sorted(_dependency_paths(files)):
        text = files[rel].decode('utf-8', 'replace')
        for pkg, version, rng, line, unread in _read_lock(rel, text):
            found.setdefault(pkg, []).append((version, rng, '%s:%d' % (rel, line), unread))
    out = {}
    conflicts = set()     # #5769 (R): helper packages whose exact pins disagree
    for pkg in sorted(found):
        rows = found[pkg]
        pins = [(v, src) for v, _r, src, _u in rows if v is not None]
        ranges = sorted({r for v, r, _s, _u in rows if v is None and r})
        unread = next(((u, s) for _v, _r, s, u in rows if u), None)
        invalid_pin = next(((v, s) for v, s in pins if not re.fullmatch(r'[0-9][0-9A-Za-z.+!-]{0,63}', v)), None)
        if unread:
            out[pkg] = {'unread': unread[0], 'source': unread[1]}
        elif invalid_pin:
            out[pkg] = {'unread': '%s pin has a version Assure does not read' % pkg, 'source': invalid_pin[1]}
        elif pins:
            versions = sorted({v for v, _ in pins})
            if len(versions) == 1:
                out[pkg] = {'version': versions[0], 'source': pins[0][1]}
            else:
                text = 'dependency files pin %s at %d different versions (%d pins)' % (pkg, len(versions), len(pins))
                if pkg not in LIBRARY_PACKAGES:      # #5769 (R): a helper's conflicting pins, each by file and line
                    text += ': ' + ', '.join(sorted({src for _v, src in pins}))
                    conflicts.add(pkg)
                out[pkg] = {'unread': text, 'source': pins[0][1]}
        elif len(ranges) == 1 and not _RANGE.fullmatch(ranges[0]):
            # a range the checker does not read is sent as unread, never as a value that refuses the whole record
            out[pkg] = {'unread': '%s is required by a range Assure does not read: %s' % (pkg, ranges[0][:80]),
                        'source': next(s for v, r, s, _u in rows if r == ranges[0])}
        elif len(ranges) == 1:
            out[pkg] = {'range': ranges[0], 'source': next(s for v, r, s, _u in rows if r == ranges[0])}
        elif ranges:
            out[pkg] = {'unread': 'dependency files admit %s by %d different ranges (%d entries)' % (pkg, len(ranges), len(rows)),
                        'source': rows[0][2]}
        else:
            out[pkg] = {'unread': '%s is required with no version bound' % pkg, 'source': rows[0][2]}
    helpers = {pkg: out.pop(pkg) for pkg in sorted(out) if pkg not in LIBRARY_PACKAGES}
    # A derived fact must fit the receiver. Retain every row when deciding agreement, then bound its explanation.
    for pkg, entry in out.items():
        if 'unread' in entry and len(entry['unread']) > 512:
            entry['unread'] = '%s dependency facts are outside the read set (details exceed the record limit)' % pkg
        source = entry['source']
        path, _sep, line = source.rpartition(':')
        if not path or not re.fullmatch(r'[1-9][0-9]*', line) or any(ord(c) < 32 or ord(c) == 127 for c in path):
            out[pkg] = {'unread': '%s dependency source locator has an unreadable character' % pkg, 'source': None}
    # Normalize every locator before bounding the complete record.
    for pkg in out:
        if len(library_versions_bytes(out)) > 4096:
            out[pkg] = {'unread': '%s dependency source locator exceeds the 4096-byte record limit' % pkg, 'source': None}
    # seat a4-pins2: a helper package's exact pin, only where the guard packages leave it room; #5769 (R): its
    # conflicting exact pins as the bounded `unread` entry that names them, on the same terms
    for pkg, entry in sorted(helpers.items()):
        path, _sep, line = entry['source'].rpartition(':')
        exact = set(entry) == {'version', 'source'} and entry['version'] in HELPER_VERSION_PACKAGES.get(pkg, ())
        conflict = pkg in conflicts and set(entry) == {'unread', 'source'} and len(entry['unread']) <= 512
        if (exact or conflict) and path and re.fullmatch(r'[1-9][0-9]*', line) \
                and not any(ord(c) < 32 or ord(c) == 127 for c in path) \
                and len(library_versions_bytes({**out, pkg: entry})) <= 4096:
            out[pkg] = entry
    if stack in GO_LIBRARY_PACKAGES:
        _add_go_versions(out, files, GO_LIBRARY_PACKAGES[stack])
    return out


def _go_words(body):
    """The words of one go.mod directive body, a `//` comment dropped and a quoted module path unquoted."""
    return [w.strip('"`') for w in body.split('//', 1)[0].split()]


def _read_go_mod(text, packages):
    """([(package, version, line)], [(package, line)]) of the `require` and `replace` directives in go.mod `text` that
    name one of `packages`: the single-line and the block form. A replace names the package by its left side, with or
    without a version. Nothing else of the file is kept."""
    requires, replaces, block = [], [], None
    for number, raw in enumerate(text.splitlines(), 1):
        words = _go_words(raw)
        if not words:
            continue
        if block is None:
            if len(words) == 2 and words[0] in ('require', 'replace') and words[1] == '(':
                block = words[0]
                continue
            if words[0] not in ('require', 'replace'):
                continue
            kind, words = words[0], words[1:]
        elif words == [')']:
            block = None
            continue
        else:
            kind = block
        if kind == 'require' and len(words) >= 2 and words[0] in packages:
            requires.append((words[0], words[1], number))
        elif kind == 'replace' and words and '=>' in words and words[0] in packages:
            replaces.append((words[0], number))
    return requires, replaces


def _go_sum_h1(files, rel, pkg, version):
    """(h1, 'path:line') of the `<pkg> <version> h1:...` line of the go.sum beside the go.mod `rel` (same directory),
    the digest in the go.sum form; else (None, None). Nothing else of the file is kept."""
    beside = posixpath.join(posixpath.dirname(rel), GO_SUM)
    data = files.get(beside)
    if data is None or len(data) > LOCK_FILE_BYTES:
        return None, None
    for number, raw in enumerate(data.decode('utf-8', 'replace').splitlines(), 1):
        words = raw.split()
        if len(words) == 3 and words[:2] == [pkg, version] and _GO_SUM_H1.fullmatch(words[2]):
            return words[2], '%s:%d' % (beside, number)
    return None, None


def _add_go_versions(out, files, packages):
    """Issue #7714: add each of `packages` that a go.mod among `files` requires to the record `out`, after the Python
    entries and only while the record stays within its 4096 bytes. `{"version", "source"}` when every go.mod requires
    one version (a Go version keeps its leading `v`), with `{"h1", "sum_source"}` too when the go.sum beside each of
    those go.mod files records one `h1:` for that version (round 2: the go/gin reader decides on that digest), else
    `{"unread", "source"}` with the reason: a `replace` of the package (it wins over a require), a version Assure does
    not read, requires that disagree, or go.sum digests that disagree."""
    required, replaced = {}, {}
    for rel in sorted(files):
        if posixpath.basename(rel) != GO_MOD or len(files[rel]) > LOCK_FILE_BYTES:
            continue
        requires, replaces = _read_go_mod(files[rel].decode('utf-8', 'replace'), packages)
        for pkg, version, line in requires:
            required.setdefault(pkg, []).append((version, '%s:%d' % (rel, line), rel))
        for pkg, line in replaces:
            replaced.setdefault(pkg, []).append('%s:%d' % (rel, line))
    for pkg in packages:
        if pkg in replaced:
            entry = {'unread': 'go.mod replaces %s' % pkg, 'source': replaced[pkg][0]}
        elif pkg in required:
            pins = required[pkg]
            invalid = next((src for v, src, _rel in pins if not _GO_VERSION.fullmatch(v)), None)
            versions = sorted({v for v, _src, _rel in pins})
            sums = [_go_sum_h1(files, rel, pkg, v) for v, _src, rel in pins]
            digests = sorted({h1 for h1, _src in sums if h1})
            if invalid:
                entry = {'unread': '%s is required at a version Assure does not read' % pkg, 'source': invalid}
            elif len(versions) == 1 and len(digests) > 1:
                entry = {'unread': 'go.sum files record %s %s at %d different digests' % (pkg, versions[0], len(digests)),
                         'source': next(src for h1, src in sums if h1)}
            elif len(versions) == 1:
                entry = {'version': versions[0], 'source': pins[0][1]}
                if all(h1 for h1, _src in sums) and not any(ord(c) < 32 or ord(c) == 127 for c in sums[0][1]):
                    entry.update(h1=digests[0], sum_source=sums[0][1])
            else:
                entry = {'unread': 'dependency files pin %s at %d different versions (%d pins)'
                         % (pkg, len(versions), len(pins)), 'source': pins[0][1]}
        else:
            continue
        path, _sep, line = entry['source'].rpartition(':')
        if path and re.fullmatch(r'[1-9][0-9]*', line) and not any(ord(c) < 32 or ord(c) == 127 for c in path) \
                and len(library_versions_bytes({**out, pkg: entry})) <= 4096:
            out[pkg] = entry


def library_versions_bytes(record):
    return (json.dumps(record, sort_keys=True) + '\n').encode('utf-8')


#: checkout_path's answer for a path absent from the working tree (deleted after it was tracked): skipped as before.
ABSENT = 'absent'



LOOKED_RECORD = 'raw/LOOKED.json'
LOOKED_SCHEMA = 'assure-core.looked/v1'
LOOKED_MAX_BYTES = 65536
LOOKED_TOP = '.'
LOOKED_ALL_DEPTHS = '**'
LOOKED_PLACE_KINDS = (
    '.python-version',
    'runtime.txt',
    '.tool-versions',
    'Pipfile',
    'pyproject.toml',
    'setup.cfg',
    'setup.py',
)
LOOKED_CONTAINER_KINDS = (
    'Dockerfile',
    'Dockerfile.*',
    'Containerfile',
)
LOOKED_RESERVED_PLACES = frozenset(('**', 'app roots, not handed'))
_LOOKED_SENTENCE_MAX = 1024


def looked_container_kind(name):
    """The container interpreter-file kind of basename `name`, or None. Matches kernel interpreter_files.rs."""
    if name == 'Dockerfile':
        return 'Dockerfile'
    if name == 'Containerfile':
        return 'Containerfile'
    if (name.startswith('Dockerfile.') and len(name) > len('Dockerfile.')) or (
            name.endswith('.Dockerfile') and len(name) > len('.Dockerfile')):
        return 'Dockerfile.*'
    return None


def _looked_is_utf8(text):
    try:
        text.encode('utf-8')
        return True
    except UnicodeEncodeError:
        return False


def _looked_collision_name(name):
    """Return the UTF-8 spelling left if undecodable code units were discarded."""
    return name.encode('utf-8', 'ignore').decode('utf-8')


def _looked_observed_container_kinds(name):
    kinds = {looked_container_kind(name)}
    if not _looked_is_utf8(name):
        parts = re.split(r'[\ud800-\udfff]', name)
        kinds.add(looked_container_kind(''.join(parts)))
        # A damaged suffix after the Dockerfile prefix can also hide the wildcard boundary.
        if ''.join(parts[:-1]).startswith('Dockerfile'):
            kinds.add('Dockerfile.*')
    kinds.discard(None)
    return kinds


def _looked_is_sentence(text):
    try:
        raw = text.encode('utf-8')
    except UnicodeEncodeError:
        return False
    return 0 < len(raw) <= _LOOKED_SENTENCE_MAX and all(0x20 <= b <= 0x7E for b in raw) and any(b != 0x20 for b in raw)


def looked_places(doc):
    """Ordered unique places ('.' first, then each app_roots entry) for assure-core.looked/v1.
    Refuses reserved places ('**', 'app roots, not handed') with bad_input."""
    if not isinstance(doc, dict):
        raise Refusal('bad_input', 'declaration is not an object', field='app_roots')
    places = [LOOKED_TOP]
    roots = doc.get('app_roots')
    if roots is None:
        return places
    if not isinstance(roots, list):
        raise Refusal('bad_input', 'app_roots must be a list of strings', field='app_roots')
    for item in roots:
        if not isinstance(item, str):
            raise Refusal('bad_input', 'app_roots must be a list of strings', field='app_roots')
        place = item.strip('/') or LOOKED_TOP
        if (not _looked_is_sentence(place) or place in LOOKED_RESERVED_PLACES or '\\' in place
                or place != LOOKED_TOP and any(part in ('', '.', '..') for part in place.split('/'))):
            raise Refusal('bad_input', 'app_roots contains an invalid observation place', field='app_roots')
        if place not in places:
            places.append(place)
    return places


def _looked_file_readable(path):
    try:
        with open(path, 'rb') as fh:
            fh.read(1)
        return True
    except OSError:
        return False


def _inspect_looked_place(top, place, sent_rels, damaged_rels):
    all_not_looked = {k: 'not_looked_for' for k in LOOKED_PLACE_KINDS}
    cur = Path(top)
    if place != LOOKED_TOP:
        parts = place.split('/')
        if '__pycache__' in parts:
            return all_not_looked
        for part in parts:
            nxt = cur / part
            try:
                with os.scandir(cur) as parent:
                    if any(not _looked_is_utf8(e.name) and _looked_collision_name(e.name) == part for e in parent):
                        return all_not_looked
                st = os.lstat(nxt)
            except OSError:
                return all_not_looked
            if not stat.S_ISDIR(st.st_mode):
                return all_not_looked
            cur = nxt
    try:
        entries = list(os.scandir(cur))
    except OSError:
        return all_not_looked
    by_name = {}
    collisions = set()
    for ent in entries:
        if _looked_is_utf8(ent.name):
            by_name[ent.name] = ent
        else:
            collisions.add(_looked_collision_name(ent.name))
    out = {}
    for kind in LOOKED_PLACE_KINDS:
        rel_posix = kind if place == LOOKED_TOP else (place + '/' + kind)
        if kind in collisions or rel_posix in damaged_rels:
            out[kind] = 'not_looked_for'
            continue
        ent = by_name.get(kind)
        if ent is None:
            out[kind] = 'not_looked_for' if rel_posix in sent_rels else 'absent'
            continue
        try:
            st = os.lstat(ent.path)
        except OSError:
            out[kind] = 'not_looked_for'
            continue
        if not stat.S_ISREG(st.st_mode) or not _looked_file_readable(ent.path):
            out[kind] = 'not_looked_for'
            continue
        out[kind] = 'sent' if rel_posix in sent_rels else 'not_looked_for'
    return out


def _inspect_looked_containers(top, sent_rels):
    walk_incomplete = False
    seen_sent = {k: False for k in LOOKED_CONTAINER_KINDS}
    seen_unsent = {k: False for k in LOOKED_CONTAINER_KINDS}
    confirmed_sent_rels = set()
    stack = [(Path(top), (), False)]
    while stack:
        cur_dir, rel_parts, under_pycache = stack.pop()
        try:
            entries = sorted(os.scandir(cur_dir), key=lambda e: os.fsencode(e.name))
        except OSError:
            walk_incomplete = True
            continue
        for ent in entries:
            name = ent.name
            if not rel_parts and name == '.git':
                continue
            if not _looked_is_utf8(name):
                for kind in _looked_observed_container_kinds(name):
                    seen_unsent[kind] = True
                try:
                    st = os.lstat(ent.path)
                    if stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
                        walk_incomplete = True
                except OSError:
                    walk_incomplete = True
                continue
            try:
                st = os.lstat(ent.path)
            except OSError:
                walk_incomplete = True
                continue
            ck = looked_container_kind(name)
            if stat.S_ISLNK(st.st_mode):
                if ck is not None:
                    seen_unsent[ck] = True
                try:
                    target_st = os.stat(ent.path)
                    if not stat.S_ISREG(target_st.st_mode):
                        walk_incomplete = True
                except OSError:
                    walk_incomplete = True
                continue
            if stat.S_ISDIR(st.st_mode):
                if ck is not None:
                    seen_unsent[ck] = True
                stack.append((Path(ent.path), rel_parts + (name,), under_pycache or name == '__pycache__'))
                continue
            if not stat.S_ISREG(st.st_mode):
                if ck is not None:
                    seen_unsent[ck] = True
                continue
            if ck is None:
                continue
            rel_posix = '/'.join(rel_parts + (name,))
            if under_pycache or not _looked_file_readable(ent.path) or rel_posix not in sent_rels:
                seen_unsent[ck] = True
            else:
                seen_sent[ck] = True
                confirmed_sent_rels.add(rel_posix)
    for rel in sent_rels:
        if rel not in confirmed_sent_rels:
            for ck in _looked_observed_container_kinds(posixpath.basename(rel)):
                seen_unsent[ck] = True
    out = {}
    for ck in LOOKED_CONTAINER_KINDS:
        if walk_incomplete or seen_unsent[ck]:
            out[ck] = 'not_looked_for'
        elif seen_sent[ck]:
            out[ck] = 'sent'
        else:
            out[ck] = 'absent'
    return out


def looked_record(top, doc, sent_rels):
    """Build an assure-core.looked/v1 record by inspecting the whole checkout at `top` against `sent_rels`.
    True-or-silent (LR2): never writes 'absent' unless the place or whole checkout was inspected cleanly."""
    sent = set(sent_rels)
    damaged = {_looked_collision_name(rel) for rel in sent if not _looked_is_utf8(rel)}
    places_out = []
    for place in looked_places({} if doc is None else doc):
        places_out.append({'place': place, 'kinds': _inspect_looked_place(top, place, sent, damaged)})
    places_out.append({'place': LOOKED_ALL_DEPTHS, 'kinds': _inspect_looked_containers(top, sent)})
    return {'schema': LOOKED_SCHEMA, 'places': places_out}


def looked_record_bytes(record):
    """Canonical UTF-8 JSON bytes for raw/LOOKED.json."""
    return (json.dumps(record, indent=2, ensure_ascii=False) + '\n').encode('utf-8')

def _collection_size(files):
    return REQUEST_OVERHEAD + sum(_encoded(name, len(data)) for name, data in files.items())


def _refresh_looked(collected, top, doc, limits, encoded):
    sent = {name[len(PREFIX):] for name in collected.files if name.startswith(PREFIX)}
    data = looked_record_bytes(looked_record(top, doc, sent))
    if len(data) <= min(LOOKED_MAX_BYTES, limits.file_bytes) and encoded + _encoded(LOOKED_RECORD, len(data)) <= limits.body_bytes:
        collected.files[LOOKED_RECORD] = data


def checkout_path(top, rel):
    """Issue #5736 (with #5727's codex-journey 3272): the path to open tracked file `rel` at, never through a link and
    never outside the checkout. Every component under the resolved checkout root is lstat'ed: none may be a link (the
    file, or any directory above it), each one above it must be a directory and the file a regular file, and its
    resolved path must lie inside the resolved root. Returns a Path to read, ABSENT when a component does not exist,
    or None to refuse `rel` by name. Nothing is followed."""
    root = os.path.realpath(top)
    cur, parts, st = root, rel.split('/'), None
    if any(p in ('', '.', '..') for p in parts):
        return None
    for i, part in enumerate(parts):
        cur = os.path.join(cur, part)
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            return ABSENT
        except OSError:
            return None
        if stat.S_ISLNK(st.st_mode) or (i < len(parts) - 1 and not stat.S_ISDIR(st.st_mode)):
            return None
    if st is None or not stat.S_ISREG(st.st_mode) or not os.path.realpath(cur).startswith(root + os.sep):
        return None
    return Path(cur)


def _declaration(top, cap):
    """The checkout's `.assure/declaration.json` under `top` as a JSON object; None when absent, a link, over `cap`
    bytes or not a JSON object."""
    try:
        data = checkout_file_bytes(top, CHECKOUT_DECLARATION, cap)
        if data is None:
            return None
        doc = json.loads(data.decode('utf-8'))
    except (Refusal, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _roots(value):
    """Normalised relative directory names of a list of root strings; None when it is not a non-empty list of strings
    or one names the whole checkout (`.`). A root through `..` names no tracked file and is dropped."""
    if not isinstance(value, list) or not value or not all(isinstance(r, str) for r in value):
        return None
    out = []
    for raw in value:
        parts = [p for p in raw.strip().replace('\\', '/').split('/') if p not in ('', '.')]
        if not parts:
            return None                       # `.` or `/`: the whole checkout
        if '..' in parts:
            continue                          # outside the checkout: names no tracked file
        root = '/'.join(parts)
        if root not in out:
            out.append(root)
    return out or None


def app_roots(top, cap):
    """Issue #3841: the `app_roots` of the checkout's `.assure/declaration.json` under `top`, as normalised relative
    directory names (`./serve/` reads `serve`); None when there is no such file (a link is not read), it is over `cap`
    bytes or not a JSON object, `app_roots` is not a non-empty list of names, or a root names the whole checkout (`.`).
    None reads the checkout as before: the free tier reads wide. Issue #3925: a present `app_roots` key that is None
    here never reaches that wide read; `from_checkout` refuses it first (`unusable_roots`)."""
    doc = _declaration(top, cap)
    return _roots(doc.get('app_roots')) if doc is not None else None


_DOTTED = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*')
_LOCATOR = re.compile(r'([^\s:]+\.py)(?::[0-9]+)?')


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def _ancestors(rel_dir):
    parts = rel_dir.split('/') if rel_dir else []
    return {'/'.join(parts[:k]) for k in range(len(parts))}


class Bound:
    """Issue #3841 (night read 10742 HIGH-1): what a declaration with `app_roots` sends from the checkout. The roots
    (with `resource_roots`), and everything the checker loads by name from outside them, so no file the checker reads
    on main goes missing:
    - every tracked Python file directly in a directory above a root, the checkout's top included: the launcher entry
      modules (`wsgi.py`, `app.py`; extract_readboundary `LAUNCHER_ENTRY_MODULES`), Django's and FastAPI's loaded
      modules (`manage.py`, `settings.py`, `asgi.py`, `main.py`; their readset `LOADED`), and the `<dir>/<name>.py`
      files the shadowed-import census looks for (a top-level `flask.py`);
    - every `<dir>/<name>/__init__.py` under such a directory: each root's ancestor package `__init__.py` and the
      package form of a shadowing import;
    - every module the declaration names (a dotted name such as `app.guards.login_required`, or a locator such as
      `serve/api.py:242`), and the directories above it as above;
    - r3 (night read at 15d9c77e, HIGH-1): every config module a kept module loads by name with a literal
      `from_object("a.b")` or `from_pyfile("name.py")` (extract_readboundary `CONFIG_BY_NAME_LOADERS`, resolved by
      `_config_target`), looked up as the checker does in the directories above the kept modules and their `instance/`
      folders; that file alone, not its directory.
    `requirements.md` is always sent."""

    def __init__(self, roots, resource_roots, named):
        self.roots = roots
        self.resource_roots = resource_roots
        self.named = named
        self.loaded = set()
        self.follow_imports = False       # the plan's app subset (below): every in-repository module the kept ones import
        self.dirs = set()
        for r in roots + resource_roots:
            self.dirs |= _ancestors(r)

    def resolve(self, tracked):
        """Add the directories of each named module that is tracked (`tracked`: the checkout's paths): the checker
        adopts it, so the directories above it are searched as the roots' are."""
        for rel in self.named & set(tracked):
            self.dirs |= _ancestors(posixpath.dirname(rel)) | {posixpath.dirname(rel)}
        return self

    def config_loads(self, top, tracked, cap):
        """r3: add to `loaded` each tracked Python file a kept module (or an added one, in turn) loads by name as Flask
        config. The kept modules are parsed here, before the size check; a module over `cap` bytes or not Python 3
        is skipped (the size check or the checker names it)."""
        tset = set(tracked)
        kept = [t for t in tracked if t.endswith('.py') and self.keeps(t)]
        dirs = {''}
        for rel in kept:
            d = posixpath.dirname(rel)
            dirs |= _ancestors(d) | {d}
        todo, seen = list(kept), set()
        while todo:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            for kind, value in _config_loads_in(checkout_path(top, rel), cap):
                for cand in _config_candidates(kind, value, dirs):
                    if cand in tset and not self.keeps(cand):
                        self.loaded.add(cand)
                        todo.append(cand)
        return self

    def imports(self, top, tracked, cap):
        """The plan's app subset (the Director, 19 Oct 2026): add to `loaded` each tracked Python module a kept module
        imports (absolute from the checkout's top or a directory above a root, or relative to its package), and in
        turn what those import, to a fixed point, so no in-repository code the app reaches is left out. Returns
        whether anything was added."""
        tset = set(tracked)
        search = {''} | self.dirs
        todo = [t for t in tracked if t.endswith('.py') and self.keeps(t)]
        seen, added = set(), False
        while todo:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            for cand in _import_candidates(checkout_path(top, rel), rel, search, cap):
                if cand in tset and not self.keeps(cand):
                    self.loaded.add(cand)
                    todo.append(cand)
                    added = True
        return added

    def under(self, rel):
        return _under(rel, self.roots) or _under(rel, self.resource_roots)

    def keeps(self, rel):
        if rel == 'requirements.md' or self.under(rel) or rel in self.named or rel in self.loaded:
            return True
        d = posixpath.dirname(rel)
        if d in self.dirs:
            return True
        return posixpath.basename(rel) == '__init__.py' and d and posixpath.dirname(d) in self.dirs


CONFIG_BY_NAME = {'from_object': 'obj', 'from_pyfile': 'filename'}     # the loader and its argument's keyword
_IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')


def _config_loads_in(path, cap):
    """(loader, literal) for each `<x>.from_object("...")` / `<x>.from_pyfile("...")` in the module at `path`
    (`checkout_path`'s answer: anything but a checked Path is not opened, issue #5736)."""
    if not isinstance(path, Path):
        return []
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode) or st.st_size > cap:
            return []
        tree = ast.parse(path.read_bytes())
    except (OSError, SyntaxError, ValueError):
        return []
    out = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in CONFIG_BY_NAME):
            continue
        arg = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == CONFIG_BY_NAME[n.func.attr]),
                                            None)
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            out.append((n.func.attr, arg.value))
    return out


def _config_candidates(kind, value, dirs):
    """The repository paths `kind(value)` can load from under `dirs`, as `_config_target` resolves them: a dotted
    `from_object` name's module or package at each prefix; a relative `from_pyfile` name in each directory and its
    `instance/` folder."""
    out = set()
    if kind == 'from_object':
        parts = [x for x in re.split(r'[.:]', value) if x]
        if not parts or not all(_IDENT.fullmatch(x) for x in parts):
            return out
        for d in dirs:
            for k in range(1, len(parts) + 1):
                base = posixpath.join(d, *parts[:k])
                out.update((base + '.py', base + '/__init__.py'))
        return out
    name = value.replace('\\', '/')
    if not name or name.startswith('/') or re.match(r'^[A-Za-z]:/', name):
        return out
    for d in dirs:
        for base in (d, posixpath.join(d, 'instance')):
            rel = posixpath.normpath(posixpath.join(base, name))
            if rel != '..' and not rel.startswith('../'):
                out.add(rel)
    return out


def _module_paths(base, parts):
    """The files a dotted module path `parts` may be under `base`: each prefix's package `__init__.py`, the module
    itself and its package form."""
    out = set()
    for k in range(1, len(parts) + 1):
        stem = posixpath.join(base, *parts[:k]) if base else '/'.join(parts[:k])
        out.update((stem + '.py', stem + '/__init__.py'))
    return out


def _import_candidates(path, rel, search, cap):
    """The repository paths the imports of the module at `path` (`rel` in the checkout) may load. `path` is
    `checkout_path`'s answer: anything but a checked Path is not opened (issue #5736)."""
    if not isinstance(path, Path):
        return set()
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode) or st.st_size > cap:
            return set()
        tree = ast.parse(path.read_bytes())
    except (OSError, SyntaxError, ValueError):
        return set()
    here = posixpath.dirname(rel)
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                for d in search:
                    out |= _module_paths(d, a.name.split('.'))
        elif isinstance(n, ast.ImportFrom):
            names = [a.name for a in n.names if a.name != '*']
            if n.level:
                base = here
                for _ in range(n.level - 1):
                    base = posixpath.dirname(base)
                parts = n.module.split('.') if n.module else []
                bases = [base]
            else:
                parts = n.module.split('.') if n.module else []
                bases = sorted(search)
            for d in bases:
                if parts:
                    out |= _module_paths(d, parts)
                for name in names:
                    out |= _module_paths(d, parts + [name])
    return out


APP_ROOTS_SHAPE = 'a list of relative folder paths inside the checkout, such as ["app"]'
_SHOWN = 200                  # characters of a refused app_roots value the reason quotes
# Issue #3925 round 2 (the Director: "what is needed to get a reading so a customer side agent can configure"): the
# refusal's `detail.accepted_shape`, one fixed string, beside `received`, `entries` and `suggested_app_roots`.
APP_ROOTS_ACCEPTED = ("a non-empty list of repository-relative directory paths that exist in the checkout, with no "
                      "'..' and not '.'")
FLASK_STACK = 'python/flask'          # action.declaration_draft.STACK: the stack app_subset_roots finds app objects of


def _root_entries(value, dirs):
    """`detail.entries` of a refused `app_roots` value: one `{reason}` for a value that is not a list (`not_a_list`)
    or is empty (`empty`), else one `{index, reason}` per entry `_roots` cannot use: `not_a_string`, `whole_checkout`
    (`.` or `/`), `escapes_repository` (through `..`), or `not_found` (no tracked file under it, when `dirs`, the
    checkout's tracked directories, is known). A usable entry has no item."""
    if not isinstance(value, list):
        return [{'reason': 'not_a_list'}]
    if not value:
        return [{'reason': 'empty'}]
    out = []
    for i, raw in enumerate(value):
        parts = [p for p in raw.strip().replace('\\', '/').split('/') if p not in ('', '.')] \
            if isinstance(raw, str) else None
        reason = ('not_a_string' if parts is None else 'whole_checkout' if not parts
                  else 'escapes_repository' if '..' in parts
                  else 'not_found' if dirs is not None and '/'.join(parts) not in dirs else None)
        if reason is not None:
            out.append({'index': i, 'reason': reason})
    return out


def _suggested_roots(top, doc, env, cap, *, listing=None):
    """`detail.suggested_app_roots`: the tracked directories holding the declared framework's app object, as
    `app_subset_roots` finds them (its one root, else the directory of each module creating an app object), read only
    from the tracked Python files `from_checkout` lists; with the checkout's tracked directories. [] when the
    declaration names another stack than Flask's, or none is found; never sent."""
    try:
        listing = listing if listing is not None else _ls_files(top, env)
    except Refusal:
        return [], set()
    rels = []
    for row in listing.split(b'\0'):
        try:
            rels.append(row.partition(b'\t')[2].decode('utf-8'))
        except UnicodeDecodeError:
            continue
    dirs = {d for rel in rels if rel for d in _ancestors(rel)} - {''}
    if doc.get('schema') == IDENTITY_SCHEMA and doc.get('stack') != FLASK_STACK:
        return [], dirs
    roots, candidates = app_subset_roots(top, _tracked_python(listing), cap)
    found = roots if roots is not None else sorted({posixpath.dirname(c) for c in candidates})
    return [r for r in found if r in dirs], dirs


def unusable_roots(doc, top=None, env=None, cap=None, *, listing=None):
    """Issue #3925 (remodel 36131 MEDIUM-1; the Director's option A): Refusal('bad_input') when a declaration object
    has an `app_roots` key that yields no usable root (`_roots` None: not a non-empty list of strings, a `.` root, or
    only roots outside the checkout), naming the value and the accepted shape; None otherwise. Such a key never widens
    the read to the whole checkout: the run stops before any file is sent. No `app_roots` key reads as before.
    Round 2 (the Director's word): the detail says what to declare, for an agent: `received` (the value as declared),
    `accepted_shape`, `entries` (`_root_entries`) and `suggested_app_roots` (`_suggested_roots`, from the checkout at
    `top`; [] without it)."""
    if doc is None or 'app_roots' not in doc or _roots(doc['app_roots']) is not None:
        return None
    suggested, dirs = _suggested_roots(top, doc, env or {}, cap, listing=listing) if top is not None else ([], None)
    shown = json.dumps(doc['app_roots'])
    shown = shown if len(shown) <= _SHOWN else shown[:_SHOWN] + '...'
    return Refusal('bad_input', '%s names app_roots %s, which names no usable folder; app_roots must be %s. Nothing '
                   'was sent' % (CHECKOUT_DECLARATION, shown, APP_ROOTS_SHAPE), field='app_roots',
                   received=doc['app_roots'], accepted_shape=APP_ROOTS_ACCEPTED,
                   entries=_root_entries(doc['app_roots'], dirs), suggested_app_roots=suggested)


def send_bound(top, cap):
    """The `Bound` of the checkout's declaration, or None to read the checkout as before."""
    return bound_of(_declaration(top, cap))


def bound_of(doc):
    """The `Bound` of a declaration object, or None to read the checkout as before."""
    roots = _roots(doc.get('app_roots')) if doc is not None else None
    if roots is None:
        return None
    # #3882 night read HIGH-1 (release 471af432 held, 18 Oct 2026): the checker's rule 15(b) decides
    # `from_object(<factory parameter>)` from every call site of a declared factory, anywhere in the repository; a
    # bounded send would withhold those in sibling directories (tests/conftest.py) and read the load as resolved where
    # the wide read refuses it. Until the send keeps a factory's call sites, a declared factory reads the checkout wide.
    if names_factory(doc):
        return None
    resource = doc.get('resource_roots')
    resource = [r for r in resource if isinstance(r, str)] if isinstance(resource, list) else []
    if any(not [p for p in r.strip().replace('\\', '/').split('/') if p not in ('', '.')] for r in resource):
        return None                           # a `.` resource root: the whole checkout
    resource_roots = _roots(resource) or []
    named = set()
    for text in _strings(doc):
        text = text.strip()
        m = _LOCATOR.fullmatch(text)
        if m and '..' not in m.group(1).split('/'):
            named.add(m.group(1).lstrip('./') if m.group(1).startswith('./') else m.group(1))
        elif _DOTTED.fullmatch(text):
            parts = text.split('.')
            for k in range(1, len(parts) + 1):
                base = '/'.join(parts[:k])
                named.update((base + '.py', base + '/__init__.py'))
    return Bound(roots, resource_roots or [], named)


def names_factory(doc):
    """Whether a declaration object's `app_objects` names a `factory` (#3882: such a declaration reads the checkout
    wide, whatever its `app_roots`)."""
    objs = doc.get('app_objects') if isinstance(doc, dict) else None
    return isinstance(objs, list) and any(isinstance(o, dict) and o.get('factory') for o in objs)


def bound_line(top, files, cap):
    """The log line of a bounded checkout read (`files` as sent), or None when the read was not bounded."""
    b = send_bound(top, cap)
    if b is None:
        return None
    sent = [n[len(PREFIX):] for n in files if n.startswith(PREFIX) and n.endswith('.py')]
    inside = sum(1 for rel in sent if b.under(rel))
    return ('Assure: read %d Python file(s) under app_roots %s and %d the checker loads by name outside them, from %s'
            % (inside, json.dumps(b.roots), len(sent) - inside, CHECKOUT_DECLARATION))


def _under(rel, roots):
    return any(rel == r or rel.startswith(r + '/') for r in roots)


REQUEST_OVERHEAD = 4096       # the body's other keys (profile, the declaration's name, commit, ...), at least this


def _encoded(name, size):
    """Bytes `name` and `size` bytes of content take in the request body (`serve.bundle.request_body`):
    `"<name>":"<base64>",`, plus the file's row in `raw/REPOSITORY.json` (path, bytes, sha256, mode), base64 too."""
    row = len(name.encode('utf-8')) + 150
    return len(name.encode('utf-8')) + 4 * ((size + 2) // 3) + 6 + 4 * ((row + 2) // 3)


def _declared_stack(data):
    """#3840: the `stack` of a raw/declaration.json of schema assure.identity.declaration/v1 (FastAPI, Django,
    standard-library http.server), else None. That form's raw/REPOSITORY.json carries the declaration's sha256 as
    `declaration_sha256` (QUICKSTART-API section 15), one derived value; a Flask declaration's manifest is unchanged."""
    try:
        doc = json.loads(bytes(data).decode('utf-8'))
    except (TypeError, ValueError):
        return None
    if not isinstance(doc, dict) or doc.get('schema') != IDENTITY_SCHEMA or not isinstance(doc.get('stack'), str):
        return None
    return doc['stack']

_UNSET = object()


def nextjs_present(top):
    package = checkout_file_bytes(top, 'package.json', REQUIREMENTS_DRAFT_BYTES)
    return nextjs_collect.uses_next(package) and bool(nextjs_collect.inventory(top, routes_only=True))


def nextjs_checkout(top, allow, limits, env):
    from serve import bundle
    out, modes, encoded = bundle.Collected(), {}, REQUEST_OVERHEAD
    roots = nextjs_collect.observed_roots(top)
    for rel in nextjs_collect.inventory(top):
        name = bundle.check_name(PREFIX + rel, allow)
        rule = next(rule for rule in allow.optional if rule.matches(name))
        item = checkout_file_bytes(top, rel, bundle.rule_cap(rule, limits), with_mode=True)
        if item is None:
            raise Refusal('bad_input', 'a Next.js input disappeared during collection')
        data, mode = item
        encoded += _encoded(name, len(data))
        if len(modes) + 4 > limits.files or encoded > limits.body_bytes:
            raise Refusal('oversize_input', 'the Next.js checkout exceeds the submission bound')
        withhold.check_express_file(name, data, nextjs_collect.repository_kind)
        out.files[name] = data
        modes[rel] = mode
    if nextjs_collect.observed_roots(top) != roots:
        raise Refusal('bad_input', 'the Next.js app directories changed during collection')
    out.files[nextjs_collect.ROOT_RECORD] = json.dumps(roots, sort_keys=True).encode('utf-8')
    return out, modes


def express_checkout(top, allow, limits, env, *, listing=None):
    """Collect tracked Express source and npm metadata with bounds and confidentiality checks."""
    from serve import bundle

    out, modes, encoded = bundle.Collected(), {}, REQUEST_OVERHEAD
    for rel, mode, stage in _express_entries(top, env, require_complete=True, listing=listing):
        if withhold.express_repository_kind(rel) is None:
            continue
        name = bundle.check_name(PREFIX + rel, allow)
        if mode not in (b'100644', b'100755') or stage != b'0':
            raise Refusal('bad_input', 'the selected Express input is linked or conflicted in the index', path=name)
        if len(modes) + 3 > limits.files:
            raise Refusal('oversize_input', 'the selected Express files exceed the profile file-count limit')
        rule = next(rule for rule in tuple(allow.required) + tuple(allow.optional) if rule.matches(name))
        data = _express_read(top, rel, bundle.rule_cap(rule, limits))
        encoded += _encoded(name, len(data))
        if encoded > limits.body_bytes:
            raise Refusal('oversize_input', 'the selected Express files exceed the encoded request limit',
                          measure='total')
        withhold.check_express_file(name, data)
        out.files[name] = data
        modes[rel] = mode.decode('ascii')
    return out, modes


def from_checkout(top, allow, limits, env, bound=_UNSET, *, declaration=_UNSET, inspect_looked=True, listing=None):
    """serve-102 (DD-156 item 3, one step): the repository read from the checkout itself, when profile python-auth is
    given neither artefacts nor a connection. Every tracked regular file at HEAD's index (`git ls-files -s -z`, read
    only) that is Python source or requirements.md becomes `raw/repository/<path>`; other tracked files are not read.
    Issue #3841: with `app_roots` in the checkout's `.assure/declaration.json`, only the Python files under those roots
    are sent, with what the checker loads by name outside them (`Bound`); issue #3925: an `app_roots` key that yields
    no usable root is refused `bad_input` before any file is read for sending (`unusable_roots`; round 2: its detail's
    `suggested_app_roots` parses the listed Python files in the runner, never sent). When the files to send would
    encode past `limits.body_bytes`, `oversize_input` names the encoded size, the limit and `app_roots` before any file
    is sent (issue #4748: for a declared factory, that `app_roots` does not narrow the read);
    with `app_roots`, the kept modules are parsed first for config loaded by name (`Bound.config_loads`).
    Returns (bundle.Collected, {path: git mode}). A name the profile does not admit is listed in `ignored`."""
    from serve import bundle
    doc = _declaration(top, limits.file_bytes) if declaration is _UNSET else declaration
    if bound is _UNSET:
        refused = unusable_roots(doc, top, env, limits.file_bytes, listing=listing)   # #3925: first
        if refused is not None:
            raise refused
    listing = listing if listing is not None else _ls_files(top, env)
    bound = bound_of(doc) if bound is _UNSET else bound
    roots = bound.roots if bound is not None else None
    if bound is not None:
        tracked = []
        for row in listing.split(b'\0'):
            try:
                tracked.append(row.partition(b'\t')[2].decode('utf-8'))
            except UnicodeDecodeError:
                continue
        bound.resolve(tracked).config_loads(top, tracked, limits.file_bytes)
        while bound.follow_imports and bound.imports(top, tracked, limits.file_bytes):
            bound.config_loads(top, tracked, limits.file_bytes)
    out, modes, chosen, interp_chosen, encoded, locks = bundle.Collected(), {}, [], [], REQUEST_OVERHEAD, []
    pins = lock_choice(top, doc, send_lock_files(env), limits.file_bytes)[0]   # #5727
    raw_stack = doc.get('stack') if doc is not None and doc.get('schema') == IDENTITY_SCHEMA else None
    stack = raw_stack if isinstance(raw_stack, str) and raw_stack in GO_LIBRARY_PACKAGES else None   # issue #7714
    python_stack = raw_stack is None or (isinstance(raw_stack, str) and raw_stack.startswith('python/'))
    lplaces = looked_places({} if doc is None else doc) if python_stack else []
    place_rels = {(k if p == LOOKED_TOP else p + '/' + k) for p in lplaces for k in LOOKED_PLACE_KINDS}
    for row in listing.split(b'\0'):
        if not row:
            continue
        meta, _tab, path = row.partition(b'\t')
        mode = meta.split(b' ', 1)[0].decode('ascii', 'replace')
        try:
            rel = path.decode('utf-8')
        except UnicodeDecodeError:
            continue
        if mode in ('100644', '100755') and is_dependency_file(rel):
            locks.append(rel)                    # issue #3128: read here for the derived record
        elif stack and mode in ('100644', '100755') and posixpath.basename(rel) in (GO_MOD, GO_SUM):
            locks.append(rel)                    # issue #7714: a go/gin declaration's go.mod / go.sum, read here, never sent
        pin = mode in ('100644', '100755') and rel in pins
        req_src = mode in ('100644', '100755') and (rel.endswith('.py') or rel == 'requirements.md')
        req_kept = pin or (req_src and (bound is None or bound.keeps(rel)))
        interp_only = (not req_kept and python_stack and mode in ('100644', '100755')
                       and '__pycache__' not in rel.split('/')
                       and (rel in place_rels or looked_container_kind(posixpath.basename(rel)) is not None))
        if not req_kept and not interp_only:
            continue
        name = PREFIX + rel
        try:
            bundle.check_name(name, allow)
        except Refusal:
            out.ignored.append(name)
            continue
        full = checkout_path(top, rel)
        if full is ABSENT:
            continue
        if full is None:                         # #5736, and #5727 pins: a link on its path, or outside the checkout
            out.ignored.append(name)
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode):
            continue
        cap = limits.file_bytes
        if (pin or interp_only) and st.st_size > cap:
            continue                             # #5727 / LOOKED-RECORD-1: oversize pin or interpreter file stays unsent
        if st.st_size > cap:
            raise Refusal('oversize_input', '%s is %d bytes; the limit is %d' % (name, st.st_size, cap))
        if interp_only:
            interp_chosen.append((name, rel, mode, full, st.st_size))
        else:
            chosen.append((name, rel, mode, full))
            encoded += _encoded(name, st.st_size)
    if encoded > limits.body_bytes:
        python = sum(1 for _n, rel, _m, _f in chosen if rel.endswith('.py'))
        if roots is None and names_factory(doc):
            # issue #4748: app_roots narrows nothing for a declared factory (`bound_of`), so it is not the next step
            raise Refusal('oversize_input', 'the checkout holds %d tracked Python files that encode to %d bytes; the '
                          'limit is %d bytes: %s names a factory in app_objects, so every tracked Python file is read '
                          '(the check reads every place the factory is called) and app_roots does not narrow it'
                          % (python, encoded, limits.body_bytes, CHECKOUT_DECLARATION), measure='total', factory=True)
        if roots is None:
            raise Refusal('oversize_input', 'the checkout holds %d tracked Python files that encode to %d bytes; the '
                          'limit is %d bytes: name the directories your app runs from in app_roots in %s (for example '
                          '"app_roots": ["app"]) and only the files under them are sent'
                          % (python, encoded, limits.body_bytes, CHECKOUT_DECLARATION), measure='total')
        raise Refusal('oversize_input', 'the %d tracked Python files the read selects (under app_roots %s, and those the '
                      'checker loads by name outside them) encode to %d bytes; the limit is '
                      '%d bytes: narrow app_roots in %s to the directories your app runs from'
                      % (python, json.dumps(roots), encoded, limits.body_bytes, CHECKOUT_DECLARATION), measure='total')
    for name, rel, mode, full in chosen:
        out.files[name] = full.read_bytes()
        modes[rel] = mode
    for name, rel, mode, full, size in interp_chosen:
        if name in out.files or encoded + _encoded(name, size) > limits.body_bytes:
            continue
        try:
            with full.open('rb') as source:
                data = source.read(limits.file_bytes + 1)
        except OSError:
            continue
        if len(data) > limits.file_bytes or encoded + _encoded(name, len(data)) > limits.body_bytes:
            continue
        out.files[name] = data
        modes[rel] = mode
        encoded += _encoded(name, len(data))
    read = {}
    for rel in locks:
        full = checkout_path(top, rel)           # issue #5736: the derived record reads no file through a link
        if not isinstance(full, Path):
            continue
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and st.st_size <= LOCK_FILE_BYTES:
            read[rel] = full.read_bytes()
    record = library_versions(read, stack=stack)
    if record:
        out.files[LIBRARY_VERSIONS] = library_versions_bytes(record)
    if python_stack and inspect_looked:
        _refresh_looked(out, top, doc, limits, _collection_size(out.files))
    out.ignored.sort()
    return out, modes



def snapshot_listing(entries):
    """Build the index-shaped listing for a trusted snapshot of regular files and modes."""
    rows = []
    for rel, (data, mode) in sorted(entries.items(), key=lambda item: os.fsencode(item[0])):
        rows.append(f'{mode} {git_blob_id(data)} 0\t'.encode('ascii') + os.fsencode(rel) + b'\0')
    return b''.join(rows)


def _ls_files(top, env, *, profile=PROFILE):
    """`git ls-files -s -z` of the checkout at `top` (read only), as bytes; the typed refusal when it is no checkout."""
    child_env = {k: env[k] for k in ('PATH', 'HOME', 'SYSTEMROOT') if env.get(k)}
    if env.get('GIT_CONFIG_NOSYSTEM') == '1':
        child_env['GIT_CONFIG_NOSYSTEM'] = '1'
    child_env.setdefault('PATH', '/usr/bin:/bin')
    try:
        p = subprocess.run(['git', '-C', str(top), 'ls-files', '-s', '-z'], env=child_env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=GIT_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError):
        p = None
    if p is None or p.returncode != 0:
        raise Refusal('bad_input', 'profile %s with neither artefacts nor connection reads the checkout: run '
                      'actions/checkout before this step' % profile)
    return p.stdout


def _tracked_python(listing):
    """The tracked regular Python files (and requirements.md) of a `_ls_files` listing, as relative paths."""
    out = []
    for row in listing.split(b'\0'):
        if not row:
            continue
        meta, _tab, path = row.partition(b'\t')
        mode = meta.split(b' ', 1)[0]
        try:
            rel = path.decode('utf-8')
        except UnicodeDecodeError:
            continue
        if mode in (b'100644', b'100755') and (rel.endswith('.py') or rel == 'requirements.md'):
            out.append(rel)
    return out


# The plan's app subset (#4907, final round): where the Flask app object is created, found in the runner the way the
# drafter finds app objects (the identity engine's Flask proposal reader `_read`; no engine code is imported here):
# a call named `Flask` (or of a module-level subclass of it), in a module outside these directories and test-only
# files (anything under tests/ or test/, test_*.py, *_test.py, conftest.py).
SUBSET_SKIP_DIRS = frozenset({'tests', 'test', 'docs', 'migrations'})
SUBSET_SCAN_SKIP = frozenset({'.git', '.hg', '.svn', 'venv', '.venv', 'virtualenv', 'env', 'site-packages',
                              'dist-packages', 'node_modules', '__pycache__', '.tox', '.nox', '.mypy_cache',
                              '.pytest_cache', '.eggs'})


def _test_only(rel):
    parts = rel.split('/')
    name = parts[-1]
    return any(x in ('tests', 'test') for x in parts[:-1]) or name.startswith('test_') or name.endswith('_test.py') \
        or name == 'conftest.py'


def _skipped(rel):
    return _test_only(rel) or any(x in SUBSET_SKIP_DIRS or x in SUBSET_SCAN_SKIP for x in rel.split('/')[:-1])


def _builds_flask(trees):
    """The modules (paths) of `trees` ({rel: ast.Module}) that create a Flask app object: a call named `Flask`, or a
    call of a class defined at module level in the repository whose base is `Flask` / `flask.Flask`."""
    def callname(c):
        f = c.func
        return f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
    ctors = {'Flask'}
    for tree in trees.values():
        for n in tree.body:
            if isinstance(n, ast.ClassDef) and any(
                    (isinstance(b, ast.Name) and b.id == 'Flask')
                    or (isinstance(b, ast.Attribute) and b.attr == 'Flask') for b in n.bases):
                ctors.add(n.name)
    return {rel for rel, tree in trees.items()
            if any(isinstance(n, ast.Call) and callname(n) in ctors for n in ast.walk(tree))}


def app_subset_roots(top, tracked, cap):
    """The plan's app subset (#4907, final round): the `app_roots` of the checkout's Flask app, found in the runner
    before any request, as the drafter finds them: in order, a top-level package holding the app construction, the
    outermost nested package holding one, a top-level directory without `__init__.py` holding one (a `src/` layout),
    else the root-level module holding one (a single-file app; `Bound.imports` follows what it imports). Returns
    (roots, candidates): `roots` is the one app's roots, or None when the subset cannot be computed soundly, and
    `candidates` the modules that create an app object (none: no app object found; the rule that applies yielding
    more than one root, or a module creating an app object outside that rule's one root (#5291): several
    candidates). A module over `cap` bytes or not Python 3 is not parsed."""
    trees = {}
    for rel in sorted(tracked):
        if not rel.endswith('.py') or _skipped(rel):
            continue
        path = checkout_path(top, rel)          # issue #5736: never parsed through a link
        if not isinstance(path, Path):
            continue
        try:
            st = os.lstat(path)
            if not stat.S_ISREG(st.st_mode) or st.st_size > cap:
                continue
            trees[rel] = ast.parse(path.read_bytes())
        except (OSError, SyntaxError, ValueError):
            continue
    building = _builds_flask(trees)
    if not building:
        return None, []
    candidates = sorted(building)
    dirs = sorted({rel.split('/')[0] for rel in trees if '/' in rel})
    packages = {rel for rel in tracked if rel.endswith('/__init__.py')}

    def holds(d):
        return any(p.startswith(d + '/') for p in building)

    roots = [d for d in dirs if d not in SUBSET_SKIP_DIRS and d + '/__init__.py' in packages and holds(d)]
    if not roots:
        pkgs = sorted({p.rsplit('/', 1)[0] for p in packages if p.count('/') >= 2})
        tops = [d for d in pkgs if d.rsplit('/', 1)[0] + '/__init__.py' not in packages and not _skipped(d + '/x.py')]
        roots = [d for d in tops if holds(d)]
    if not roots:
        roots = [d for d in dirs if d not in SUBSET_SKIP_DIRS and d not in SUBSET_SCAN_SKIP
                 and d + '/__init__.py' not in packages and holds(d)]
    if not roots:
        roots = sorted(p for p in building if '/' not in p)
    if len(roots) != 1:
        return None, candidates
    if any(not _under(c, roots) for c in candidates):     # issue #5291: an app object outside the one root
        return None, candidates
    return roots, candidates


def checkout_for_plan(top, allow, limits, env, *, draft, declaration=_UNSET):
    """The plan's app subset (the Director, 19 Oct 2026; #4907, final round). `from_checkout` under `limits` (the
    plan's, as `GET /v1/profiles` publishes them), returning (collected, modes, None). When that read is over the
    limit and the checkout's declaration names no `app_roots` (a first run has none), the app subset is computed in
    the runner, before any request (`app_subset_roots`: the directories where the Flask app object is created, found
    as the drafter finds app objects; `Bound` adds what the checker loads by name outside them and, `Bound.imports`,
    every in-repository module they import). Only that subset is read under the plan's limit, `draft(subset files,
    library versions bytes)` drafts its declaration from it (the record `declaration_draft` gives; the drafted
    `app_roots` come back), and the check runs on the same files. Returns (collected, modes, {roots, sent_bytes,
    whole_bytes, record, candidates}).

    Refused before any upload, typed `oversize_input` with `measure: total` (the Action adds the plan's sentence:
    the plan, its limit, app_roots and the plan that reads more), never a partial app sent silently: no app object
    found (`app_subset: none`); app objects in several places (`app_subset: several`, with `candidates`); the app's
    own subset still over the limit (`from_checkout`'s refusal naming the roots, `app_subset: over`). Issue #4748:
    for a declared factory (`factory` in the detail) app_roots narrows nothing, so none of these names it as a step:
    the subset over the limit keeps the wide read's factory reason, and the Action's sentence leaves app_roots out."""
    doc = _declaration(top, limits.file_bytes) if declaration is _UNSET else declaration
    try:
        collected, modes = from_checkout(top, allow, limits, env, declaration=doc)
        return collected, modes, None
    except Refusal as e:
        first = e
        if (e.outcome != 'oversize_input' or e.detail.get('measure') != 'total'
                or (doc is not None and _roots(doc.get('app_roots')) is not None)):
            raise
    tracked = _tracked_python(_ls_files(top, env))
    whole = 0
    for rel in tracked:
        checked = checkout_path(top, rel)        # issue #5736: the whole-checkout size counts only checked files
        if not isinstance(checked, Path):
            continue
        try:
            st = os.lstat(checked)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode):
            whole += st.st_size
    roots, candidates = app_subset_roots(top, tracked, limits.file_bytes)
    if roots is None and not candidates:
        raise Refusal('oversize_input', '%s; Assure found no Flask app object in the checkout, so it could not send '
                      'only your app' % first.reason, **dict(first.detail, app_subset='none'))
    if roots is None:
        raise Refusal('oversize_input', '%s; Assure found a Flask app object in several places (%s), so it could not '
                      'pick one app to send' % (first.reason, ', '.join(candidates)),
                      **dict(first.detail, app_subset='several', candidates=candidates))
    bound = Bound(list(roots), [], set())
    bound.follow_imports = True
    try:
        collected, modes = from_checkout(top, allow, limits, env, bound=bound, declaration=doc)
    except Refusal as e:
        if e.outcome == 'oversize_input' and e.detail.get('measure') == 'total' and first.detail.get('factory'):
            # issue #4748: "narrow app_roots" narrows nothing for a declared factory; keep the wide read's reason
            raise Refusal(e.outcome, '%s; the app Assure found (under %s) is over the limit too'
                          % (first.reason, json.dumps(list(roots))),
                          **dict(e.detail, factory=True, app_subset='over', roots=list(roots))) from None
        if e.outcome == 'oversize_input' and e.detail.get('measure') == 'total':
            raise Refusal(e.outcome, e.reason, **dict(e.detail, app_subset='over', roots=list(roots))) from None
        raise
    repo = {n[len(PREFIX):]: d for n, d in collected.files.items() if n.startswith(PREFIX)}
    record = draft(repo, collected.files.get(LIBRARY_VERSIONS))
    sent = sum(len(d) for d in repo.values())
    return collected, modes, {'roots': list(roots), 'sent_bytes': sent, 'whole_bytes': whole, 'record': record,
                              'candidates': candidates}

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.


# A local Pro source scope. It shares the checkout and withholding rails, but
# does not change any profile's upload allow-list or its shipping behavior.
PRO_SNAPSHOT_BYTES = 24 * 1024 * 1024
_PRO_EXTENSIONS = ('.py', '.js', '.mjs', '.cjs', '.jsx', '.ts', '.mts', '.cts', '.tsx')
_PRO_OMIT = frozenset({'.git', '.hg', '.svn', '.next', '.venv', '.tox', '.nox', '.cache',
                       'node_modules', '__pycache__', 'dist', 'build', 'coverage', 'vendor', 'venv'})
_PRO_PRIVATE = re.compile(r'held[-_]?out|\.env|credential|(?:^|/)(?:\.?ssh|operator[-_][^/]+|private|\.aws|\.gnupg)(?:/|$)', re.I)


def _pro_kind(rel):
    parts = rel.split('/')
    if (_PRO_PRIVATE.search(rel) or any(p.lower() in _PRO_OMIT for p in parts)
            or not withhold.javascript_path_allowed(rel)):
        return None
    if parts[-1] == 'package.json':
        return 'package'
    schema = (parts[-1] in ('schema.prisma', 'schema.sql') or
              ('migrations' in parts[:-1] and rel.endswith('.sql')))
    if not schema and not rel.endswith(_PRO_EXTENSIONS) and rel != 'requirements.md':
        return None
    return 'source'


def pro_sources(top, env, *, decompile_tests, is_test):
    """Read a tracked, bounded snapshot. Cold starts never open authored requirements.

    Every source blob is checked against the index. Do not trim a partial
    program to fit a budget. Refuse changing, conflicting or oversized inputs.
    """
    listing = _ls_files(top, env)
    sources, tests, requirements, withheld_tests = {}, {}, None, []
    size = 0
    selected = set()
    for row in listing.split(b'\0'):
        if not row:
            continue
        meta, _, raw = row.partition(b'\t')
        try:
            rel = raw.decode('utf-8')
            mode, blob, stage = meta.decode('ascii').split()
        except (UnicodeError, ValueError):
            raise Refusal('bad_input', 'Resolve the non-UTF-8 or inconsistent checkout index.') from None
        if rel == 'requirements.md' and decompile_tests:
            continue
        category = _pro_kind(rel)
        if not category:
            continue
        test = is_test(rel)
        if test and not decompile_tests:
            continue
        if (stage != '0' or mode not in ('100644', '100755') or len(rel) > 512 or rel.casefold() in selected
                or not rel.isprintable() or any(ord(c) < 32 for c in rel)):
            raise Refusal('bad_input', f'{rel}:1 module — Resolve links, duplicate names or unmerged sources.', path=rel)
        selected.add(rel.casefold())
        if len(selected) > 2048:
            raise Refusal('oversize_input', f'{rel}:1 module — Split the checkout into complete application scopes.')
        try:
            data = checkout_file_bytes(top, rel, min(2 << 20, PRO_SNAPSHOT_BYTES - size))
        except Refusal as exc:
            if exc.outcome == 'oversize_input':
                advice = 'Split this file or use a smaller complete application scope.'
            else:
                advice = 'Restore a readable regular file in the tracked checkout.'
            raise Refusal(exc.outcome, f'{rel}:1 module — {advice} {exc.reason}', **exc.detail) from None
        if data is None:
            raise Refusal('bad_input', f'{rel}:1 module — Restore the tracked source.', path=rel)
        oid = hashlib.sha256(b'blob %d\0' % len(data) + data).hexdigest() if len(blob) == 64 else git_blob_id(data)
        if oid != blob:
            raise Refusal('bad_input', f'{rel}:1 module — Resolve source drift against the Git index.', path=rel)
        size += len(data)
        try:
            withhold.check_express_file(withhold.EXPRESS_REPOSITORY_PREFIX + rel, data, _pro_kind)
        except Refusal as exc:
            if not test:
                raise Refusal(exc.outcome, f'{rel}:1 module — Review the withheld source. {exc.reason}',
                              **exc.detail) from None
            # A blocked test cannot propose a clause. It never changes the
            # production read set and no test contents leave this collector.
            withheld_tests.append(rel)
            continue
        if rel == 'requirements.md':
            requirements = data.decode('utf-8-sig')
        else:
            (tests if test else sources)[rel] = data
    if listing != _ls_files(top, env):
        raise Refusal('bad_input', 'Checkout index changed while selecting the application. Retry on a stable checkout.')
    return sources, tests, requirements, sorted(withheld_tests)
