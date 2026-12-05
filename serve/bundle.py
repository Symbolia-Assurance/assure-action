"""Bounded customer input (DESIGN-001 section 6). Customer bytes are data: parsed with bounds checked before any object
is built, named only by allow-listed relative paths, and written by this module under the server's scratch directory.

- `parse_json` decodes strict UTF-8, refuses a nesting depth above the cap by scanning the text before the parser runs,
  refuses duplicate keys, NaN/Infinity and a number that overflows to infinity (such as 1e999).
- `from_directory` reads an artefacts directory: raw/ and, as the collector lays it out, COLLECTION-SIDECAR.json and
  TIMING.json beside raw/ (submitted under raw/; a differing copy inside raw/ is `bad_input`). The collector's
  REDACTION-MANIFEST.json, beside raw/ or inside it, is read into `Collected.records` for the runner's own check
  (serve/faithful.py `check_binding`) and is never part of the upload; a differing copy in both places is `bad_input`.
- `check_name` admits a name only when it equals a profile path or fully matches a profile pattern, after refusing,
  before any filesystem call, absolute paths, `..`/`.`/empty segments, backslashes, NUL and control characters.
- `check_files` is the one name, cap and required-file check (the API runs it before admission); a name that is also a
  directory on the path of another name is `bad_input`.
- `materialise` checks every name, cap and required file first (`check_files`), then writes with O_CREAT|O_EXCL|O_NOFOLLOW (0600)
  under directories opened with O_NOFOLLOW (0700), so a planted link is never followed.
- `canonical_json` and `dumps` are the canonical encoder (sorted keys, no spaces, UTF-8, finite standard JSON only): the
  same bytes as the engine's own canonical encoder (a test asserts it), defined here so this module imports no engine
  byte.
- `request_body` is the upload `{profile, files: {name: base64}[, scope][, scope_binding][, accepted_scope_ref]}` the
  Action sends; a field left unset is not sent, so a PostgreSQL body is byte for byte what it was. `from_request(...,
  with_scope=True)` (the API) also returns those three fields when present (serve-006 gap 1); the profile row checks
  them (`serve.profiles.bind_request`).
- serve-019 (coordination 2136): the body may also carry `requirements` (requirements.md as text: at most 65536 bytes,
  256 lines, 8192 bytes per line), `repository` (owner/name) and `commit` (40 lower-case hex), the two together or
  neither, and `provenance` (caller or runner) only with them (`upload_fields`). They are metadata beside the files,
  never a raw/ file; `request_body` sends each only when it is set.
- `context/` under the work directory is the server's own (serve-006 gap 2: the trusted scope context): `check_name`
  refuses a customer name under it, whatever a profile pattern matches, in any case and in compatibility forms such as
  fullwidth letters (a case-insensitive filesystem would otherwise put it there).

This module imports the standard library and `serve.outcomes` only. It holds no checker, model or engine logic, so the
public Action tree ships it: the runner applies the same bounds the server applies again.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import math
import os
import stat
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .outcomes import (RETIRED_PLAN_NAMES, REQUIREMENTS_LABEL, Refusal, file_pointer, json_pointer, malformation,
                       pro_credit_on_sale)

MAX_NAME = 200
# Files the frozen collector writes beside raw/ (its own layout) that the checker contract names under raw/.
BESIDE_RAW = ('COLLECTION-SIDECAR.json', 'TIMING.json')
# Records the frozen collector writes beside raw/ that the runner reads and never uploads (Collected.records).
RUNNER_ONLY = ('REDACTION-MANIFEST.json',)
# The work directory's serving-owned top-level directory: the trusted scope context (serve-006 gap 2). Never a customer's.
SERVING_DIR = 'context'
# The optional request fields of the selected scope (serve-006 gap 1), each with the malformation kind a null value reads.
SCOPE_FIELDS = (('scope', 'scope_missing'), ('scope_binding', 'scope_binding'), ('accepted_scope_ref', 'scope_ref'))
# serve-019 (coordination 2136): the requirements upload fields, metadata beside the files and never a raw/ file. The
# bounds are serve.requirements' own (a test holds them equal); this module never imports the matcher.
# Issue #2252: `compile_requirements` (a boolean, only with `requirements`) false keeps the lines from Claude Haiku.
# Issue #2651 (layer 1 follow-up): `requirement_goals` (only with `requirements`) is the goal map of the typed rows the
# text holds (serve.proof_tree `goal_map`): each goal's sentence, its requirements.md line and its children's ids and
# plain sentences, each child a typed row of the text. Kept with the check for its proof tree, never matched.
# Issue #3850: `release_tag` (only with `repository` and `commit`) is the release tag the Action ran on (a published
# GitHub release or a pushed tag); with the account's remodel-on-release setting on it starts the remodel on this check.
REQUIREMENT_FIELDS = ('requirements', 'repository', 'commit', 'provenance', 'compile_requirements', 'requirement_goals',
                      'release_tag')
RELEASE_TAG_MAX = 255
MAX_GOALS = 64
MAX_GOAL_ROWS = 32


def _goal_id(value):
    """Whether `value` is a goal id: G and 1 to 6 digits, the first not 0."""
    d = value[1:] if isinstance(value, str) and value.startswith('G') else ''
    return 0 < len(d) <= 6 and d.isascii() and d.isdigit() and d[0] != '0'


# issue #2126: the top-level keys from_request reads with `with_scope`, in the order its body-shape refusal names them;
# the lint names the first 16 other keys a body holds as unknown_field findings and counts the rest (lint.py).
# HOLDS-SUPPLY-001 piece 2 (serving 8403/8452): `probe: true` asks for a bounded variant probe beside the verdict
PROBE_FIELDS = ('probe',)
BODY_FIELDS = ('profile', 'files') + tuple(k for k, _ in SCOPE_FIELDS) + REQUIREMENT_FIELDS + PROBE_FIELDS
MAX_REQUIREMENTS_BYTES = 65536
MAX_REQUIREMENTS_LINES = 256
MAX_REQUIREMENT_LINE_BYTES = 8192
PROVENANCES = ('caller', 'runner')
_NAME_CHARS = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-')


def repository_ok(value):
    """True for `owner/name`: one slash, each side 1 to 100 of A-Z, a-z, 0-9, `_`, `.` and `-` (no `re`: the public
    tree pins this module's imports)."""
    if not isinstance(value, str) or value.count('/') != 1:
        return False
    owner, name = value.split('/')
    return all(0 < len(part) <= 100 and set(part) <= _NAME_CHARS for part in (owner, name)) and owner[0] not in '.-'


def commit_ok(value):
    """True for 40 lower-case hex digits."""
    return isinstance(value, str) and len(value) == 40 and set(value) <= set('0123456789abcdef')


@dataclass(frozen=True)
class Limits:
    body_bytes: int = 64 * 2 ** 20
    file_bytes: int = 4 * 2 ** 20
    files: int = 2048
    json_depth: int = 32


LIMITS = Limits()


def rule_cap(rule, limits):
    """The bytes one file a profile input rule admits: its own max_bytes within the bundle's file_bytes, or file_bytes
    alone for a rule with no max_bytes (PROCESS-BOUNDS-1, ADDENDUM-1 item 10 B: a source file has no bound of its own)."""
    return limits.file_bytes if rule.max_bytes is None else min(rule.max_bytes, limits.file_bytes)

# Per-plan input limits (the Director, 19 Oct 2026): the request body a plan reads, measured as `body_bytes` is (the
# encoded request, from Content-Length), applied after the key is verified on the file-carrying routes. LIMITS.body_bytes
# stays the wire ceiling every request meets first. An unknown tier reads as free.
MIB = 2 ** 20
PLAN_INPUT_BYTES = {'free': 6 * MIB, 'usd_20': 24 * MIB, 'usd_200': 64 * MIB, 'usage': 64 * MIB, 'enterprise': 64 * MIB,
                    'internal': 64 * MIB, 'pro': 64 * MIB}     # PRO-TIER-1: Pro as the pages promise it (DATA.md)
PLAN_NAMES = {'free': 'Free', 'usd_200': 'paid', 'enterprise': 'Enterprise', 'internal': 'internal', 'pro': 'Pro',
              **RETIRED_PLAN_NAMES}
# BILL-STRINGS-1 (option A): the step past a plan's input limit names Pro only while Pro is on sale (serve.outcomes
# PRO_CREDIT_ON_SALE, read at each call by `plan_next`, as every other surface reads it); while it is off, and for every
# other plan below PLAN_TOP, the step names Enterprise. No retired monthly row is ever the next step. This module's
# import set is pinned for the Action bundle (tests/serving/test_action_build_dist.py), so the switch is read through
# a function of .outcomes, never through a new import.
PLAN_NEXT_ON_SALE = {'free': 'pro', 'usd_20': 'pro'}      # PRO-TIER-1: prepaid Pro (its sentence reads as before)
PLAN_TOP = frozenset({'enterprise', 'internal'})
APP_ROOTS_STEP = "set app_roots in %s to send only your app's files"     # the caller names the declaration file


def plan_input_bytes(tier):
    """The request body `tier` reads, in bytes."""
    return PLAN_INPUT_BYTES.get(tier, PLAN_INPUT_BYTES['free'])


def plan_next(tier):
    """The plan on sale that reads more than `tier`, or None."""
    return PLAN_NEXT_ON_SALE.get(tier) if pro_credit_on_sale() else None


def plan_sentence(tier, declaration):
    """The plan, its limit and the next step: app_roots in `declaration` (the checkout path of the declaration file),
    then the plan that reads more (Enterprise past Pro)."""
    tier = tier if tier in PLAN_INPUT_BYTES else 'free'
    s = 'your %s plan reads up to %d MiB: %s' % (PLAN_NAMES[tier], plan_input_bytes(tier) // MIB,
                                                 APP_ROOTS_STEP % declaration)
    nxt = plan_next(tier)
    if nxt is not None:
        return s + ', or %s reads up to %d MiB' % (PLAN_NAMES[nxt], plan_input_bytes(nxt) // MIB)
    if tier not in PLAN_TOP:
        return s + ', or, beyond %d MiB, talk to us about Enterprise' % (plan_input_bytes(tier) // MIB)
    return s


@dataclass
class Collected:
    """What `from_directory` found: allow-listed files by name, and the names it ignored (an unlisted name, or an
    optional input over its cap as `<name>: over <cap> bytes (optional input)`, issue #295). `withheld` holds the counts
    of the Action's withholding pass (action/withhold.py) once it has run, else None. `records` holds the collector's
    runner-only records by base name (RUNNER_ONLY: REDACTION-MANIFEST.json), read for the runner's checks and never
    uploaded."""
    files: dict = field(default_factory=dict)
    ignored: list = field(default_factory=list)
    withheld: dict | None = None
    records: dict = field(default_factory=dict)


def _depth_ok(text, limit):
    depth, in_string, escaped = 0, False, False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in '[{':
            depth += 1
            if depth > limit:
                return False
        elif ch in ']}':
            depth -= 1
    return True


def _pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError('a duplicate key')
        out[k] = v
    return out


def _no_constant(name):
    raise ValueError('a non-finite number')


def _finite_float(text):
    v = float(text)
    if v != v or v in (float('inf'), float('-inf')):
        raise ValueError('a number that is not finite')
    return v


def parse_json(data, limits=LIMITS):
    """Parse customer JSON bytes under `limits`; `bad_input` or `oversize_input` on any fault."""
    if not isinstance(data, (bytes, bytearray)):
        raise Refusal('bad_input', 'the body is not bytes')
    if len(data) > limits.body_bytes:
        raise Refusal('oversize_input', 'body is %d bytes; the limit is %d' % (len(data), limits.body_bytes))
    try:
        text = bytes(data).decode('utf-8')
    except UnicodeDecodeError:
        raise Refusal('bad_input', 'the body is not UTF-8', malformation=malformation('body_not_utf8')) from None
    if not _depth_ok(text, limits.json_depth):
        raise Refusal('oversize_input', 'JSON nesting is deeper than %d' % limits.json_depth)
    try:
        return json.loads(text, object_pairs_hook=_pairs, parse_constant=_no_constant, parse_float=_finite_float)
    except (ValueError, RecursionError) as e:
        # refutation 008, G2 sweep: the reason names where and what kind of fault, never a key or a value of the input
        if isinstance(e, json.JSONDecodeError):
            why = '%s at line %d column %d' % (e.msg[:80], e.lineno, e.colno)
        elif isinstance(e, RecursionError):
            why = 'nesting too deep'
        else:
            why = str(e)
        raise Refusal('bad_input', 'malformed JSON: %s' % (why,), malformation=malformation('body_not_json')) from None


def _rule_for(name, profile):
    for rule in tuple(profile.required) + tuple(profile.optional):
        if rule.matches(name):
            return rule
    return None


def _is_optional(rule, profile):
    """Whether `rule` (from `_rule_for`) is one of the profile's optional rules: by identity, not value, since a row
    listed in both lists is the required one (`_rule_for` returns it first)."""
    return not any(rule is r for r in profile.required)


def accepted_inputs(profile):
    """The required paths and optional paths or patterns published for this profile, in row order."""
    return {'required': [r.path for r in profile.required],
            'optional': [r.path if r.path is not None else r.pattern for r in profile.optional]}


def check_name(name, profile):
    """Return `name` when it is a safe relative POSIX path on the profile's allow-list; else `bad_input`."""
    at = file_pointer(name)                         # issue #644: /files/<name>, or /files for a name outside the grammar
    if not isinstance(name, str):
        raise Refusal('bad_input', 'a file name is not a string', malformation=malformation('file_name', field='files', pointer=at))
    shown = name[:80].encode('unicode_escape').decode('ascii')
    if not name or len(name) > MAX_NAME:
        raise Refusal('bad_input', 'file name empty or longer than %d characters' % MAX_NAME,
                      malformation=malformation('file_name', field='files', pointer=at))
    if any(ord(c) < 32 or ord(c) == 127 or 0x80 <= ord(c) < 0xa0 for c in name):
        raise Refusal('bad_input', 'file name holds a control character: %s' % shown,
                      malformation=malformation('file_name', field='files', pointer=at))
    if '\\' in name or name.startswith('/'):
        raise Refusal('bad_input', 'file name is absolute or holds a backslash: %s' % shown,
                      malformation=malformation('file_name', field='files', pointer=at))
    if any(seg in ('', '.', '..') for seg in name.split('/')):
        raise Refusal('bad_input', 'file name has an empty, "." or ".." segment: %s' % shown,
                      malformation=malformation('file_name', field='files', pointer=at))
    first = name.split('/', 1)[0]                   # serve-006 gap 2: the server writes context/, never a customer;
    if first.casefold() == SERVING_DIR or unicodedata.normalize('NFKC', first).casefold() == SERVING_DIR:   # 007 B2
        raise Refusal('bad_input', 'file name is under %s/, which the server writes: %s' % (SERVING_DIR, shown),
                      malformation=malformation('file_name', field='files', pointer=at))
    if _rule_for(name, profile) is None:
        accepted = accepted_inputs(profile)
        shown_inputs = ' and '.join(', '.join(accepted[k]) + ' (%s)' % k
                                    for k in ('required', 'optional') if accepted[k]) or 'no file'
        # issue #940: a name outside raw/ is the bundle root zipped instead of raw/, and the reason says the step;
        # requirements.md is the body's `requirements` text sent as a file (REFUTATION-r1 F1), and says that field
        step = ('' if name.startswith('raw/') else
                '; send the requirements text as the body\'s `requirements` field, not as a file'
                if name == REQUIREMENTS_LABEL else '; names must start with raw/ (see GET /v1/profiles inputs)')
        raise Refusal('bad_input', '%s is not an input of %s; it accepts %s%s' % (shown, profile.id, shown_inputs, step),
                      malformation=malformation('file_name', file=name, field='files', pointer=at), accepted=accepted)
    return name


def from_request(body, limits=LIMITS, *, with_scope=False):
    """Parse an API body `{profile, files: {name: base64}}` into (profile_id, {name: bytes}). Names are checked later,
    against the profile, by `materialise`. With `with_scope` the body may add `scope`, `scope_binding` and
    `accepted_scope_ref` (serve-006 gap 1), returned as a third item {field: value} holding only the fields sent; a field
    sent as null is `bad_input`. Their values are checked against the profile row later (`serve.profiles`)."""
    doc = parse_json(body, limits)
    optional = ({k for k, _ in SCOPE_FIELDS} | set(REQUIREMENT_FIELDS) | set(PROBE_FIELDS)) if with_scope else set()
    if not isinstance(doc, dict) or not {'profile', 'files'} <= set(doc) <= {'profile', 'files'} | optional:
        # issue #644: the pointer and the reason name the first key the body lacks or holds beyond the rule, when the
        # key is of the closed pointer alphabet (else the reason keeps the rule alone)
        missing = sorted({'profile', 'files'} - set(doc)) if isinstance(doc, dict) else []
        extra = sorted(set(doc) - {'profile', 'files'} - optional) if isinstance(doc, dict) else []
        at = json_pointer(missing[0]) if missing else json_pointer(extra[0]) if extra else None
        why = ('' if at is None else '; it lacks the key %s' % missing[0] if missing
               else '; it holds the key %s' % extra[0])
        raise Refusal('bad_input', 'the body must be an object with exactly the keys profile and files%s%s'
                      % (' (and optionally scope, scope_binding, accepted_scope_ref, requirements, repository, commit, '
                         'provenance, compile_requirements and requirement_goals)' if with_scope else '', why),
                      malformation=malformation('body_shape', pointer=at))
    profile_id, enc = doc['profile'], doc['files']
    if not isinstance(profile_id, str) or not isinstance(enc, dict):
        bad = 'profile' if not isinstance(profile_id, str) else 'files'
        raise Refusal('bad_input', 'profile must be a string and files an object; %s is not' % bad,
                      malformation=malformation('body_shape', pointer=json_pointer(bad)))
    if len(enc) > limits.files:
        raise Refusal('oversize_input', '%d files; the limit is %d' % (len(enc), limits.files))
    files = {}
    for name, value in enc.items():
        # issues #939, #644: name the file (not yet checked, so quoted as check_name does), as the files stage does
        shown = name[:80].encode('unicode_escape').decode('ascii')
        if not isinstance(value, str):
            raise Refusal('bad_input', 'the value of %s is not a base64 string' % shown,
                          malformation=malformation('file_value', file=name, field='files',
                                                  pointer=file_pointer(name, 'file_value')))
        if len(value) // 4 * 3 > limits.file_bytes + 2:
            raise Refusal('oversize_input', '%s is about %d bytes; the limit is %d'
                          % (shown, len(value) // 4 * 3, limits.file_bytes),
                          malformation=malformation('oversize_input', file=name, field='files',
                                                  pointer=file_pointer(name, 'oversize_input')))
        try:
            data = base64.b64decode(value.encode('ascii'), validate=True)
        except (binascii.Error, ValueError, UnicodeEncodeError):
            raise Refusal('bad_input', 'the value of %s is not strict base64' % shown,
                          malformation=malformation('file_value', file=name, field='files',
                                                  pointer=file_pointer(name, 'file_value'))) from None
        if len(data) > limits.file_bytes:
            raise Refusal('oversize_input', '%s is %d bytes; the limit is %d' % (shown, len(data), limits.file_bytes),
                          malformation=malformation('oversize_input', file=name, field='files',
                                                  pointer=file_pointer(name, 'oversize_input')))
        files[name] = data
    if not with_scope:
        return profile_id, files
    asked = {}
    for key, kind in SCOPE_FIELDS:
        if key not in doc:
            continue
        if doc[key] is None:
            raise Refusal('bad_input', '%s is null; leave it out when it is not sent' % key,
                          malformation=malformation(kind, field=None if key == 'scope' else key,
                                                    pointer=json_pointer(key)))
        asked[key] = doc[key]
    asked.update(upload_fields({k: doc[k] for k in REQUIREMENT_FIELDS if k in doc}))
    if 'probe' in doc:
        if not isinstance(doc['probe'], bool):
            raise Refusal('bad_input', 'probe is true or false; leave it out for no probe',
                          malformation=malformation('body_shape', pointer=json_pointer('probe')))
        asked['probe'] = doc['probe']
    return profile_id, files, asked


def requirement_lines(text):
    """REFUTATION-034 F8: the physical lines of requirements text, split on LF, where one final LF (or CRLF) ends
    the last line instead of starting another: 'a\\nb\\n' and 'a\\nb' are 2 lines. The serving adapter hands the
    matcher the text without that one final line end, so both count alike."""
    n = text.count('\n') + 1
    return n - 1 if text.endswith('\n') and n > 1 else n


def check_requirements(text):
    """serve-019: `text` as requirements.md text within the bounds (MAX_REQUIREMENTS_*: bytes, physical lines split
    on LF, bytes per physical line), or `bad_input` with the malformation kind `requirements` (and the line beyond the
    bound). Its content is never quoted."""
    def bad(why, line=None):
        return Refusal('bad_input', 'requirements %s' % why,
                       malformation=malformation('requirements', line=line, field='requirements',
                                                 pointer=json_pointer('requirements')))
    if not isinstance(text, str):
        raise bad('must be text')
    try:
        data = text.encode('utf-8')
    except UnicodeEncodeError:
        raise bad('must be valid UTF-8 text') from None
    if len(data) > MAX_REQUIREMENTS_BYTES:
        raise bad('are %d bytes; the limit is %d' % (len(data), MAX_REQUIREMENTS_BYTES))
    lines = text.split('\n')
    if requirement_lines(text) > MAX_REQUIREMENTS_LINES:
        raise bad('are %d lines; the limit is %d' % (requirement_lines(text), MAX_REQUIREMENTS_LINES))
    for n, line in enumerate(lines, 1):
        if len(line.encode('utf-8')) > MAX_REQUIREMENT_LINE_BYTES:
            raise bad('line %d is longer than %d bytes' % (n, MAX_REQUIREMENT_LINE_BYTES), line=n)
    return text


def upload_fields(fields):
    """serve-019 (coordination 2136): the requirements upload fields checked: `requirements` (`check_requirements`),
    `repository` (owner/name) and `commit` (40 lower-case hex) together or not at all, and `provenance` (caller or
    runner; the API reads an absent one as caller) only with them. Shape only: the pair is never read as authority over
    an account or as a GitHub attestation. `bad_input` (kind `requirements` or `provenance`) otherwise."""
    out = {}
    if 'requirements' in fields:
        out['requirements'] = check_requirements(fields['requirements'])

    def bad(why, field):
        return Refusal('bad_input', why, malformation=malformation('provenance', field=field,
                                                                   pointer=json_pointer(field)))
    repo, commit = fields.get('repository'), fields.get('commit')
    if ('repository' in fields) != ('commit' in fields):
        raise bad('repository and commit travel together: send both or neither', 'repository')
    if 'repository' in fields:
        if not repository_ok(repo):
            raise bad('repository must be owner/name', 'repository')
        if not commit_ok(commit):
            raise bad('commit must be 40 lower-case hex digits', 'commit')
        out.update(repository=repo, commit=commit)
    if 'provenance' in fields:
        if 'repository' not in fields:
            raise bad('provenance names who sent repository and commit; send it only with them', 'provenance')
        if fields['provenance'] not in PROVENANCES:
            raise bad('provenance must be caller or runner', 'provenance')
        out['provenance'] = fields['provenance']
    if 'release_tag' in fields:                   # issue #3850: the release this check's commit is
        if 'repository' not in fields:
            raise bad('release_tag names the release of repository and commit; send it only with them', 'release_tag')
        tag = fields['release_tag']
        if not isinstance(tag, str) or not 0 < len(tag) <= RELEASE_TAG_MAX or not tag.isprintable():
            raise bad('release_tag must be a tag name of 1 to %d printable characters' % RELEASE_TAG_MAX, 'release_tag')
        out['release_tag'] = tag
    if 'compile_requirements' in fields:            # issue #2252: the off switch of reading lines with Claude Haiku
        if 'requirements' not in fields:
            raise bad('compile_requirements says whether the requirements text is read by Claude Haiku; send it only '
                      'with requirements', 'compile_requirements')
        if type(fields['compile_requirements']) is not bool:
            raise bad('compile_requirements must be true or false', 'compile_requirements')
        out['compile_requirements'] = fields['compile_requirements']
    if 'requirement_goals' in fields:              # issue #2651: the proof tree's goals, kept with the check
        if 'requirements' not in fields:
            raise bad_goals('requirement_goals names goals of the requirements text; send it only with requirements')
        out['requirement_goals'] = check_goals(fields['requirement_goals'], out['requirements'])
    return out


def bad_goals(why):
    return Refusal('bad_input', why, malformation=malformation('requirements', field='requirement_goals',
                                                               pointer=json_pointer('requirement_goals')))


def _goal_text(value):
    """Whether `value` is one line of UTF-8 text, trimmed, within the requirement line bound."""
    if not isinstance(value, str) or value.strip() != value or any(c in value for c in '\r\n\x00'):
        return False
    try:
        return 0 < len(value.encode('utf-8')) <= MAX_REQUIREMENT_LINE_BYTES
    except UnicodeEncodeError:
        return False


def check_goals(goals, text):
    """Issue #2651: `goals`, the goal map of the typed rows `text` holds (serve.proof_tree `goal_map`), checked: a
    list of 1..MAX_GOALS objects with exactly {id, english, line, rows}; `id` G<n>, each once; `english` one line of
    text within the requirement line bound; `line` null or 1..MAX_REQUIREMENTS_LINES; `rows` 1..MAX_GOAL_ROWS pairs
    [<id>.<k> in order, its plain sentence], each id once and each a typed row of `text` ('- <id> ['); the whole within
    MAX_REQUIREMENTS_BYTES. `bad_input` (kind `requirements`, field `requirement_goals`) otherwise; its content is
    never quoted."""
    if not isinstance(goals, list) or not 0 < len(goals) <= MAX_GOALS:
        raise bad_goals('requirement_goals must be a list of 1 to %d goals' % MAX_GOALS)
    typed = set()                                   # the ids of the typed rows: '- G<n>.<k> [' at a line's start
    for line in text.split('\n'):
        rid = line[2:].split(' [', 1)[0] if line.startswith('- ') and ' [' in line else ''
        gid, _, k = rid.partition('.')
        if _goal_id(gid) and _goal_id('G' + k):
            typed.add(rid)
    seen, out = set(), []
    for n, g in enumerate(goals, 1):
        why = 'requirement_goals goal %d must be {id, english, line, rows} with id G<n>, english one line, line null ' \
              'or 1 to %d, and rows of [<id>.<k>, sentence] naming typed rows of the requirements' % (n, MAX_REQUIREMENTS_LINES)
        if not (isinstance(g, dict) and set(g) == {'id', 'english', 'line', 'rows'} and isinstance(g['id'], str)
                and _goal_id(g['id']) and g['id'] not in seen and _goal_text(g['english'])
                and (g['line'] is None or type(g['line']) is int and 0 < g['line'] <= MAX_REQUIREMENTS_LINES)
                and isinstance(g['rows'], list) and 0 < len(g['rows']) <= MAX_GOAL_ROWS):
            raise bad_goals(why)
        seen.add(g['id'])
        for k, row in enumerate(g['rows'], 1):
            if not (isinstance(row, list) and len(row) == 2 and row[0] == '%s.%d' % (g['id'], k)
                    and row[0] in typed and _goal_text(row[1])):
                raise bad_goals(why)
        out.append({'id': g['id'], 'english': g['english'], 'line': g['line'], 'rows': [list(r) for r in g['rows']]})
    if len(canonical_json(out)) > MAX_REQUIREMENTS_BYTES:
        raise bad_goals('requirement_goals are more than %d bytes' % MAX_REQUIREMENTS_BYTES)
    return out


def _read_capped(path, cap):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_NONBLOCK', 0))
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise Refusal('bad_input', 'not a regular file')
        chunks, total = [], 0
        while True:
            b = os.read(fd, 65536)
            if not b:
                break
            total += len(b)
            if total > cap:
                raise Refusal('oversize_input', 'a file grew past its cap while being read')
            chunks.append(b)
        return b''.join(chunks)
    finally:
        os.close(fd)


def from_directory(root, profile, limits=LIMITS):
    """Collect allow-listed files from `root` (a directory holding `raw/`, or the `raw` directory itself). Links are
    never followed: a symlink or non-regular file at an allow-listed name is `bad_input`; unlisted names are ignored and
    reported. Sizes are checked from lstat before any byte is read. Issue #295: a file that matches only an optional
    rule and is over that rule's cap is left out and reported under `ignored` as `<name>: over <cap> bytes (optional
    input)`; a required file over its cap is `oversize_input` as before. COLLECTION-SIDECAR.json and TIMING.json beside
    `raw/` (where the frozen collector writes them) are taken as raw/COLLECTION-SIDECAR.json and raw/TIMING.json, under
    the same rule (an optional one over cap is listed as `<base> beside raw/: over <cap> bytes (optional input)`).
    REDACTION-MANIFEST.json beside `raw/` or directly inside it goes to `records`, never to `files`."""
    root = Path(root)
    raw = None
    for cand in (root / 'raw', root):
        try:
            st = os.lstat(cand)
        except FileNotFoundError:
            continue
        if cand is root and root.name != 'raw':
            continue
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            raise Refusal('bad_input', 'the raw directory is a link or not a directory')
        raw = cand
        break
    if raw is None:
        raise Refusal('bad_input', 'no raw/ directory under the artefacts path')
    out = Collected()
    walk_errors = []
    for dirpath, dirnames, filenames in os.walk(raw, followlinks=False, onerror=walk_errors.append):
        dirnames.sort()
        # A real directory is walked into, never matched or reported; a link to a directory is an entry like a file.
        linked = [d for d in dirnames if os.path.islink(Path(dirpath) / d)]
        for entry in sorted(linked + filenames):
            full = Path(dirpath) / entry
            name = 'raw/' + full.relative_to(raw).as_posix()
            if name[len('raw/'):] in RUNNER_ONLY:            # the collector's record, for the runner only
                out.records[name[len('raw/'):]] = _read_record(full, name, limits)
                continue
            rule = _rule_for(name, profile)
            if rule is None:
                out.ignored.append(name)
                continue
            check_name(name, profile)
            st = os.lstat(full)
            if not stat.S_ISREG(st.st_mode):
                raise Refusal('bad_input', '%s is a link or not a regular file' % name)
            cap = limits.file_bytes if rule.max_bytes is None else min(rule.max_bytes, limits.file_bytes)
            if st.st_size > cap:
                if _is_optional(rule, profile):          # issue #295: an optional input over its cap is left out, not refused
                    out.ignored.append('%s: over %d bytes (optional input)' % (name, cap))
                    continue
                raise Refusal('oversize_input', '%s is %d bytes; the limit is %d' % (name, st.st_size, cap))
            if len(out.files) >= limits.files:
                raise Refusal('oversize_input', 'more than %d files' % limits.files)
            out.files[name] = _read_capped(full, cap)
    if walk_errors:
        raise Refusal('bad_input', 'a directory under raw/ cannot be listed')
    _beside(raw.parent, profile, limits, out)
    _records_beside(raw.parent, limits, out)
    out.ignored.sort()
    return out


def _read_record(path, shown, limits):
    """A runner-only record's bytes: a regular file (never a link) within the file cap."""
    try:
        st = os.lstat(path)
    except OSError:
        raise Refusal('bad_input', '%s cannot be read' % shown) from None
    if not stat.S_ISREG(st.st_mode):
        raise Refusal('bad_input', '%s is a link or not a regular file' % shown)
    if st.st_size > limits.file_bytes:
        raise Refusal('oversize_input', '%s is %d bytes; the limit is %d' % (shown, st.st_size, limits.file_bytes))
    return _read_capped(path, limits.file_bytes)


def _records_beside(parent, limits, out):
    """REDACTION-MANIFEST.json beside raw/, where the collector writes it, into `out.records`. A copy inside raw/ that
    differs from the one beside it is `bad_input`: which one belongs to the collection cannot be told."""
    for base in RUNNER_ONLY:
        src = Path(parent) / base
        if not os.path.lexists(src):
            continue
        data = _read_record(src, base + ' beside raw/', limits)
        if base in out.records and out.records[base] != data:
            raise Refusal('bad_input', '%s beside raw/ and raw/%s inside it differ; keep the one the collector wrote '
                          'with this output' % (base, base), path='raw/' + base)
        out.records[base] = data


def _beside(parent, profile, limits, out):
    """The collector writes COLLECTION-SIDECAR.json and TIMING.json beside raw/, not inside it: take each one found
    there (a regular file, never a link) under the name the profile lists, raw/<name>. A copy inside raw/ that differs
    from the one beside it is `bad_input`: which one belongs to the collection cannot be told."""
    for base in BESIDE_RAW:
        name = 'raw/' + base
        rule = _rule_for(name, profile)
        if rule is None:
            continue
        src = Path(parent) / base
        try:
            st = os.lstat(src)
        except FileNotFoundError:
            continue
        except OSError:
            raise Refusal('bad_input', '%s beside raw/ cannot be read' % base) from None
        if not stat.S_ISREG(st.st_mode):
            raise Refusal('bad_input', '%s beside raw/ is a link or not a regular file' % base)
        cap = limits.file_bytes if rule.max_bytes is None else min(rule.max_bytes, limits.file_bytes)
        if st.st_size > cap:
            if _is_optional(rule, profile):          # issue #295: the same rule as inside raw/
                out.ignored.append('%s beside raw/: over %d bytes (optional input)' % (base, cap))
                continue
            raise Refusal('oversize_input', '%s beside raw/ is %d bytes; the limit is %d' % (base, st.st_size, cap))
        data = _read_capped(src, cap)
        if name in out.files:
            if out.files[name] != data:
                raise Refusal('bad_input', '%s beside raw/ and %s inside it differ; keep the one the collector wrote '
                              'with this output' % (base, name), path=name)
            continue
        if len(out.files) >= limits.files:
            raise Refusal('oversize_input', 'more than %d files' % limits.files)
        out.files[name] = data


def check_files(files, profile, limits=LIMITS):
    """The one check of a file set against a profile: a mapping of at most `limits.files` names, each name on the
    allow-list (`check_name`), each content bytes within its rule's cap and the file cap, the total within the body cap,
    and every required file present. Returns the total bytes. `bad_input` or `oversize_input` on the first fault. The API
    runs it before admission (so a refused request is never charged); `materialise` runs it before writing anything."""
    if not isinstance(files, dict):
        raise Refusal('bad_input', 'files must be a mapping of name to bytes')
    if len(files) > limits.files:
        raise Refusal('oversize_input', '%d files; the limit is %d' % (len(files), limits.files))
    total = 0
    names = set(files)
    for name, data in files.items():
        check_name(name, profile)
        parts = name.split('/')
        for i in range(1, len(parts)):
            if '/'.join(parts[:i]) in names:
                raise Refusal('bad_input', '%s is a file and also a directory on the path of %s'
                              % ('/'.join(parts[:i]), name))
        if not isinstance(data, (bytes, bytearray)):
            raise Refusal('bad_input', 'the content of %s is not bytes' % name)
        rule = _rule_for(name, profile)
        cap = limits.file_bytes if rule.max_bytes is None else min(rule.max_bytes, limits.file_bytes)
        if len(data) > cap:
            raise Refusal('oversize_input', '%s is %d bytes; the limit is %d' % (name, len(data), cap))
        total += len(data)
    if total > limits.body_bytes:
        raise Refusal('oversize_input', 'the files total %d bytes; the limit is %d' % (total, limits.body_bytes),
                      measure='total')
    for rule in profile.required:
        if rule.path not in files:
            raise Refusal('bad_input', 'missing required file %s' % rule.path, path=rule.path,
                          malformation=malformation('file_missing', file=rule.path, field='files'))
    return total


def _open_dir(parent_fd, name):
    try:
        os.mkdir(name, 0o700, dir_fd=parent_fd)
    except FileExistsError:
        pass
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
    if not stat.S_ISDIR(os.fstat(fd).st_mode):
        os.close(fd)
        raise Refusal('bad_input', 'a directory in the scratch tree is not a directory')
    return fd


def materialise(files, profile, work_dir, limits=LIMITS):
    """Check, then write `files` under `work_dir`; return the manifest [{path, bytes, sha256}] sorted by path."""
    check_files(files, profile, limits)
    manifest = []
    root_fd = os.open(str(work_dir), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in sorted(files):
            data = bytes(files[name])
            parts = name.split('/')
            fds = [root_fd]
            try:
                for d in parts[:-1]:
                    fds.append(_open_dir(fds[-1], d))
                try:
                    fd = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fds[-1])
                except FileExistsError:
                    raise Refusal('bad_input', '%s names a file that already exists (two names for one file)' % name) from None
                try:
                    os.fchmod(fd, 0o600)
                    view = memoryview(data)
                    while view:
                        n = os.write(fd, view)
                        view = view[n:]
                finally:
                    os.close(fd)
            finally:
                for fd_ in fds[1:]:
                    os.close(fd_)
            manifest.append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    finally:
        os.close(root_fd)
    return manifest


def bundle_sha256(manifest):
    """sha256 of the canonical JSON of a manifest."""
    return hashlib.sha256(canonical_json(manifest)).hexdigest()


# ---------- canonical JSON (byte-identical to the engine's canonical encoder) ----------
class CanonicalError(ValueError):
    """A value that is not finite, standard JSON."""


def _json_value(value):
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float and math.isfinite(value):
        return
    if type(value) is list:
        for item in value:
            _json_value(item)
        return
    if type(value) is dict and all(type(key) is str for key in value):
        for item in value.values():
            _json_value(item)
        return
    raise CanonicalError('Only finite, standard JSON metadata is admitted')


def canonical_json(value):
    """Sorted keys, no spaces, UTF-8, finite standard JSON only; CanonicalError (a ValueError) otherwise."""
    _json_value(value)
    try:
        return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                          allow_nan=False).encode('utf-8')
    except (ValueError, UnicodeError) as exc:
        raise CanonicalError('Invalid canonical JSON') from exc


def dumps(obj):
    """Canonical JSON plus one newline: the bytes of a verdict file and of every API answer."""
    return canonical_json(obj) + b'\n'


def request_body(profile_id, files, limits=LIMITS, *, scope=None, scope_binding=None, accepted_scope_ref=None,
                 requirements=None, repository=None, commit=None, provenance=None, compile_requirements=None,
                 requirement_goals=None, release_tag=None):
    """The upload body `{profile, files: {name: base64}}`, plus each of `scope`, `scope_binding` and
    `accepted_scope_ref` (serve-006 gap 1), of `requirements`, `repository`, `commit` and `provenance` (serve-019)
    and of `compile_requirements` (issue #2252), `requirement_goals` (issue #2651) and `release_tag` (issue #3850) that
    is not None;
    `oversize_input` when the encoded body passes the body cap."""
    doc = {'profile': profile_id,
           'files': {n: base64.b64encode(bytes(files[n])).decode('ascii') for n in sorted(files)}}
    for key, value in (('scope', scope), ('scope_binding', scope_binding), ('accepted_scope_ref', accepted_scope_ref),
                       ('requirements', requirements), ('repository', repository), ('commit', commit),
                       ('provenance', provenance), ('compile_requirements', compile_requirements),
                       ('requirement_goals', requirement_goals), ('release_tag', release_tag)):
        if value is not None:
            doc[key] = value
    body = json.dumps(doc, sort_keys=True, separators=(',', ':')).encode('ascii')
    if len(body) > limits.body_bytes:
        raise Refusal('oversize_input', 'the encoded upload is %d bytes; the limit is %d' % (len(body), limits.body_bytes),
                      measure='total')
    return body

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.
