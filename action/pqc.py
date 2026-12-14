"""Prepare an explicitly authorized PQC checkout and render its proof tree."""
import json
import os
from pathlib import PurePosixPath
import re

from action import repository_manifest, withhold
from serve import bundle, render, secrets
from serve.outcomes import Refusal

PROFILE = 'pqc-all-boundaries'
FLOORS = ('general', 'enterprise', 'proved-only')
_MAX_FILES = 1024
_MAX_FILE = 1024 * 1024
_MAX_TOTAL = 8 * _MAX_FILE
HOLDS = 'HOLDS'
STATUSES = (HOLDS, 'DISPROVEN', 'NOT ESTABLISHED')
_FILE_NAMES = frozenset({
    'requirements.txt', 'pyproject.toml', 'poetry.lock', 'package.json', 'package-lock.json', 'go.mod',
    'pom.xml', 'build.gradle', 'Cargo.toml', 'Gemfile.lock', 'Caddyfile', 'sshd_config', 'ssh_config',
    'pg_hba.conf', 'postgresql.conf', 'my.cnf', 'my.ini', 'nginx.conf', 'jvm.options',
})
_SUFFIXES = frozenset({
    '.py', '.cnf', '.conf', '.dsn', '.cjs', '.mjs', '.js', '.ts', '.go', '.java', '.properties',
    '.yaml', '.yml', '.json', '.tf', '.cts', '.mts', '.template', '.ini', '.toml', '.jvmopts', '.options', '.args',
})
_PATH = re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z')
_PRIVATE = frozenset({'auth', 'secrets', 'keys', 'certs',
                      'node_modules', 'vendor', '__pycache__', 'dist', 'build', 'target', 'private'})


def _candidate(rel):
    path = PurePosixPath(rel)
    if path.parts[:2] == ('.github', 'workflows'):
        return False
    return (path.name in _FILE_NAMES or path.name.lower() in {'caddyfile', 'sshd_config', 'ssh_config'}
            or path.suffix.lower() in _SUFFIXES or path.name.startswith(('sshd_config.', 'ssh_config.'))
            or bool({'ssh_config.d', 'sshd_config.d'}.intersection(path.parts[:-1])))


def _path_allowed(rel):
    return not any(part.startswith('.') or part.casefold() in _PRIVATE or 'credential' in part.casefold()
                   or 'inbox' in part.casefold().split('-')
                   for part in rel.split('/'))


def _screen(rel, data):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise Refusal('bad_input', 'PQC check inputs require UTF-8 text', path=rel) from None
    if '\0' in text or secrets.screen(text) or secrets.secret_kind(text) or withhold._express_credential_text(text) \
            or withhold._EXPRESS_SECRET_LITERAL.search(text):
        raise Refusal('bad_input', 'a PQC input contains binary data or possible embedded credentials', path=rel)
    if rel.lower().endswith('.json'):
        try:
            value = bundle.parse_json(data)
        except Refusal:
            if PurePosixPath(rel).name in {'package.json', 'package-lock.json'}:
                # Unreadable dependency metadata must reach the check as an input gap.
                # The placeholder carries no bytes that escaped the JSON credential screen.
                return '{'
            raise Refusal('bad_input', 'a PQC JSON input could not be screened', path=rel) from None
        if withhold._express_json_credentials(value):
            raise Refusal('bad_input', 'a PQC input contains possible embedded credentials', path=rel)
        todo = [value]
        while todo:
            item = todo.pop()
            if isinstance(item, dict):
                todo.extend(item)
                todo.extend(item.values())
            elif isinstance(item, list):
                todo.extend(item)
            elif isinstance(item, str) and (secrets.screen(item) or secrets.secret_kind(item)):
                raise Refusal('bad_input', 'a PQC input contains possible embedded credentials', path=rel)
    return text


def checkout(root, environ, floor):
    """Read the tracked checkout. Refuse a candidate whose bytes cannot be screened."""
    if floor not in FLOORS:
        raise Refusal('bad_input', 'PQC floor must be general, enterprise or proved-only')
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        reqs = []
        for name in sorted(set(os.listdir(fd)) & {'REQUIREMENTS.md', 'requirements.md'}):
            data = repository_manifest.checkout_file_bytes(fd, name, bundle.MAX_REQUIREMENTS_BYTES)
            if data is not None:
                reqs.append(bundle.check_requirements(_screen(name, data)))
        if len(reqs) != 1:
            raise Refusal('bad_input', 'provide one root REQUIREMENTS.md for the PQC check')

        files, total = {}, 0
        for row in repository_manifest._ls_files(root, environ, profile=PROFILE).split(b'\0'):
            if not row:
                continue
            meta, sep, path = row.partition(b'\t')
            if not sep:
                raise Refusal('bad_input', 'the PQC source inventory could not be read')
            mode, _, stage = meta.split()
            rel = os.fsdecode(path)
            if mode in (b'040000', b'160000'):
                raise Refusal('bad_input', 'the PQC check requires an expanded source inventory')
            if not _candidate(rel):
                continue
            if (mode not in (b'100644', b'100755') or stage != b'0'
                    or len(rel) > 512 or not _PATH.fullmatch(rel)):
                raise Refusal('bad_input', 'a tracked PQC input has an unsupported path or Git mode')
            if not _path_allowed(rel):
                raise Refusal('bad_input', 'a PQC input path is outside the upload scope')
            data = repository_manifest.checkout_file_bytes(fd, rel, _MAX_FILE)
            if data is None:
                raise Refusal('bad_input', 'a tracked PQC input is missing from the checkout', path=rel)
            total += len(data)
            if total > _MAX_TOTAL or len(files) >= _MAX_FILES:
                raise Refusal('oversize_input', 'the PQC source inventory exceeds the upload limits')
            files[rel] = _screen(rel, data)
        return {'requirement': reqs[0], 'floor': floor, 'files': files}
    finally:
        os.close(fd)


def request(client, payload):
    body = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if len(body) > bundle.LIMITS.body_bytes:
        raise Refusal('oversize_input', 'the PQC request exceeds the upload limit')
    status, tree = client._call('POST', '/v1/check', body, route='pqc_check')
    if (status != 200 or not isinstance(tree, dict) or tree.get('claim') != PROFILE
            or tree.get('status') not in STATUSES
            or any(not isinstance(tree.get(key), list)
                   for key in ('boundaries', 'dependencies', 'open_premises', 'diagnostics'))
            or (tree['status'] == HOLDS and (payload['floor'] != 'general' or not tree['open_premises']))):
        raise Refusal('api_error', 'the API did not return a valid PQC proof tree')
    return tree


def headline(tree):
    return render.pqc_headline(tree['status'], tree.get('open_premises'), tree.get('native_claim', tree))


def markdown(tree):
    lines = ['## Post-quantum cryptography', '', '**' + headline(tree) + '**', '']
    for title, key in (
        ('Cryptographic boundaries', 'boundaries'),
        ('Dependency tree', 'dependencies'),
        ('Input gaps', 'diagnostics'),
    ):
        if not tree[key]:
            continue
        lines.extend(('### ' + title, ''))
        for row in tree[key]:
            status = row.get('status', '')
            if status == HOLDS:
                status = headline(row)
            name = row.get('claim') or row.get('boundary') or row.get('package') or row.get('path') or ''
            if row.get('version'):
                name += ' ' + row['version']
            path = row.get('path') or row.get('file')
            location = path or ''
            if path and type(row.get('line')) is int:
                location += ':' + str(row['line'])
            native = row.get('native_claim') or {}
            basis = (native['basis'] + ' basis') if native.get('basis') in ('judgement', 'theorem') else ''
            label = ' · '.join(part for part in (status, name, location if location != name else '', basis) if part)
            lines.append('- ' + render.esc(label))
            if native.get('obligation_id'):
                lines.append('  - Rule: ' + render.esc(native['obligation_id']))
            theorem = native.get('theorem')
            if isinstance(theorem, dict) and theorem.get('name'):
                role = 'Cited theorem' if native.get('basis') == 'theorem' else 'Companion rule'
                lines.append('  - ' + role + ': ' + render.esc(theorem['name']))
            elif basis == 'judgement basis':
                lines.append('  - The companion rule describes the check. This receipt cites no theorem.')
            for finding in [row, *row.get('findings', [])]:
                if finding is not row:
                    loc = finding.get('path') or finding.get('file') or ''
                    if loc and type(finding.get('line')) is int:
                        loc += ':' + str(finding['line'])
                    if loc:
                        lines.append('  - ' + render.esc(loc))
                for field in ('reason', 'witness', 'fix', 'closer'):
                    if finding.get(field):
                        values = finding[field] if isinstance(finding[field], list) else [finding[field]]
                        lines.extend('  - ' + render.esc(value) for value in values)
        lines.append('')
    if tree['open_premises']:
        lines.extend(('### Open premises', ''))
        lines.extend('- ' + render.esc(premise) for premise in tree['open_premises'])
    return '\n'.join(lines).rstrip() + '\n'
