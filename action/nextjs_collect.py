"""Next.js file selection for the legacy draft and the native App Router reader.

`select(tracked, declaration)` chooses, from a checkout's tracked files (`git ls-files -s` rows as (mode, path)), the
files the draft profile typescript-nextjs-declared-model sends as `raw/repository/<path>`: exactly the files the
typescript/nextjs adapter's ingest reads (a pinned suffix inside the declaration's app_roots or resource_roots, the
framework's guard files, next.config.* and package.json at any depth, the clone-root tsconfig.json / jsconfig.json, a
lock file a declared lock_locator names, a module the declaration names by path), plus the declaration's
requirements_file. The constants are copies of the adapter's (`assure/` never ships in the Action tree);
tests/serving/test_nextjs_collect_accept.py holds them equal, and holds the chosen set equal to the adapter's own
ingest over its committed fixtures.

Named gap for promotion (#6450): the adapter's ingest now also reads every file the roots reach by a static import,
and names an in-scope file of an unpinned suffix a not_read gap. This read set is still the roots-and-probes rule; the
runner has no parser to follow imports, so this set is a subset of the adapter's scope (night shift 11159 LOW-1): a
file outside the roots that a route imports is not uploaded, and the promotion must send more (every tracked code file
outside third-party directories, under the size bounds) for the server's ingest to scope.

The legacy adapter selection reports the following omissions:
- a file the adapter would read whose name the profile's input pattern does not admit (a parallel slot `@name`, an
  intercepting route `(.)name`, a dot inside brackets) is not sent and is named in `unread` with reason `path_form`;
- a file under a forbidden name (`.env`) or fragment is never sent and is named in `withheld`;
- a file the adapter would read that is not a regular file (a link, a submodule) is named in `unread` with reason
  `not_regular`.

The native App Router profile uses the bounded local inventory and source screening below.
Standard library only; it reads no file and runs no command.
execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false;
physical_validation false; simulation true; self_approved false."""
from __future__ import annotations

from pathlib import PurePosixPath

def _proposal_inputs():
    try:
        from action import proposal_inputs
        return proposal_inputs
    except ImportError:
        import assure.proposal_inputs as proposal_inputs
        return proposal_inputs


PROFILE = 'typescript-nextjs-declared-model'
PREFIX = 'raw/repository/'
# Copies of the adapter's constants (assure/checkers/identity/adapters/typescript_common/pins.py, tsconfig.py and
# typescript_nextjs/__init__.py); the acceptance holds each equal to its source.
SUFFIXES = ('.js', '.mjs', '.cjs', '.jsx', '.ts', '.mts', '.cts', '.tsx')
PROBE_NAMES = ('package.json', 'next.config.js', 'next.config.mjs', 'next.config.ts')
GUARD_FILES = ('middleware.ts', 'middleware.js', 'proxy.ts', 'proxy.js',
               'src/middleware.ts', 'src/middleware.js', 'src/proxy.ts', 'src/proxy.js')
ALIAS_FILES = ('tsconfig.json', 'jsconfig.json')
LOCK_NAMES = ('package-lock.json', 'yarn.lock', 'pnpm-lock.yaml')
FORBIDDEN_FRAGMENTS = ()
FORBIDDEN_NAMES = ('.env',)
REGULAR_MODES = ('100644', '100755')
# The draft profile row's optional input pattern (serve/profile-drafts/typescript-nextjs-declared-model.json).
PATTERN = (r'raw/repository/(?:(?:[A-Za-z0-9_.-]+|\([A-Za-z0-9_-]+\)|\[(?:\.\.\.)?[A-Za-z0-9_-]+\]'
           r'|\[\[\.\.\.[A-Za-z0-9_-]+\]\])/){0,10}[A-Za-z0-9_.-]+')


def _strings(value):
    return [v for v in value if isinstance(v, str)] if isinstance(value, (list, tuple)) else []


def _roots(declaration):
    return [r.strip('/') for key in ('app_roots', 'resource_roots') for r in _strings(declaration.get(key))]


def _declared_modules(declaration):
    """The adapter's `_declared_modules`: the paths before `#` of every qualified name the declaration gives."""
    names = []
    for g in declaration.get('guards') or []:
        names.append(g.get('definition') if isinstance(g, dict) else None)
    for c in declaration.get('credentials') or []:
        if isinstance(c, dict):
            names.append(c.get('verifier') if isinstance(c.get('verifier'), str) else None)
            names.extend(c.get('issuer') or [] if isinstance(c.get('issuer'), list) else [])
    rev = declaration.get('revocation')
    if isinstance(rev, dict):
        names.append(rev.get('reader'))
    for key in ('signout_views', 'issuers', 'credential_checks', 'registration_routes', 'revokers'):
        names.extend(declaration.get(key) or [])
    return {n.partition('#')[0] for n in names if isinstance(n, str) and '#' in n}


def _declared_locks(declaration):
    """The adapter's `declared_lock_paths`: the paths a declared `lock_locator` names, without the `:line`."""
    rows = list(declaration.get('libraries')) if isinstance(declaration.get('libraries'), (list, tuple)) else []
    creds = declaration.get('credentials')
    rows += [c.get('library') for c in creds if isinstance(c, dict)] if isinstance(creds, (list, tuple)) else []
    out = set()
    for lib in rows:
        loc = lib.get('lock_locator') if isinstance(lib, dict) else None
        if isinstance(loc, str) and loc:
            out.add(loc.partition(':')[0])
    return out


def _forbidden(path):
    return any(f in path for f in FORBIDDEN_FRAGMENTS) or any(p in FORBIDDEN_NAMES for p in path.split('/'))


def _read_by_adapter(path, roots, modules, locks):
    name = PurePosixPath(path).name
    probe = path in GUARD_FILES or name in PROBE_NAMES
    lock = name in LOCK_NAMES and path in locks
    alias = path in ALIAS_FILES
    if PurePosixPath(path).suffix not in SUFFIXES and not (probe or lock or alias):
        return False
    in_roots = any(path == r or path.startswith(r + '/') for r in roots)
    return in_roots or probe or lock or alias or path in modules


def admitted(path):
    return _proposal_inputs().nextjs_admitted(path)


def select(tracked, declaration):
    """{send: [path], unread: [{path, reason}], withheld: [path]}, each sorted by path."""
    declaration = declaration if isinstance(declaration, dict) else {}
    roots, modules, locks = _roots(declaration), _declared_modules(declaration), _declared_locks(declaration)
    requirements = declaration.get('requirements_file')
    send, unread, withheld = [], [], []
    for mode, path in sorted(tracked, key=lambda row: row[1]):
        if _forbidden(path):
            withheld.append(path)
            continue
        if not (_read_by_adapter(path, roots, modules, locks) or path == requirements):
            continue
        if mode not in REGULAR_MODES:
            unread.append({'path': path, 'reason': 'not_regular'})
        elif not admitted(path):
            unread.append({'path': path, 'reason': 'path_form'})
        else:
            send.append(path)
    return {'send': send, 'unread': unread, 'withheld': withheld}


# The native reader consumes the entire submitted module graph. Discovery only
# probes the package and route *names*. Collection reads bytes after path checks.
STACK = 'typescript/nextjs'
ROUTE_NAMES = frozenset('route' + suffix for suffix in ('.ts', '.js', '.mts', '.tsx', '.jsx'))


def is_route(rel):
    return _proposal_inputs().nextjs_is_route(rel)


def uses_next(data):
    return _proposal_inputs().nextjs_uses_package(data)


def repository_kind(rel):
    from action import withhold
    if not admitted(rel) or not withhold.javascript_path_allowed(rel):
        return None
    base = rel.rsplit('/', 1)[-1]
    root_file = rel.removeprefix('src/')
    if '/' not in root_file and root_file == 'vercel.json':
        return 'package'
    if (rel.endswith(SUFFIXES) or (base.startswith(('route.', 'page.')) and
                                    (rel.startswith('app/') or rel.startswith('src/app/')))
            or ('/' not in root_file and root_file.startswith(('next.config.', 'instrumentation.', 'server.',
                                                               'middleware.', 'proxy.', 'tsconfig.', 'jsconfig.')))):
        return 'source'
    if base == 'package.json' or rel in ('package-lock.json', *ALIAS_FILES):
        return 'package'
    return None


def inventory(top, *, routes_only=False):
    """List working files before parsing; a skipped possible route cannot leave a complete inventory."""
    import os
    import stat
    from action import withhold
    from serve.outcomes import Refusal
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root = os.dup(top) if isinstance(top, int) else os.open(top, flags)
    names = []
    count = 0

    def walk(fd, prefix):
        nonlocal count
        before = os.fstat(fd)
        with os.scandir(fd) as entries:
            for entry in entries:
                count += 1
                if count > 100000:
                    raise Refusal('oversize_input', 'Next.js file inventory exceeds its entry bound')
                name = entry.name
                rel = '/'.join(filter(None, (prefix, name)))
                if routes_only and not (rel in ('app', 'src') or rel.startswith(('app/', 'src/app/')) or rel == 'src/app'):
                    continue
                if name in ('.git', '.next', 'node_modules'):
                    continue
                app_tree = rel == 'app' or rel.startswith(('app/', 'src/app/')) or rel == 'src/app'
                # Inspect no metadata or content at a protected name.
                # Groups and dynamic segments are legal directories, never leaf names.
                # Test a candidate child against the same path grammar and depth limit.
                segment = (app_tree and name.startswith(('(', '[')) and admitted(rel + '/route.ts'))
                if not (admitted(rel) or segment) or not withhold.javascript_path_allowed(rel):
                    if app_tree or name.startswith(('middleware.', 'proxy.', 'next.config.')):
                        raise Refusal('bad_input', 'the Next.js application inventory contains an unread path')
                    continue
                mode = entry.stat(follow_symlinks=False).st_mode
                if segment and not stat.S_ISDIR(mode):
                    raise Refusal('bad_input', 'a Next.js route segment must be a directory')
                if stat.S_ISDIR(mode):
                    if name.startswith('.') or name in withhold._EXPRESS_EXCLUDED_DIRS:
                        if app_tree:
                            raise Refusal('bad_input', 'a directory inside the Next.js application was excluded')
                        continue
                    sub = os.open(name, flags, dir_fd=fd)
                    try:
                        walk(sub, rel)
                    finally:
                        os.close(sub)
                elif stat.S_ISLNK(mode):
                    raise Refusal('bad_input', 'the submitted Next.js tree contains an unresolved link')
                elif (is_route(rel) if routes_only else repository_kind(rel)):
                    if not stat.S_ISREG(mode):
                        raise Refusal('bad_input', 'an input to the Next.js reader is not a regular file')
                    names.append(rel)
        after = os.fstat(fd)
        if (before.st_mtime_ns, before.st_ctime_ns) != (after.st_mtime_ns, after.st_ctime_ns):
            raise Refusal('bad_input', 'the Next.js inventory changed during collection')
    try:
        walk(root, '')
    except OSError:
        raise Refusal('bad_input', 'a directory in the Next.js inventory could not be read') from None
    finally:
        os.close(root)
    return sorted(names)


ROOT_RECORD = 'raw/NEXTJS-ROOTS.json'
ROOT_SCHEMA = 'assure.nextjs.roots/v2'
ROOT_KEYS = ('app', 'src/app', 'pages', 'src/pages')


def roots_sha256(record):
    """Canonical directory evidence, independent of the enclosing manifest digest."""
    import hashlib
    import json
    evidence = {key: record[key] for key in ('schema', *ROOT_KEYS)}
    return hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode('ascii')).hexdigest()


def unknown_roots():
    return {'schema': ROOT_SCHEMA, **dict.fromkeys(ROOT_KEYS, 'not_looked_for')}


def observed_roots(top):
    """Observe directory existence on the physical checkout, including empty and ignored-only directories."""
    import os
    import stat
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    report = unknown_roots()
    def state(fd, name):
        try:
            mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
            return 'present' if stat.S_ISDIR(mode) else 'not_looked_for'
        except FileNotFoundError:
            return 'absent'
        except OSError:
            return 'not_looked_for'
    root = os.dup(top) if isinstance(top, int) else os.open(top, flags)
    try:
        for key in ('app', 'pages'):
            report[key] = state(root, key)
        src_state = state(root, 'src')
        if src_state == 'absent':
            report['src/app'] = report['src/pages'] = 'absent'
        elif src_state == 'present':
            try:
                src = os.open('src', flags, dir_fd=root)
            except OSError:
                return report
            try:
                for key in ('app', 'pages'):
                    report['src/' + key] = state(src, key)
            finally:
                os.close(src)
        return report
    finally:
        os.close(root)
