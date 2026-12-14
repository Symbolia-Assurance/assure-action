"""python-auth's declaration, drafted in the runner and proposed for one-step acceptance (serve-102; DD-150, DD-156).

When the files sent for profile python-auth-declared-model hold no `raw/declaration.json`, the Action drafts one from
the repository bytes it sends and runs the check on the draft. The verdict is then bounded by an unaccepted draft:
the log, the job summary and the step output `declaration=unaccepted-draft` say so. Under the Director's rule of 11 Oct
2026 (Assure never writes into the repository; it provides a pull request), the draft is proposed in a pull request
of Assure's own: one commit on the base branch's tip that writes only the drafts' files (issue #2927: each profile's
at its own path, a second drafter's added beside the first's while the open pull request's body names it), pushed
only to the branch `assure/declaration-proposal`, and a pull request from that branch into the base branch (the pull
request's base, or the repository's default branch on any other event); an open one is updated, never duplicated. Merging it is the
acceptance. A run on a pull request whose declaration is not yet on the base branch is bounded the same way.

The Action delegates drafting to POST /v1/declaration-proposal, which calls the identity engine's
`assure.checkers.identity.proposal.propose`. The five-field record, including per-leaf sources and confirm,
returns unchanged. A partial draft retains unread fields for review; the checker's admission still decides whether
it can check that declaration. No checker code is copied into the public Action.

Standard library, serve.outcomes and the caller's action.client.Client only. The child processes are git
with an argument list: read-only reads of the checkout, and for the proposal `fetch`, `hash-object -w`,
`read-tree`/`update-index`/`write-tree` on a private index, `commit-tree` and `push` of that one commit to
`assure/declaration-proposal` (and its deletion when the pull request cannot be opened, but on a 403: issue #7371).
The work tree and the index are never touched. execution_authorized false; hardware_authorized false;
industrial_release_authorized false; release_allowed false; physical_validation false; simulation true;
self_approved false."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import unicodedata
import warnings
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

from serve import FLAGS
from serve.outcomes import Refusal

STDLIB_STACK = 'python/stdlib-http'
STDLIB_REASON = ('Assure could not locate a standard-library HTTP server constructed with a named request handler '
                 'or WSGI application. Commit an assure.identity.declaration/v1 declaration for python/stdlib-http '
                 'at .assure/declaration.json. For a custom dispatch shape, review the adapter bridge: '
                 'https://github.com/Symbolia-Assurance/assure-action/blob/main/docs/ADAPTER-BRIDGE.md')


def _proposal_inputs():
    try:
        from action import proposal_inputs
        return proposal_inputs
    except ImportError:
        import assure.proposal_inputs as proposal_inputs
        return proposal_inputs


def stdlib_entries(files):
    return _proposal_inputs().stdlib_entries(files)


def _the_apps_file(name):
    return _proposal_inputs().the_apps_file(name)

PROFILE = 'python-auth-declared-model'
EXPRESS_PROFILE = 'typescript-express-declared-model'
EXPRESS_STACK = 'typescript/express'
NEXTJS_PROFILE = 'typescript-nextjs-declared-model'
NEXTJS_STACK = 'typescript/nextjs'
JS_STACKS = {EXPRESS_PROFILE: EXPRESS_STACK, NEXTJS_PROFILE: NEXTJS_STACK}
EXPRESS_SCHEMA = 'assure.identity.declaration/v1'
NAME = 'raw/declaration.json'
CHECKOUT_PATH = '.assure/declaration.json'          # where an accepted declaration lives in a checked-out repository
PROPOSAL_SCHEMA = 'assure.identity.declaration-proposal/v1'
STACK = 'python/flask'
SCHEMA = 'assure.python-auth.declaration/v1'
CONFIG_ROW = 'CONFIG'   # a to_confirm row that is a config premise in config_surfaces (proposal/python_flask.py)
PROPOSAL_BRANCH = 'assure/declaration-proposal'   # Assure's own branch; never the base, the head or the default
TITLE = 'Assure: proposed intent \u2014 review and merge to accept'   # issue #2927: one title for every profile's draft
NEVER_COMMITS = ('Assure never commits to your branches; it opens one pull request proposing each profile\'s draft at '
                 'its own path under .assure/; merging it is the acceptance.')
APPROVE_AND_RUN = ('GitHub may hold this pull request\'s Assure check as awaiting approval: someone with write access '
                   'clicks **Approve and run** in the box at the bottom of its Conversation tab (or on the run\'s page '
                   'under Actions).')   # issue #3175: the workflow token opened it, so its run can wait unannounced
_SECTION = '<!-- assure-draft: %s -->'                 # issue #2927: where one file's section of the body starts
PERMISSIONS_SENTENCE = ('to open the proposal, give the workflow `contents: write` and `pull-requests: write` under '
                        '`permissions:` (and let GitHub Actions create pull requests in the repository settings)')
BOT = ('github-actions[bot]', '41898282+github-actions[bot]@users.noreply.github.com')
OUTPUT_BOUNDED = 'declaration=unaccepted-draft'
BOUNDED = 'bounded by an unaccepted declaration draft'
SIGNOUT = re.compile(r'(log|sign)_?(out|off)', re.I)
GIT_TIMEOUT_S = 60
SKIP_DIRS = frozenset({'tests', 'test', 'docs', 'migrations'})
SHORTCUTS = {'get': 'GET', 'post': 'POST', 'put': 'PUT', 'patch': 'PATCH', 'delete': 'DELETE'}
JUDGEMENT = ('/session_identity_key', '/guards', '/identity_writers', '/elevation_writers', '/signout_views',
             '/public_routes', '/registrations_complete', '/session_elevation_keys', '/second_factor_keys')
_ID = re.compile(r'[^A-Za-z0-9_.-]+')
# The declaration fields the drafter reads from the code; one it could not read is left out of the draft. The checker
# checks such a draft (issue #3899): an absent app_roots reads the repository root, and the obligations that read any
# other absent field read not established naming it (grade.ABSENT_NEEDS). A server before #3899 refuses the draft
# (profile_refused, declaration_invalid, keyword required) until the customer adds the field. Issue #3969: a refusal's
# next step always names a left-out READ_REQUIRED field (without app_objects no route is read; identity_writers is
# AUTH-3's premise), and a READ_DEFAULTED one only while the refusal shows the check still requires it
# (unread_refused); a verdict's declaration section on a python/flask draft names, in FIELD_WORDS, every READ_ORDER
# field the draft left out with what its default reads (summary_markdown `defaulted`, DEFAULT_READS).
READ_REQUIRED = ('app_objects', 'identity_writers')
READ_DEFAULTED = ('app_roots', 'session_identity_key', 'guards')
READ_ORDER = ('app_roots', 'app_objects', 'session_identity_key', 'guards', 'identity_writers')   # main's READ_REQUIRED
DEFAULT_READS = {'app_roots': "the repository's top-level Python entries are read as the app roots",
                 'app_objects': 'no app object: no route is read, every obligation reads not established and the '
                                'check reads yellow',
                 'session_identity_key': 'no session identity key: AUTH-3/4/5 not established',
                 'guards': 'no guard: no obligation is decided (each reads not established unless its reading is '
                           'a representation one) and the check reads yellow',
                 'identity_writers': 'no identity writer: AUTH-3 not established'}
# Issue #3118 (the Director, 16 Oct 2026; DD-150, DD-161 Add.6): the declaration is internal, so no line the customer
# reads names one of its fields. Each field of the python-auth declaration schema (python-auth-declaration-v1.schema.json)
# the customer could be asked about, in the customer's own terms; tests/serving/test_customer_words_accept.py reads the
# schema and holds this map to it. BOOKKEEPING names the rest: fields the drafter always writes and never asks about.
FIELD_WORDS = {
    'app_roots': 'where your Flask app is created',
    'app_objects': 'where your Flask app is created',
    'session_identity_key': 'which session value holds the signed-in user',
    'session_state_keys': 'which other session values your app keeps',
    'session_elevation_keys': 'which session values mark raised access',
    'second_factor_keys': 'which session values record a second sign-in step',
    'guards': 'which decorators protect your routes',
    'identity_writers': 'where the signed-in user is set',
    'elevation_writers': 'where a session is given raised access',
    'signout_views': 'where users sign out',
    'libraries': 'which sign-in libraries your app uses',
    'unconfirmed_libraries': 'which libraries Assure drafted as adding no route, session value or pre-view hook, '
                             'until you confirm them',
    'public_routes': 'which routes anyone may open without signing in',
    'registrations_complete': 'whether Assure read every route your app registers',
    'requirements_file': 'where your requirements file is',
    'interpreter_release': 'which Python release your app runs on',
    'instance_config': 'how your app loads its instance configuration',
    'config_surfaces': 'which configuration values you state for your app',   # #5289: stated config facts
    'declared_handoffs': 'which library calls you state hand your app to a library, and what they register',   # #5770
}
BOOKKEEPING = ('schema', 'id', 'language', 'idiom') + tuple(FLAGS)
# Issue #2926: the Action's per-profile intent contract. It lives here, not in serve/profiles/*.json: the profile rows
# refuse unknown keys (serve/profiles.py ROW_KEYS) and the public tree ships no profile row (action/build_dist.py).
# A row names the profile whose run drafts intent, the drafter, and the checkout path the declared profile reads it at
# (action.entry.checkout_declaration reads CHECKOUT_PATH). postgresql-declared-model drafts its own on a connection run
# with no checkout declaration (issue #2435 pg_declare); postgresql-observed-baseline writes its proposal beside the
# verdict (action.entry.write_proposal) and, inside a checkout where `checkout_declaration` finds nothing at either
# path, proposes it at the declared profile's own path (issue #2934, action.entry.observed_draft). That run stats and,
# when present, reads both checkout paths (`reads`, in `checkout_declaration`'s order) only to decide not to propose
# over a committed declaration; its verdict reads neither, so it is not in READS_INTENT. Read by tests only until
# #2249's other parts read it.
INTENT_FLOWS = {
    NEXTJS_PROFILE: {'drafter': 'action.declaration_draft.draft', 'intent_path': CHECKOUT_PATH,
                     'declared_profile': NEXTJS_PROFILE},
    EXPRESS_PROFILE: {'drafter': 'action.declaration_draft.draft', 'intent_path': CHECKOUT_PATH,
                      'declared_profile': EXPRESS_PROFILE},
    PROFILE: {'drafter': 'action.declaration_draft.draft', 'intent_path': CHECKOUT_PATH, 'declared_profile': PROFILE},
    'postgresql-declared-model': {'drafter': 'action.entry.draft_proposal',          # via assure.declare_proposal
                                  'intent_path': CHECKOUT_PATH, 'declared_profile': 'postgresql-declared-model'},
    'postgresql-observed-baseline': {'drafter': 'action.entry.draft_proposal',       # via action.entry.observed_draft
                                     'intent_path': '.assure/postgresql-declared-model.json',   # DECLARED_CHECKOUT_PATH
                                     'declared_profile': 'postgresql-declared-model',
                                     'reads': ('.assure/postgresql-declared-model.json', CHECKOUT_PATH)},
}
NO_DRAFTER = ('http-observed-baseline', 'mysql-declared-model')
READS_INTENT = ('postgresql-declared-model',)      # drafts only on a connection run with no checkout declaration
NO_DRAFTER_NOTE = '`%s` has no intent drafter yet; Assure drafts no declaration for it, so this check reads %s.'
NO_DRAFTER_READS = {'http-observed-baseline': 'only what was observed',
                    'mysql-declared-model': 'the declaration supplied with the run'}   # a declared model
READS_INTENT_NOTE = ('`%s` reads the declaration supplied with the run; Assure drafts one only on its own connection '
                     'run with no PostgreSQL declaration at `' + CHECKOUT_PATH + '` in the checkout (issue #3861: a file '
                     'of another schema there is not one), and proposes it in its own pull request.')


# Issue #4395: a repository with no requirements.md gets a starter one in the same proposal, drafted from the
# declaration: each promise is the free catalogue's own sentence (the checker's REQUIREMENT_PHRASES, held equal by
# test), so the free check decides every line; a promise is drafted only when the declaration shows the app has the
# thing it is about. The bearer-route promise is never drafted: the free check never reads it as holding.
STARTER_PATH = 'requirements.md'
STARTER_PHRASES = (
    ('AUTH-1', 'No route outside the declared public routes is reachable without signing in.'),
    ('AUTH-2', 'Routes that carry a declared role guard are reachable only by that role.'),
    ('AUTH-3', 'The signed-in identity is set only after second-factor verification.'),
    ('AUTH-4', 'Signing out always returns to the signed-out state.'),
    ('AUTH-5', 'Elevated sessions start only from a signed-in admin.'),
)
STARTER_TITLE = '# What this app promises'
# a heading: no reader takes it for a promise, and it holds no promise number
STARTER_INVITE = '## Add your own promises below, one per line.'


def _starter_ids(decl):
    """The catalogue ids a starter drafts for `decl`, in catalogue order."""
    guards = [g for g in decl.get('guards') or () if isinstance(g, dict)]
    if not isinstance(decl.get('session_identity_key'), str) or not guards:
        return []
    out = []
    if any(g.get('requires') != 'actor_role' for g in guards):
        out.append('AUTH-1')
    if any(g.get('requires') == 'actor_role' for g in guards):
        out.append('AUTH-2')
    if decl.get('second_factor_keys'):
        out.append('AUTH-3')
    if decl.get('signout_views'):
        out.append('AUTH-4')
    if decl.get('session_elevation_keys'):
        out.append('AUTH-5')
    return out


def starter_requirements(decl):
    """Issue #4395: the starter requirements.md bytes for a drafted declaration `decl`, or None when it gives no
    promise the free check decides (no sign-in key or no guard read)."""
    if not isinstance(decl, dict):
        return None
    phrases = dict(STARTER_PHRASES)
    ids = _starter_ids(decl)
    if not ids:
        return None
    lines = [STARTER_TITLE, ''] + ['- R%d [auth]: %s' % (n, phrases[oid]) for n, oid in enumerate(ids, 1)]
    return ('\n'.join(lines + ['', STARTER_INVITE]) + '\n').encode('utf-8')


# #4398 r2: the checker's REQUIREMENT_LINE_STRICT, held equal by test; a customer's own line on the proposal branch
# ("one per line") that is not in this form is no promise, and never an error (the next run after a served check)
STARTER_LINE = re.compile(r'^- R([0-9]+)(?: \[([\x20-\x5a\x5c\x5e-\x7e]*)\])?: (.+)$', re.S)
_STARTER_BOUNDARY = frozenset('\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029')


def _starter_hazard(ch):
    """Issue #4430: the checker's requirements._hazard, held equal by test: a line holding one is not understood."""
    o = ord(ch)
    return ch in _STARTER_BOUNDARY or unicodedata.category(ch) == 'Cf' or (ch.isspace() and o > 0x7f) \
        or (o < 0x20 and ch != '\t') or o == 0x7f


def starter_promises(data):
    """The promise sentences of starter bytes `data`, in order: the lines in the strict house form that the checker
    reads as a promise (issue #4430: untagged or tagged `auth`, no character the checker refuses; one trailing CR
    removed, as the checker's lines_of does). Any other line (a customer's own words, another profile's tag,
    non-UTF-8 bytes) is not listed and raises nothing."""
    out = []
    for line in bytes(data).decode('utf-8', 'replace').split('\n'):
        line = line.removesuffix('\r')
        m = STARTER_LINE.match(line)
        if m is None or any(_starter_hazard(ch) for ch in line):
            continue
        if m.group(2) is None or ' '.join(m.group(2).casefold().split()) == 'auth':
            out.append(m.group(3))
    return out


def starter_section(data):
    """Issue #4395: the proposal body's section for the starter requirements.md. Issue #5075: it names the runs that
    check the merged file (`entry.requirements_upload`), not every run. Issue #4429: that sentence ends before the
    list, which has its own lead-in, so the list never reads as the promises those other runs do not check."""
    lines = [_SECTION % STARTER_PATH, '', 'Assure also drafted `%s`, the promises your app makes, from what it read in '
             'your code. Once this pull request is merged, an api-mode run checks them when its `requirements` input '
             'is unset (the default) or names `%s`; a run with `requirements: none` or another file, or in local mode, '
             'does not.' % (STARTER_PATH, STARTER_PATH), '', 'The promises it holds:', '']
    lines += ['- %s' % p for p in starter_promises(data)]
    lines += ['', 'Add your own promises on this branch, one per line. The check evaluates the listed promises.']
    return '\n'.join(lines) + '\n'


def starter_markdown(data):
    """Issue #4395: the job summary's lines for a starter that was not proposed."""
    return ('\nAssure also drafted a starter `%s`. Committed, an api-mode run checks its promises when its '
            '`requirements` input is unset (the default) or names `%s`:\n\n```markdown\n%s```\n'
            % (STARTER_PATH, STARTER_PATH, bytes(data).decode('utf-8')))


_IMPORT = re.compile(rb'(?m)^[ \t]*(?:from|import)[ \t]+(flask|fastapi|django)\b')
FRAMEWORK_STACKS = {b'fastapi': 'python/fastapi', b'django': 'python/django'}   # issue #3376; flask is STACK


# issue #4590: a repository that serves HTTP with the standard library and imports no web framework
_STDLIB_HTTP = {'http.server', 'wsgiref.simple_server'}
_STDLIB_IMPORT = re.compile(rb'(?m)^[ \t]*(?:from|import)[ \t]+(?:http\.server|wsgiref\.simple_server)\b')


#: issue #7460: a file that imports the framework and builds its application object (Django builds none: a URLconf or
#: the WSGI/ASGI entry stands for it)
_BUILT = {b'fastapi': re.compile(rb'\b(?:FastAPI|APIRouter)[ \t]*\('),
          b'flask': re.compile(rb'\b(?:Flask|Blueprint)[ \t]*\('),
          b'django': re.compile(rb'(?m)^[ \t]*urlpatterns\b|\bget_(?:wsgi|asgi)_application[ \t]*\(')}


_STACK_OF = {b'flask': STACK, **FRAMEWORK_STACKS}
STACKS = {k.decode('ascii'): v for k, v in _STACK_OF.items()}   # framework name -> the stack drafted for it

#: issue #7595 (remodel 22774 M1): the calls that build each framework's application or its routes, read from the
#: code by the names the file's imports bind (an alias, a module alias, a subclass), never from its text
_BUILDERS = {'fastapi.FastAPI': 'fastapi', 'fastapi.APIRouter': 'fastapi', 'fastapi.applications.FastAPI': 'fastapi',
             'fastapi.routing.APIRouter': 'fastapi', 'flask.Flask': 'flask', 'flask.Blueprint': 'flask',
             'flask.app.Flask': 'flask', 'flask.blueprints.Blueprint': 'flask',
             'django.core.wsgi.get_wsgi_application': 'django', 'django.core.asgi.get_asgi_application': 'django'}
#: issue #7595: web frameworks Assure has no declaration proposer for; a repository whose only application is one of
#: them is refused naming it, never drafted for a framework it merely imports
_FOREIGN = {'starlette.applications.Starlette': 'starlette', 'starlette.Starlette': 'starlette', 'quart.Quart': 'quart',
            'sanic.Sanic': 'sanic', 'litestar.Litestar': 'litestar', 'aiohttp.web.Application': 'aiohttp',
            'falcon.App': 'falcon', 'falcon.API': 'falcon', 'falcon.asgi.App': 'falcon',
            'tornado.web.Application': 'tornado', 'bottle.Bottle': 'bottle'}


class Reading(NamedTuple):
    """Issue #7574: what `framework_of` read. `stack` is None when the reading decides none; `frameworks` lists the
    web frameworks imported (flask, fastapi, django); `sites` and `foreign` map each framework, Assure's or one it has
    no proposer for, to the files that build its application or routes, in path order."""
    stack: object
    frameworks: list
    sites: dict
    foreign: dict


def _read_file(data):
    """(frameworks imported, frameworks built, foreign frameworks built, imports http.server) for one Python file,
    from its syntax tree; from its text, main's reading, when Python cannot parse it. A line inside a string literal is
    never an import (issue #7459's reading, by construction). Parsing writes no compile warning (issue #7459's
    REFUTATION-r1 LOW 2)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = ast.parse(data)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        seen = set(_IMPORT.findall(data))
        return ({m.decode('ascii') for m in seen}, {m.decode('ascii') for m in seen if _BUILT[m].search(data)}, set(),
                bool(_STDLIB_IMPORT.search(data)))
    names, imported, http = {}, set(), False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                top = a.name.split('.')[0]
                names[a.asname or top] = a.name if a.asname else top
                imported.add(top)
                http = http or a.name in _STDLIB_HTTP
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for a in node.names:
                names[a.asname or a.name] = node.module + '.' + a.name
            imported.add(node.module.split('.')[0])
            http = http or node.module in _STDLIB_HTTP or any(
                node.module + '.' + a.name in _STDLIB_HTTP for a in node.names)

    def qualified(node):
        if isinstance(node, ast.Name):
            return names.get(node.id)
        if isinstance(node, ast.Attribute):
            base = qualified(node.value)
            return base + '.' + node.attr if base else None
        return None

    built, foreign = set(), set()

    def builds(q):
        if q in _BUILDERS:
            built.add(_BUILDERS[q])
        elif q in _FOREIGN:
            foreign.add(_FOREIGN[q])
        return q in _BUILDERS or q in _FOREIGN

    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    while True:   # a subclass builds what its base builds (`class App(FastAPI)`), through subclasses of subclasses
        found = [(c, q) for c in classes for q in map(qualified, c.bases) if q and names.get(c.name) != q and builds(q)]
        if not found:
            break
        for c, q in found:
            names[c.name] = q
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            builds(qualified(node.func))
    if 'django' in imported and any(isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and any(
            isinstance(t, ast.Name) and t.id == 'urlpatterns' for t in getattr(n, 'targets', None) or [n.target])
            for n in tree.body):
        built.add('django')
    return imported & set(STACKS), built, foreign, http


def framework_of(files):
    """Issue #7574: the Reading of the repository's Python files. The stack is:
    - the one web framework imported (flask, fastapi or django), unless the files build an application of a framework
      Assure has no proposer for and none of it (a Starlette app beside `from fastapi import Depends`: None);
    - STDLIB_STACK when none is imported and http.server is (issue #4590);
    - for more than one imported, the one built in strictly the most files (issue #7460's FastAPI-only rule is its
      one-builder case; a Django project carrying a FastAPI or Flask service builds Django in most files);
    - None when that does not decide (a tie, or several imported and none built), or nothing is imported.
    Issue #7595: imports, application constructors and their subclasses are read from the code, with the names its
    imports bind; files in test, vendored and virtual-environment directories, and test modules, are not read."""
    imported, sites, foreign, http = set(), {}, {}, False
    for name, data in sorted((str(n), bytes(d)) for n, d in files.items()
                             if str(n).endswith('.py') and isinstance(d, (bytes, bytearray))):
        if not _the_apps_file(name):
            continue
        i, b, f, h = _read_file(data)
        imported |= i
        http = http or h
        for fw in sorted(b):
            sites.setdefault(fw, []).append(name)
        for fw in sorted(f):
            foreign.setdefault(fw, []).append(name)
    frameworks = sorted(imported)
    if not frameworks:
        return Reading(STDLIB_STACK if http and not foreign else None, frameworks, sites, foreign)
    if not sites:
        return Reading(STACKS[frameworks[0]] if len(frameworks) == 1 and not foreign else None, frameworks, sites,
                       foreign)
    counts = sorted(((len(v), k) for k, v in sites.items()), reverse=True)
    if len(counts) == 1 or counts[0][0] > counts[1][0]:
        return Reading(STACKS[counts[0][1]], frameworks, sites, foreign)
    return Reading(None, frameworks, sites, foreign)


def _files(names):
    return ', '.join(names[:3]) + (' and %d more' % (len(names) - 3) if len(names) > 3 else '')


def mixed_reason(frameworks, sites):
    """Issue #7574: why a repository importing several frameworks names no stack Assure can draft for."""
    built = '; '.join('%s builds an app in %s' % (k, _files(v)) for k, v in sorted(sites.items()))
    return ('the repository\'s Python files import %s and Assure cannot tell which one serves the application%s: '
            'send the stack to draft for (python/flask, python/fastapi or python/django)'
            % (' and '.join(frameworks), ' (%s)' % built if built else ', and none of them builds one'))


def undecided_reason(reading):
    """Issue #7595: why a Reading with no stack and something seen is refused: an application of a framework Assure
    has no proposer for, else `mixed_reason`."""
    if not reading.foreign:
        return mixed_reason(reading.frameworks, reading.sites)
    built = '; '.join('a %s application in %s' % (k, _files(v)) for k, v in sorted(reading.foreign.items()))
    imports = ('; they import %s but build no application with it' % ' and '.join(reading.frameworks)
               if reading.frameworks and not reading.sites else '')
    return ('the repository\'s Python files build %s, and Assure drafts declarations for Flask, FastAPI and Django '
            'only%s. When one of those serves the application, name it: send "stack" (python/flask, python/fastapi or '
            'python/django) to POST /v1/declaration-proposal, or write the declaration (schema '
            'assure.identity.declaration/v1) and commit it at %s' % (built, imports, CHECKOUT_PATH))


def stack_of(files):
    """Issue #3376: the identity stack the repository's Python files import (`framework_of`); STACK (main's reading)
    when that names none, so the callers that read a stack for its pins keep their reading. Issue #4590: STDLIB_STACK
    when they import no web framework and import http.server. Issue #7459: an import line quoted inside a string
    literal is not an import (`_read_file` reads the syntax tree)."""
    stack = framework_of(files).stack
    return STACK if stack is None else stack


def gin_reason(modules):
    """Issue #7474: why the first run of a go/gin repository whose Python files import no web framework drafts no
    declaration; `modules` are the go.mod files that require gin (action/repository_manifest.py `gin_modules`)."""
    return ('this repository is a go/gin application (%s %s github.com/gin-gonic/gin) and its Python files import no '
            'web framework; python-auth-declared-model does not serve go/gin, so Assure drafts no Flask declaration '
            'for it and reads no row from one' % (_files(list(modules)), 'requires' if len(modules) == 1 else 'require'))


def express_reason(packages):
    """Issue #7434: why the first run of a typescript/express repository whose Python files import no web framework
    drafts no declaration; `packages` are the package.json files that depend on express (action/repository_manifest.py
    `express_packages`)."""
    return ('this repository is a typescript/express application (%s %s on express) and its Python files import no '
            'web framework; python-auth-declared-model does not serve typescript/express, so Assure drafts no '
            'Flask declaration for it. Select typescript-express-declared-model to check its Express routes.'
            % (_files(list(packages)), 'depends' if len(packages) == 1 else 'depend'))


def matches_js_profile(value, profile):
    return isinstance(value, dict) and value.get('schema') == EXPRESS_SCHEMA and value.get('stack') == JS_STACKS.get(profile)


def record_inventory(record):
    """Mark a first-run proposal complete only after collecting the full local App Router tree."""
    doc = record['declaration']
    if matches_js_profile(doc, NEXTJS_PROFILE):
        doc['registrations_complete'] = True
        record['sources']['/registrations_complete'] = 'local App Router file inventory'
        record['confirm'] = [p for p in record['confirm'] if p != '/registrations_complete']
    return record


def is_express_declaration(value):
    return isinstance(value, dict) and value.get('schema') == EXPRESS_SCHEMA and value.get('stack') == EXPRESS_STACK


def draft(files, repository_id=None, *, client, library_versions=None, gin_modules=None,
          express_packages=None, profile=PROFILE):
    """The engine's proposal record for the repository's stack (`framework_of`); incomplete fields retain their unread
    sources for review. A Flask repository is sent as on main (no `stack`); one whose files import no web framework
    and build no application is main's Flask reading, sent as stack python/flask (issue #7595: the server refuses a
    stackless body for it), unless `gin_modules` (a callable returning the checkout's go.mod files that require gin,
    or None) names one: issue #7474, that go/gin application is refused bad_input, not sent as python/flask. Likewise
    `express_packages` (a callable returning the checkout's package.json files that depend on express, or None): issue
    #7434, that typescript/express application is refused bad_input. The Action's checkout first run passes both
    (action/entry.py `declaration`). `library_versions`: the derived raw/LIBRARY-VERSIONS.json bytes the collector
    sends (issue #3128), or None. An Express checkout uses the selected profile and submits its sources directly to
    the Express proposer. The proposal record and its confirmation fields are returned unchanged."""
    if profile in JS_STACKS:
        return client.declaration_proposal(files, stack=JS_STACKS[profile])
    reading = framework_of(files)
    if reading.stack == STDLIB_STACK and not stdlib_entries(files):
        raise Refusal('bad_input', STDLIB_REASON)
    if reading.stack is None and (len(reading.frameworks) > 1 or reading.foreign):
        raise Refusal('bad_input', undecided_reason(reading))   # issue #7574: never drafted Flask silently
    if reading.stack is None and gin_modules is not None and (modules := gin_modules()):
        raise Refusal('bad_input', gin_reason(modules))   # issue #7474: no check runs on a guessed Flask draft
    if reading.stack is None and express_packages is not None and (packages := express_packages()):
        raise Refusal('bad_input', express_reason(packages))   # issue #7434: no check runs on a guessed Flask draft
    args = {}
    if reading.stack is None:
        args['stack'] = STACK
    elif reading.stack != STACK:
        args['stack'] = reading.stack
    if library_versions is not None:
        args['library_versions'] = library_versions
    return client.declaration_proposal(files, **args)


def dumps(decl):
    return (json.dumps(decl, indent=2) + '\n').encode('utf-8')


def repository_id(env):
    name = str(env.get('GITHUB_REPOSITORY') or '').rsplit('/', 1)[-1]
    name = _ID.sub('-', name).strip('-.')[:128]
    return name if name and name[0].isalnum() else None


# ---------------------------------------------------------------------------------------------------------- git
def _git(top, env, *args, data=None, extra=None):
    child = {k: env[k] for k in ('PATH', 'HOME', 'SYSTEMROOT') if env.get(k)}
    child.setdefault('PATH', '/usr/bin:/bin')
    child['GIT_TERMINAL_PROMPT'] = '0'
    child.update(extra or {})
    try:
        p = subprocess.run(['git', '-C', str(top), *args], env=child, input=data, capture_output=True,
                           timeout=GIT_TIMEOUT_S, stdin=None if data is not None else subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 else None


def _fetch(top, env, branch):
    """Fetch `branch` from origin into FETCH_HEAD; one commit deep when the checkout is already shallow (as
    actions/checkout leaves it), so a full clone never becomes shallow. True when fetched."""
    shallow = (_git(top, env, 'rev-parse', '--is-shallow-repository') or b'').strip() == b'true'
    args = ['fetch', '--quiet', '--no-tags'] + (['--depth=1'] if shallow else []) + ['origin', 'refs/heads/' + branch]
    return _git(top, env, *args) is not None


def toplevel(path, env):
    out = _git(path, env, 'rev-parse', '--show-toplevel')
    return Path(out.decode('utf-8').strip()) if out else None


def on_base(top, rel, data, env):
    """On a pull request: does the base branch carry `rel` with exactly `data`? None when it cannot be read."""
    base = str(env.get('GITHUB_BASE_REF') or '').strip()
    if not base or not _fetch(top, env, base):
        return None
    shown = _git(top, env, 'show', 'FETCH_HEAD:' + rel)
    return shown == bytes(data)


def base_has(top, rel, env):
    """On a pull request: does the base branch's tree carry `rel`? None when it cannot be read."""
    base = str(env.get('GITHUB_BASE_REF') or '').strip()
    if not base or not _fetch(top, env, base):
        return None
    listed = _git(top, env, 'ls-tree', '--name-only', 'FETCH_HEAD', '--', rel)
    return None if listed is None else bool(listed.strip())


def is_pull_request(env):
    return env.get('GITHUB_EVENT_NAME') in ('pull_request', 'pull_request_target') and bool(env.get('GITHUB_HEAD_REF'))


def _read_at(record, p):
    return record['sources'].get(p) or next((v for k, v in sorted(record['sources'].items())
                                             if k.startswith(p + '/')), 'unread')


def _express_review(record, rel):
    if record.get('stack') != EXPRESS_STACK:
        return []
    lines = []
    if (record.get('declaration') or {}).get('registrations_complete') is False:
        lines += ['', 'The Express route inventory is unconfirmed. Compare the proposed apps and mounted routers '
                      'with every deployed startup entry point. Once all route registrations are included, set '
                      '`registrations_complete` to `true` in `%s`. The checker withholds its route verdict while '
                      'this field is false.' % rel]
    locations = record.get('unread_sources') or []
    if locations:
        lines += ['', 'Check these source locations for additional Express application or router registrations '
                      'before confirming the application list.']
        lines += ['- `%s`' % at for at in locations]
    return lines


# DECLARATION-JUDGE-1 (the meaning reviewer's 136453 item 3): above the fields the core's declaration step found missing
TO_COMPLETE_HEAD = 'Fields to fill in before you send this declaration (Assure did not find them in your code):'


def _to_complete_lines(record):
    """DECLARATION-JUDGE-1: the draft's `to_complete` rows (the core's own refusal of the draft, one per fault), under
    TO_COMPLETE_HEAD; nothing where the record has none, where the draft passed, or where the step was not judged."""
    rows = record.get('to_complete')
    rows = [r for r in rows if isinstance(r, dict) and isinstance(r.get('pointer'), str) and '`' not in r['pointer']
            and isinstance(r.get('text'), str) and r['text']] if isinstance(rows, list) else []
    if not rows:
        return []
    return [TO_COMPLETE_HEAD, ''] + ['- `%s`: %s' % (r['pointer'], r['text']) for r in rows] + ['']


def _section(record, rel, source, lead=None):
    """One file's section of the body; `lead`, when given, replaces its first sentence (issue #2934: an observed
    verdict is not bounded by the draft)."""
    lines = [_SECTION % rel, '', lead or 'Assure drafted `%s` from %s. For this profile, a run with no declaration in the '
             'checkout drafts a fresh one and is bounded by it, and a pull request run from a checkout is bounded as an '
             'unaccepted declaration unless the base branch carries the same declaration bytes.' % (rel, source), '']
    if isinstance(record.get('stack'), str) and (record['stack'] in FRAMEWORK_STACKS.values() or record['stack'] == STDLIB_STACK):
        lines += ['Drafted for the `%s` stack.' % record['stack'], '']     # issue #3376
    lines += _to_complete_lines(record)
    lines += ['Fields to confirm:', '']
    lines += ['- %s (%s)' % (label, _where(at)) for label, at in _confirm_rows(record)]
    declaration, sources = record.get('declaration'), record.get('sources')
    if (record.get('schema') == PROPOSAL_SCHEMA and 'kept' not in record
            and isinstance(declaration, dict) and declaration.get('registrations_complete') is True
            and isinstance(sources, dict) and sources.get('/registrations_complete') == 'unread'
            and '/registrations_complete' in record['confirm']):
        if record.get('stack') == 'python/django':
            location = sources.get('/stack')
            safe_line = r'(?:[A-Za-z0-9_-][\w.-]*/)*[A-Za-z0-9_-][\w.-]*\.py:[1-9][0-9]*'
            if isinstance(location, str) and re.fullmatch(safe_line, location, re.ASCII):
                lines += ['', 'The draft assumes all route registrations are listed. Start at the URL list the drafter used, '
                          '`%s`. Check included URL lists and run-time registrations. If you cannot account for every registration, '
                          'mark the route list incomplete before accepting the draft.' % location]
        elif record.get('stack') == 'python/flask' and 'app_objects' not in declaration:
            lines += ['', 'This draft marks registrations complete without identifying a Flask app object. In the declaration, '
                      'name the startup module and the Flask object or factory it uses. Check its route registrations, and mark '
                      'the route list incomplete if you cannot confirm them before accepting the draft.']
    lines.extend(_express_review(record, rel))
    if record.get('kept'):                          # committed values this run read differently, kept as written
        lines += [''] + list(record['kept'])
    rows = [n for n in record.get('to_confirm') or () if isinstance(n, dict) and isinstance(n.get('note'), str)]
    notes = [n['note'] for n in rows if n.get('method') != CONFIG_ROW]
    if notes:                                       # issue #2567: routes kept out of public_routes, in plain words
        lines += ['', 'To confirm (routes Assure did not draft as public):', ''] + ['- %s' % n for n in notes]
    assumed = [n['note'] for n in rows if n.get('method') == CONFIG_ROW]
    if assumed:                                     # a config value drafted into config_surfaces, in plain words
        lines += ['', 'To confirm (what Assure assumes about your app\'s configuration):', ''] + ['- %s' % n for n in assumed]
    facts = stated_facts_lines(record.get('declaration'))
    if facts:                                       # #5770 (c): the facts the customer stated, which Assure cannot read
        lines += [''] + facts
    return '\n'.join(lines) + '\n'


STATED_FACTS_HEADING = 'Facts you stated (Assure cannot read these from your code):'
STATED_FACTS_SENTENCE = 'Assure takes these as stated by you; a check that rests on one says so.'


def _text(v):
    return isinstance(v, str) and bool(v)


def _handoff_line(h):
    """One line for a declared hand-off, or None when the entry is malformed."""
    if not isinstance(h, dict) or not _text(h.get('call')) or not _text(h.get('library')):
        return None
    head, effect = '- %s %s: ' % (h['call'], h['library']), h.get('effect')
    if effect == 'no_routes':
        return head + 'registers no route'
    routes = effect.get('routes') if isinstance(effect, dict) else None
    if not isinstance(routes, list) or not routes:
        return None
    if not all(isinstance(r, dict) and _text(r.get('method')) and _text(r.get('path')) and _text(r.get('guard'))
               for r in routes):
        return None
    return head + 'registers ' + ', '.join('%s %s (%s)' % (r['method'], r['path'], r['guard']) for r in routes)


def _config_line(c):
    """One line for a stated configuration value, or None when the entry is malformed."""
    if not isinstance(c, dict) or not _text(c.get('key')) or 'value' not in c:
        return None
    try:
        line = '- %s = %s' % (c['key'], json.dumps(c['value']))
    except (TypeError, ValueError):
        return None
    return line + ' (%s)' % c['where'] if _text(c.get('where')) else line


def stated_facts_lines(declaration):
    """#5770 rule (c): the lines that list the facts `declaration` states and Assure cannot read from the code, under
    their own heading, one line each, then one sentence; [] when it states none. Hand-offs come first, then
    configuration values, each in declared order and listed once; a malformed entry is passed over."""
    if not isinstance(declaration, dict):
        return []
    rows = []
    for key, line in (('declared_handoffs', _handoff_line), ('config_surfaces', _config_line)):
        items = declaration.get(key)
        for item in items if isinstance(items, list) else ():
            row = line(item)
            if row and row not in rows:
                rows.append(row)
    return [STATED_FACTS_HEADING, ''] + rows + ['', STATED_FACTS_SENTENCE] if rows else []


def _confirm_rows(record):
    """[(label, [where read])] for the record's fields to confirm. Issue #3118: a python-auth record's fields are
    labelled in the customer's terms (FIELD_WORDS), one row per field however many of its leaves are listed; any other
    profile's record keeps one row per pointer, as written."""
    rows, plain = {}, record.get('stack') == STACK
    for p in record['confirm']:
        top = p.strip('/').split('/')[0]
        label = FIELD_WORDS[top][:1].upper() + FIELD_WORDS[top][1:] if plain and top in FIELD_WORDS else '`%s`' % p
        at = rows.setdefault(label, [])
        if _read_at(record, p) not in at:
            at.append(_read_at(record, p))
    return list(rows.items())


def _where(at):
    """Where one row's leaves were read, in words: 'read at a and b', 'not read from the code', or both."""
    read = [a for a in at if a != 'unread']
    out = 'read at ' + _join(read) if read else ''
    if 'unread' in at:
        out = out + '; partly not read from the code' if out else 'not read from the code'
    return out


def _join(items, conj='and'):
    items = list(items)
    return items[0] if len(items) == 1 else '%s %s %s' % (', '.join(items[:-1]), conj, items[-1])


def plain_words(fields):
    """Issue #3118: the customer's terms for declaration `fields`, each phrase once, in order."""
    out = []
    for f in fields:
        if FIELD_WORDS.get(f, f) not in out:
            out.append(FIELD_WORDS.get(f, f))
    return out


def _kept_sections(body, keep):
    """Issue #2927: the sections of an open proposal's `body` for the files in `keep`, in their order there."""
    parts = re.split(r'(?m)^(?=<!-- assure-draft: )', body if isinstance(body, str) else '')
    return [p.rstrip('\n') + '\n' for p in parts[1:] if (m := re.match(r'<!-- assure-draft: (.+?) -->', p))
            and m.group(1) in keep]


def _named(body):
    """Issue #2927: the files an open proposal's `body` has a section for."""
    return set(re.findall(r'(?m)^<!-- assure-draft: (.+?) -->', body if isinstance(body, str) else ''))


def _carried(top, env, existing, parent, rel, named):
    """Issue #3153 (#2249: the one pull request keeps another profile's draft): {path: blob} of the regular files on
    the proposal branch's tip `existing` that the base tip `parent` does not have, other than `rel`, and that the open
    proposal's body has a section for (`named`, #2927; issue #5547: a companion at the repository root as well as a
    draft under `.assure/`): a file it does not name has no fields to confirm and is left behind, as the rebuild from
    the base tip leaves it."""
    listed = (_git(top, env, 'ls-tree', '-r', '-z', '--full-tree', existing) or b'').decode('utf-8', 'replace')
    out = {}
    for line in listed.split('\0'):                 # REFUTATION-r1 LOW-1: -z, so a path git would quote is read as is
        meta, _, path = line.partition('\t')
        parts = meta.split()
        if len(parts) == 3 and parts[:2] == ['100644', 'blob'] and path != rel and path in named \
                and _git(top, env, 'cat-file', '-e', '%s:%s' % (parent, path)) is None:
            out[path] = parts[2]
    return out


def _parent(top, env, commit):
    """The first parent written in `commit`'s own object, or None. Read from the object, not as `commit^`: a commit
    fetched one deep (the shallow checkout actions/checkout leaves) is a shallow boundary, and git resolves no `^` for
    it (issue #2927, REFUTATION-r1 HIGH-1)."""
    raw = (_git(top, env, 'cat-file', 'commit', commit) or b'').decode('utf-8', 'replace').split('\n\n', 1)[0]
    return next((line[7:].strip() for line in raw.split('\n') if line.startswith('parent ')), None)


def _ours(top, env, commit):
    """PROPOSAL-EDIT-KEPT-1: is `commit` one of Assure's own, its author and its committer both BOT (the identity
    `propose` writes on every commit it makes)? Read from the object itself, so a one-deep fetch reads it too. It reads
    the branch tip alone (FETCH_HEAD^{commit}): a later commit by github-actions[bot] (another workflow) on top of a
    customer's commit hides it, and the run rebuilds over both."""
    raw = (_git(top, env, 'cat-file', 'commit', commit) or b'').decode('utf-8', 'replace').split('\n\n', 1)[0]
    who = [re.match(r'(?:author|committer) (.*) <([^>]*)> ', line) for line in raw.split('\n')]
    return [(m.group(1), m.group(2)) for m in who if m] == [BOT, BOT]


def _companion_section(path, rel):
    """Issue #5547: the short section of a file committed with the draft at `rel`, so `_named` names it."""
    return '%s\n\n`%s` is committed with `%s`; edit it on this branch.\n' % (_SECTION % path, path, rel)


def pull_request_body(record, rel, source='this repository', kept=(), lead=None, starter=None, companions=()):
    """The proposal pull request's body: what it is, how to accept it, and one section per proposed file naming each
    field to confirm and where it was read, and that its run may wait on Approve and run (issue #3175). `source` names
    what the draft at `rel` was read from (issue #2435: the collected catalog snapshot); `kept` holds the sections of
    the other files already on the branch (issue #2927); `lead` replaces the first sentence of `rel`'s section (issue
    #2934). Issue #4395: `starter`, the starter requirements.md bytes this proposal carries, adds its section after
    `rel`'s. Issue #5547: `companions` names the files committed with `rel`, each given a short section after those."""
    paths = [rel] + ([] if starter is None else [STARTER_PATH]) + sorted(companions)
    what = paths[0] if len(paths) == 1 else '%s and %s' % (', '.join(paths[:-1]), paths[-1])
    head = ('Read each draft and edit any field that is wrong, on this branch. %s %s This run is proposing %s; merging '
            'the pull request commits %s.\n' % (EDITS_KEPT, NEVER_COMMITS, what, 'it' if len(paths) == 1 else 'them'))
    tail = ([] if starter is None else [starter_section(starter)]) + [_companion_section(p, rel)
                                                                    for p in sorted(companions)]
    return '\n'.join([head, APPROVE_AND_RUN + '\n'] + list(kept) + [_section(record, rel, source, lead)] + tail)


# PROPOSAL-EDIT-KEPT-1: a commit on the branch that Assure did not make is the customer's edit; it is never pushed over
EDITS_KEPT = ('Your edits are kept while this pull request is open: if the latest commit on this branch was not made '
              'by Assure (github-actions[bot]), later runs leave this branch and pull request unchanged and put any '
              'newer draft in the job summary only (compare before merging; closing this pull request lets the next '
              'run rebuild the branch and replace unmerged draft edits).')
EDIT_KEPT = ('latest commit %s on %s was not made by Assure, so pull request #%d and its branch stay unchanged; compare '
             "this run's draft before merging, or close it to let the next run replace draft edits")
PUSH_REFUSED = 'the push to'      # issue #2934: the observed profile reads a refused push as `contents: read`
NO_CHECKOUT = 'not proposed: this job has no checkout; add actions/checkout before the Assure step'   # #7373
# issue #7371: a 403 from POST /pulls once the branch is on origin; `contents: write` is never the cause named there
_KEPT = 'the pull request could not be opened (HTTP 403); the branch %s is on origin and was kept' % PROPOSAL_BRANCH
_SETTING = "'Allow GitHub Actions to create and approve pull requests'"
SETTING_REFUSED = '%s; turn on the repository (or organisation) setting %s, then re-run the job' % (_KEPT, _SETTING)
RATE_LIMITED = '%s; GitHub answered with a rate limit, so re-run the job later' % _KEPT
TOKEN_REFUSED = ('%s; give the job `pull-requests: write` under `permissions:`, or turn on the repository setting %s'
                 % (_KEPT, _SETTING))


def _refused_reason(doc):
    """Issue #7371: the one remaining cause GitHub's 403 reply names (any reply, malformed ones included)."""
    message = doc.get('message') if isinstance(doc, dict) else None
    message = message.lower() if isinstance(message, str) else ''
    if 'not permitted to create or approve pull requests' in message:
        return SETTING_REFUSED
    return RATE_LIMITED if 'rate limit' in message else TOKEN_REFUSED


def _missing(why):
    return Refusal('bad_input', '%s; %s' % (why, PERMISSIONS_SENTENCE))


def proposal_base(env, github, repo):
    """The branch a proposal targets: the pull request's base, else the repository's default branch. Raises Refusal
    when the repository cannot be read."""
    if is_pull_request(env) and str(env.get('GITHUB_HEAD_REF') or '').strip():
        return str(env.get('GITHUB_BASE_REF') or '').strip()
    status, doc = github.call('GET', '/repos/%s' % repo)
    base = doc.get('default_branch') if status == 200 and isinstance(doc, dict) else None
    if not isinstance(base, str) or not base:
        raise _missing('the repository could not be read (HTTP %d)' % status)
    return base


def propose(top, rel, data, record, env, scratch, github, title=TITLE, source='this repository', lead=None,
            starter=None, companions=None):
    """Propose `data` at `rel` (and, issue #5547, each file of `companions`, {path: bytes}, committed with it and given
    its own section in the body) in a pull request of Assure's own: one commit on the base branch's tip, pushed only to
    PROPOSAL_BRANCH, and a pull request from it into the base branch (the pull request's base, else the repository's
    default branch), or, when one is open already, that pull request's branch pushed and its body updated. No branch
    the customer works on is ever written. Returns {branch, commit, number, url, created}; raises Refusal naming the
    reason (the permission lines when the token, the push or the pull request is refused) and, but on a 403 from POST
    /pulls, leaves no proposal branch it created behind. Issue #7371: that 403 keeps the branch and raises the one
    remaining cause GitHub's reply names, with `compare` (compare_link) in its detail. `github` is action.client.GitHub,
    or None when no workflow token reached the Action.
    Issue #4395: `starter` (bytes) is also written at STARTER_PATH in the same commit when the base branch's tip has no
    file there; when the proposal branch already carries that file, its bytes are kept (the customer's edits on the
    branch); the result's `starter` says whether the proposal carries it. Issue #5547: a companion at `rel`, or at
    STARTER_PATH when `starter` is passed, is not committed (the draft and the starter own those paths).
    PROPOSAL-EDIT-KEPT-1: while its pull request is open, a branch whose tip Assure did not make (`_ours`) is the
    customer's edit: nothing is pushed or patched, and the Refusal (EDIT_KEPT) is the run's one notice; the caller shows
    this run's draft in the job summary as it does for any draft it did not propose."""
    if github is None:
        raise _missing('no workflow token reached the Action')
    companions = {path: bytes(b) for path, b in (companions or {}).items()
                  if path != rel and (starter is None or path != STARTER_PATH)}
    for path in companions:                          # REFUTATION-r1 LOW-2: a path its section marker cannot name
        if not isinstance(path, str) or _named(_SECTION % path) != {path}:
            raise Refusal('bad_input', 'the companion path %r cannot be named in the pull request body' % (path,))
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        raise Refusal('bad_input', 'GITHUB_REPOSITORY is not owner/name')
    owner = repo.split('/', 1)[0]
    head_ref = str(env.get('GITHUB_HEAD_REF') or '').strip() if is_pull_request(env) else ''
    base = proposal_base(env, github, repo)
    branch = PROPOSAL_BRANCH
    if not base or branch in (base, head_ref):           # never the customer's branch, whatever the event names
        raise Refusal('bad_input', 'the proposal branch %s is the base or head branch' % branch)
    status, pulls = github.call('GET', '/repos/%s/pulls?state=open&head=%s' % (repo, quote('%s:%s' % (owner, branch))))
    if status != 200 or not isinstance(pulls, list):
        raise _missing('the open pull requests could not be read (HTTP %d)' % status)
    open_pr = next((p for p in pulls if isinstance(p, dict) and isinstance(p.get('number'), int)), None)
    if open_pr is not None and (open_pr.get('base') or {}).get('ref') != base:
        raise Refusal('bad_input', 'the open proposal pull request #%d targets %s, not %s; merge or close it first'
                      % (open_pr['number'], (open_pr.get('base') or {}).get('ref'), base))

    if not _fetch(top, env, base):
        raise Refusal('api_error', 'the base branch %s could not be fetched' % base)
    parent = (_git(top, env, 'rev-parse', '--verify', 'FETCH_HEAD^{commit}') or b'').decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40,64}', parent):
        raise Refusal('api_error', 'the base branch tip could not be read')
    if starter is not None and _git(top, env, 'cat-file', '-e', '%s:%s' % (parent, STARTER_PATH)) is not None:
        starter = None                               # issue #4395: the base branch has one; propose nothing for it
    mine = ({rel} if starter is None else {rel, STARTER_PATH}) | set(companions)     # issue #5547: and the companions
    existing = None
    if _fetch(top, env, branch):
        existing = (_git(top, env, 'rev-parse', '--verify', 'FETCH_HEAD^{commit}') or b'').decode().strip() or None
    if existing and open_pr is not None and not _ours(top, env, existing):     # PROPOSAL-EDIT-KEPT-1: never pushed over
        raise Refusal('bad_input', EDIT_KEPT % (existing[:12], branch, open_pr['number']))
    # issue #2927: the branch carries every profile's draft; one still on the current base tip is the seed, so a second
    # drafter adds its file and keeps the first (a branch on an older base tip restarts from the base tip, and so does
    # one carrying a file its open pull request's body does not name, as a #2435 proposal from before #2927 does)
    seed, on_branch = parent, set()
    if existing and _parent(top, env, existing) == parent:
        on_branch = set((_git(top, env, 'diff', '--name-only', '-z', parent, existing) or b'')
                        .decode('utf-8', 'replace').split('\0')) - {''}      # REFUTATION-r1 LOW-1: unquoted paths
        if on_branch - mine <= _named(open_pr.get('body') if open_pr else None):
            seed = existing
    named = _named(open_pr.get('body') if open_pr else None) - set(companions)   # issue #5547: not only `.assure/`
    carry = _carried(top, env, existing, parent, rel, named) if existing and seed != existing and named else {}
    files = [(rel, (_git(top, env, 'hash-object', '-w', '--stdin', data=bytes(data)) or b'').decode().strip())]
    if starter is not None:                          # issue #4395: the branch's own requirements.md is kept
        kept_starter = _git(top, env, 'cat-file', 'blob', '%s:%s' % (existing, STARTER_PATH)) if existing else None
        starter = kept_starter if kept_starter is not None else bytes(starter)
        carry.pop(STARTER_PATH, None)
        files.append((STARTER_PATH, (_git(top, env, 'hash-object', '-w', '--stdin', data=starter) or b'')
                      .decode().strip()))
    files += [(path, (_git(top, env, 'hash-object', '-w', '--stdin', data=b) or b'').decode().strip())
              for path, b in sorted(companions.items())]       # issue #5547: committed with the draft
    blob = all(b for _p, b in files)
    index = {'GIT_INDEX_FILE': str(Path(scratch) / 'assure-proposal.index')}
    tree = None
    if blob and _git(top, env, 'read-tree', seed, extra=index) is not None and all(
            _git(top, env, 'update-index', '--add', '--cacheinfo', '100644,%s,%s' % (b, path), extra=index) is not None
            for path, b in [*sorted(carry.items()), *files]):
        tree = (_git(top, env, 'write-tree', extra=index) or b'').decode().strip()
    if not tree:
        raise Refusal('api_error', 'the proposal commit could not be built')
    kept = ()
    if open_pr is not None and seed == existing:    # the other files' sections, while their files stay on the branch
        kept = _kept_sections(open_pr.get('body'), on_branch - mine)
    elif open_pr is not None and carry:             # issue #3153: and those of the drafts carried to the new tip
        kept = _kept_sections(open_pr.get('body'), set(carry))
    body = pull_request_body(record, rel, source, kept, lead, starter, companions)
    commit = existing
    same = existing and seed == existing and (_git(top, env, 'rev-parse', existing + '^{tree}') or b'').decode().strip() \
        == tree
    if not same:                                    # a new or changed draft: one commit on the base tip
        who = {'GIT_AUTHOR_NAME': BOT[0], 'GIT_AUTHOR_EMAIL': BOT[1], 'GIT_COMMITTER_NAME': BOT[0],
               'GIT_COMMITTER_EMAIL': BOT[1]}
        commit = (_git(top, env, 'commit-tree', tree, '-p', parent, '-F', '-',
                       data=('%s\n\n%s' % (title, body)).encode(), extra=who) or b'').decode().strip()
        # the force is on Assure's own branch only: `branch` is never the base or the head (checked above)
        if not commit or _git(top, env, 'push', '--quiet', 'origin',
                              '+%s:refs/heads/%s' % (commit, branch)) is None:
            raise _missing(PUSH_REFUSED + ' %s was refused' % branch)
    if open_pr is not None:
        status, doc = github.call('PATCH', '/repos/%s/pulls/%d' % (repo, open_pr['number']),
                                  {'title': title, 'body': body})
        doc = doc if status == 200 and isinstance(doc, dict) else open_pr
        return {'branch': branch, 'commit': commit, 'number': open_pr['number'], 'url': str(doc.get('html_url') or ''),
                'created': False, 'starter': starter is not None}
    status, doc = github.call('POST', '/repos/%s/pulls' % repo,
                              {'title': title, 'head': branch, 'base': base, 'body': body})
    if status == 403:                               # issue #7371: the branch stays for the customer to open by hand
        raise Refusal('bad_input', _refused_reason(doc), compare=compare_link(env, base, branch))
    if status != 201 or not isinstance(doc, dict) or not isinstance(doc.get('number'), int):
        if existing is None:                        # leave no branch of ours without its pull request
            _git(top, env, 'push', '--quiet', 'origin', ':refs/heads/%s' % branch)
        raise _missing('the pull request could not be opened (HTTP %d)' % status)
    return {'branch': branch, 'commit': commit, 'number': doc['number'], 'url': str(doc.get('html_url') or ''),
            'created': True, 'starter': starter is not None}


COMMIT_URL_MAX = 8000   # issue #2249: past this a prefilled new-file link is too long for a browser; the draft stays below


def commit_link(env, branch, rel, data):
    """Issue #2249: GitHub's prefilled new-file URL committing `data` at `rel` on `branch` (the one-click fallback when
    the proposal pull request is refused), or None when the repository or branch is unknown or the URL is too long."""
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    server = str(env.get('GITHUB_SERVER_URL') or '').strip().rstrip('/') or 'https://github.com'
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or not branch or \
            not re.fullmatch(r'https://[^\s/?#]+', server):
        return None
    url = '%s/%s/new/%s?filename=%s&value=%s' % (server, repo, quote(branch, safe='/'), quote(rel, safe='/'),
                                                 quote(bytes(data), safe=''))
    return url if len(url) <= COMMIT_URL_MAX else None


def compare_link(env, base, branch):
    """Issue #7371: GitHub's compare page opening a pull request from `branch` into `base` (the way left when POST
    /pulls is refused with the branch kept), or None when the repository, a branch or the server is not valid, as
    commit_link."""
    repo = str(env.get('GITHUB_REPOSITORY') or '').strip()
    server = str(env.get('GITHUB_SERVER_URL') or '').strip().rstrip('/') or 'https://github.com'
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) or not base or not branch or \
            not re.fullmatch(r'https://[^\s/?#]+', server):
        return None
    return '%s/%s/compare/%s...%s?expand=1' % (server, repo, quote(base, safe='/'), quote(branch, safe='/'))


def compare_markdown(url):
    """Issue #7371: the summary's line for the compare link."""
    return '[Open the pull request](%s)' % url


def commit_markdown(env, branch, rel, data):
    """Issue #2249: the summary's 'Commit this draft' line for a refused proposal; with no link, the path to commit."""
    url = commit_link(env, branch, rel, data)
    if url is None:
        return '\nTo accept the draft, commit the file below at `%s`.\n' % rel
    return '\n[Commit this draft](%s) at `%s` (GitHub opens its commit form with the file filled in).\n' % (url, rel)


def summary_markdown(record, rel, proposed, source='the repository', defaulted=(), *, checked=True):
    """The job summary's section for an unaccepted draft: what it is, where it was proposed, the fields to confirm,
    and (issue #3969) each READ_ORDER field in `defaulted` the draft left to its default, in the customer's words
    (FIELD_WORDS; issue #3118), with what it reads."""
    opening = 'This check ran on a declaration drafted from' if checked else 'Assure drafted a declaration from'
    out = ['', '### Declaration: %s' % BOUNDED, '',
           '%s %s (`%s`). %s' % (opening, source, rel, proposed), '',
           '| Field to confirm | Read at |', '| --- | --- |']
    for label, at in _confirm_rows(record):
        out.append('| %s | %s |' % (label, ', '.join(at) if record.get('stack') != STACK else
                                    ', '.join('not read from the code' if a == 'unread' else a for a in at)))
    out.extend(_express_review(record, rel))
    rows = [f for f in READ_ORDER if f in defaulted]
    if rows:
        out += ['', 'Assure could not find these in the code; the check read each at its default. Add one to `%s` '
                'to replace its default.' % rel, '', '| Field left to its default | The default reads |',
                '| --- | --- |']
        out += ['| %s | %s |' % (FIELD_WORDS[f], DEFAULT_READS[f]) for f in rows]
    return '\n'.join(out) + '\n'


def unread_required(data):
    """The required fields (READ_REQUIRED, in that order) a draft's bytes `data` leave out: the drafter did not read
    them from the code. () when `data` is not a JSON object."""
    try:
        decl = json.loads(bytes(data))
    except (TypeError, ValueError):
        return ()
    return tuple(f for f in READ_REQUIRED if f not in decl) if isinstance(decl, dict) else ()


def unread_defaulted(data):
    """Issue #3969: the defaulted fields (READ_DEFAULTED, in that order) a draft's bytes `data` leave out; () when
    `data` is not a JSON object."""
    try:
        decl = json.loads(bytes(data))
    except (TypeError, ValueError):
        return ()
    return tuple(f for f in READ_DEFAULTED if f not in decl) if isinstance(decl, dict) else ()


def unread_refused(data, detail):
    """Issue #3969: the fields a check refused on the draft `data` (declaration_invalid; the refusal's `detail`: its
    first `pointer` and `keyword`, and its `faults` list of {pointer, keyword}) is to name in its next step, in
    READ_ORDER: each of `unread_required(data)`, and each of `unread_defaulted(data)` whose own pointer the refusal
    names with keyword required (a check that still requires it). An unrelated fault never names a defaulted field."""
    required = unread_required(data)
    faults = detail.get('faults') if isinstance(detail.get('faults'), list) else []
    named = {r.get('pointer') for r in [detail] + faults if isinstance(r, dict) and r.get('keyword') == 'required'}
    keep = set(required) | {f for f in unread_defaulted(data) if '/' + f in named}
    return tuple(f for f in READ_ORDER if f in keep)


def next_step(unread, rel, proposed=True, number=None):
    """The one plain next step for a check refused on a partial draft: what Assure could not find in the code, in the
    customer's terms (issue #3118: never a declaration field's name), where to add it (`proposed`: Assure's pull request
    `number`, to review and merge; else the draft in full in the job summary), and that no rule was checked yet. An
    empty `unread` (issue #3969: the refusal names no field the draft left out) asks to correct what Assure read."""
    if unread:
        what, fix, at = ('No rule was decided yet: in the code, Assure could not find %s.' % _join(plain_words(unread)),
                         'add what it could not find', 'to')
    else:       # issue #3969 (REFUTATION-r5 MEDIUM-2): the refusal names no field the draft left out
        what, fix, at = ('No rule was decided yet: the check could not use a value Assure read from the code.',
                         'correct what it read', 'in')
    if not proposed:
        return ('%s Assure could not open its pull request, so the draft is in full in the job summary; %s %s `%s`, '
                'then run again.' % (what, fix, at, rel))
    where = 'pull request #%d' % number if isinstance(number, int) else 'its pull request'
    return '%s Assure proposed what it could read in %s (`%s`); %s, then merge it.' % (what, where, rel, fix)


def intent_markdown(profile, drafted=False):
    """Issue #2926: the job summary's intent section for a profile in NO_DRAFTER or READS_INTENT (fixed words, no
    customer text); '' for any other profile, and for a READS_INTENT run whose summary has a declaration section
    (`drafted`: the run is bounded by a draft, drafted this run or not yet on the base branch, and that section says
    so)."""
    if profile in NO_DRAFTER:
        line = NO_DRAFTER_NOTE % (profile, NO_DRAFTER_READS[profile])
    elif profile in READS_INTENT and not drafted:
        line = READS_INTENT_NOTE % profile
    else:
        return ''
    return '\n### Intent\n\n%s\n' % line

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.


def pro_scope_draft(graph):
    """Project a resolved graph onto a reviewable proposal. This never accepts a declaration."""
    paths = graph['routes']
    guards = {}
    for entry, record in sorted(paths.items()):
        for step in record['chain']:
            if step['kind'] not in ('login', 'role', 'revoked', 'tenant'):
                continue
            key = (step['kind'], step['path'], step['line'], step['symbol'], step['value'])
            guards.setdefault(key, dict(step, entries=[]))['entries'].append(entry)
    return {
        'schema': 'assure.pro.scope-proposal/v1',
        'stack': graph['stack'], 'app_roots': list(graph['app_roots']),
        'routes': {entry: {k: r[k] for k in ('path', 'line', 'symbol', 'gaps')}
                   for entry, r in sorted(paths.items())},
        'guards': [guards[key] for key in sorted(guards)],
        'middleware': list(graph['middleware']), 'gaps': list(graph['gaps']),
        'confirm': ['/app_roots', '/routes', '/guards', '/middleware', '/registrations_complete'],
        'accepted': False, 'registrations_complete': False,
    }
