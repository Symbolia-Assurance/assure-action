"""Source selectors shared with the thin Action's declaration draft clients.

This module reads only the supplied paths and bytes. The callers screen the
checkout and request before passing it on to the declaration proposer.
"""
from __future__ import annotations

import ast
import json
import re
import warnings


#: issue #7595: directories whose files are not the repository's own application (tests, vendored copies, virtual
#: environments); test modules by name too
_NOT_THE_APP = frozenset({'test', 'tests', 'testing', 'venv', '.venv', 'virtualenv', '.tox', 'site-packages',
                          'dist-packages', 'node_modules', 'vendor', 'vendored', '_vendor', 'third_party',
                          'third-party', 'thirdparty'})


def the_apps_file(name):
    parts = name.split('/')
    return not (any(p in _NOT_THE_APP for p in parts[:-1]) or parts[-1] == 'conftest.py'
                or parts[-1].startswith('test_') or parts[-1].endswith('_test.py'))


STDLIB_STACK = 'python/stdlib-http'
STDLIB_REASON = ('Assure could not locate a standard-library HTTP server constructed with a named request handler '
                 'or WSGI application. Commit an assure.identity.declaration/v1 declaration for python/stdlib-http '
                 'at .assure/declaration.json. For a custom dispatch shape, review the adapter bridge: '
                 'https://github.com/Symbolia-Assurance/assure-action/blob/main/docs/ADAPTER-BRIDGE.md')


class NoStdlibEntry(ValueError):
    """The supplied repository has no supported stdlib HTTP entry."""


def stdlib_entries(files):
    """Candidate direct server constructions. An entry locates submitted code for review, never a guard verdict."""
    entries = []
    for path, data in sorted(files.items()):
        if not path.endswith('.py') or not the_apps_file(path):
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                tree = ast.parse(data)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
        imports, definitions = {}, {}
        bindings = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                name = node.id
            elif isinstance(node, ast.alias):
                name = node.asname or node.name.partition('.')[0]
            elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
            else:
                continue
            bindings[name] = bindings.get(name, 0) + 1
        def qualified(expr):
            if isinstance(expr, ast.Name):
                return imports.get(expr.id) if bindings.get(expr.id) == 1 else None
            if isinstance(expr, ast.Attribute):
                base = qualified(expr.value)
                return base + '.' + expr.attr if base else None
            return None
        for stmt in tree.body:
            if isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    root = alias.name.partition('.')[0]
                    imports[alias.asname or root] = alias.name if alias.asname else root
            elif isinstance(stmt, ast.ImportFrom) and stmt.module and not stmt.level:
                for alias in stmt.names:
                    imports[alias.asname or alias.name] = stmt.module + '.' + alias.name
            elif isinstance(stmt, (ast.ClassDef, ast.FunctionDef)):
                definitions[stmt.name] = stmt
        module_parts = path[:-3].split('/')
        if module_parts[-1] == '__init__':
            module_parts.pop()
        if not module_parts or not all(part.isidentifier() for part in module_parts):
            continue
        for stmt in tree.body:
            if not isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Expr)) or not isinstance(stmt.value, ast.Call):
                continue
            call = stmt.value
            if isinstance(call.func, ast.Attribute) and call.func.attr == 'serve_forever' and isinstance(call.func.value, ast.Call):
                call = call.func.value
            factory = qualified(call.func)
            if factory in ('http.server.HTTPServer', 'http.server.ThreadingHTTPServer'):
                index, keyword, kind = 1, 'RequestHandlerClass', ast.ClassDef
            elif factory == 'wsgiref.simple_server.make_server':
                index, keyword, kind = 2, 'app', ast.FunctionDef
            else:
                continue
            selected = call.args[index] if len(call.args) > index else next(
                (arg.value for arg in call.keywords if arg.arg == keyword), None)
            target = definitions.get(selected.id) if isinstance(selected, ast.Name) else None
            if not isinstance(target, kind) or bindings.get(target.name) != 1 or target.lineno >= call.lineno:
                continue
            if kind is ast.ClassDef and not any(qualified(base) == 'http.server.BaseHTTPRequestHandler'
                                                for base in target.bases):
                continue
            entries.append((path, '.'.join(module_parts), target, call.lineno))
    return entries


NEXTJS_PREFIX = 'raw/repository/'
NEXTJS_PATTERN = (r'raw/repository/(?:(?:[A-Za-z0-9_.-]+|\([A-Za-z0-9_-]+\)|\[(?:\.\.\.)?[A-Za-z0-9_-]+\]'
           r'|\[\[\.\.\.[A-Za-z0-9_-]+\]\])/){0,10}[A-Za-z0-9_.-]+')
_NEXTJS_PATTERN_RE = re.compile(NEXTJS_PATTERN)


def _bad_path(path):
    parts = path.split('/')
    return (path == '' or path.startswith('/') or '\x00' in path or '\\' in path or '..' in parts or '.' in parts
            or '' in parts)


def nextjs_admitted(path):
    """Whether `raw/repository/<path>` is a name the draft profile accepts (its pattern, and serve.bundle.check_name's
    segment rule)."""
    return not _bad_path(path) and _NEXTJS_PATTERN_RE.fullmatch(NEXTJS_PREFIX + path) is not None


NEXTJS_STACK = 'typescript/nextjs'
NEXTJS_ROUTE_NAMES = frozenset('route' + suffix for suffix in ('.ts', '.js', '.mts', '.tsx', '.jsx'))


def nextjs_is_route(rel):
    parts = rel.split('/')
    return parts[-1] in NEXTJS_ROUTE_NAMES and (parts[0] == 'app' or parts[:2] == ['src', 'app'])


def nextjs_uses_package(data):
    try:
        doc = json.loads(data.decode('utf-8'))
    except (ValueError, AttributeError, RecursionError):
        return False
    return isinstance(doc, dict) and any(isinstance(doc.get(k), dict) and
        isinstance(doc[k].get('next'), str) and doc[k]['next']
        for k in ('dependencies', 'devDependencies', 'peerDependencies'))
