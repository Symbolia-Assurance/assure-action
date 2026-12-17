"""Withhold free text before anything leaves the runner (refutation 002, TC-1 and TC-2). Standard library only; imports
no engine byte, so the public Action tree ships it.

`withhold_files(files)` takes the bundle `{raw/... name: bytes}` the Action read (from the frozen collector's output, or
from an `artefacts` directory the customer made) and returns `(new files, counts)`. The customer's directory is never
changed: the pass works on the bytes in memory, after they are read and before any check, request body or upload.

What the pass covers (serve-013). Everything below reads PostgreSQL inputs. The pass applies to a bundle only when the
profile's input allow-list (the API listing in api mode, the loaded row in local mode) names one of the four PostgreSQL
top-level files, serve/faithful.py `TOP`, or raw/catalog_snapshot.json; raw/declaration.json alone does not decide, since the
python-auth-declared-model row requires that name too and its repository is no PostgreSQL input (issue #236). Once covered,
every comment and SQL literal is withheld, in a configuration file or one of the two JSON files whose SQL it reads (`covers`). Any other bundle, such as the HTTP profile's response heads, passes
through byte for byte: no grammar is read, no collector marker check or count runs (`serve.faithful.check` and
`check_binding` read PostgreSQL collectors' markers), and the counts say no file was covered (`files` 0), which
`describe` states in its own sentence. `files` counts the files the pass covered.

Configuration files (every name under raw/ that does not end in .json):
- The text of every comment, whole-line or trailing, is replaced with exactly `# <withheld comment>`. A commented-out
  setting (`#shared_buffers = 128MB`) is a comment and is withheld too. Every line, every line ending (`\\r` runs
  included) and every byte of non-comment text is kept; the line count never changes.
- postgresql.conf grammar (postgresql.conf, postgresql.auto.conf and the files their include, include_if_exists and
  include_dir directives reach): `#` outside a single-quoted value starts a comment; inside a value `''` and a backslash
  escape the next character (guc-file.l STRING).
- pg_hba.conf grammar (pg_hba.conf, pg_ident.conf, their includes and the `@file` lists pg_hba.conf names): `#` outside
  a double-quoted field starts a comment. From major 16 a line whose text ends in a backslash continues on the next line
  (derive.py and hba.c read the joined line), so a comment carries on through the continued lines: each of them is
  withheld, and a withheld line that continued keeps a closing ` \\` so the grouping is unchanged. Continuation is
  read as derive.py reads it (below); a line that two or more carriage returns end does not continue (PostgreSQL strips
  one, derive.py splits at each).
- A file no include reaches has no known grammar: a line with no `#` and no quote is kept, a line that starts with `#`
  is a comment, and any other line is withheld whole. Includes are resolved as derive.py resolves them
  (serve/faithful.py), so a path that leaves raw/ and comes back in through `raw` is followed (refutation 004, WH-3);
  a file whose grammar is still unknown is held to both grammars' readings (below).
- A line that cannot be classified safely (an unterminated quote) is replaced by `<withheld: a line PostgreSQL cannot
  parse>`, never passed through raw. The marker is not a comment and holds no quote: the checker's derive step reads it
  as it read the bad line, an unparseable postgresql.conf line (a note) or a malformed pg_hba.conf record (an error row
  that HBA-6 counts). A continued group keeps its grouping (` \\` on every line but the last).
- Text after a character derive.py splits lines at but PostgreSQL does not (CR, VT, FF, FS, GS, RS, NEL, LS, PS) inside a
  comment is comment text: each such character is kept, and the text between them is withheld as `# <withheld comment>`
  (only whitespace is kept as written), so derive.py numbers the lines as before.
- Kept as they are: a line that is only whitespace, a comment holding only `#` and whitespace, and the frozen
  collector's own fixed markers (`# <withheld comment>` and its withheld-line marker), which hold no customer text.
- The RF-28 collector's whole-line marker (`!collect_pg-withheld line <N> reason <CODE>[ setting <name>]`,
  serve/markers.py) is not a comment and is never turned into one: it holds no `#` and no quote, so every grammar's
  pass keeps it byte for byte, and `_check_reading` confirms derive reads it as before. It is counted (`not_observed`)
  as a rule or setting the collector withheld, which the check reads as not observed.

What the checker reads never changes (refutation 003, WH-1). For every file derive.py reads (postgresql.conf grammar
and pg_hba.conf grammar, includes followed) the pass computes derive.py's own reading of the file before and after
(`conf_reading`, `hba_reading`: the same line splitting, regular expression, value and token rules) and refuses the upload
as `bad_input`, naming the file and line and never the line's text, when they differ. That is the case for a line
PostgreSQL cannot parse that derive.py reads as a setting or a rule (no marker can carry a value without its text), for a
comment whose text after a line-break character derive.py would read as a setting or a rule, for a file both
grammars reach whose lines cannot be withheld one way for both, and for a file of unknown grammar whose withholding
would change either grammar's reading. Continuation follows raw/declaration.json `major` (the declared derive) and
the sidecar's server version (the intent-free derive); when they disagree about which side of 16 the server is on and a
pg_hba.conf-grammar line ends in a backslash, the upload is refused as `bad_input` (serve/faithful.py `continuation`).
Where lines continue, a pg_hba.conf-grammar line ending in a backslash followed by blanks or tabs is refused as
`bad_input` before anything is withheld (serve/faithful.py `check_continuation`): the server reads only the last byte,
and this pass would strip the blanks and join the line with the next.

The frozen collector's whole-line marker (refutation 003, B6; refutation 004, WH-2). collect_pg.py writes
`# [collect_pg: line withheld, ...]` in place of a whole line it cannot keep, and the checker skips it as a comment. In
pg_hba.conf that line can be a rule (an unterminated quote, a quoted or @file positional field, a regular-expression
user, a secret pattern left, a control character, a continued rule); in postgresql.conf a setting; but most often it is
a stock comment. No marker can stand for a rule or setting the check cannot see without changing what it reads (absent
reads better, malformed reads falsely worse), so before anything else the pass runs the server's own check,
`serve.faithful.check` (with `as_collected=True`: these are the collector's bytes), which fails closed: an upload whose
pg_hba.conf-grammar or postgresql.conf-grammar file holds a marker line is refused as `collector_refused` (exit 3) unless
raw/COLLECTION-SIDECAR.json is present and readable, has rows for that file, every row says a comment was withheld
whole, there are at least as many such rows as marker lines, and the server reports no setting from a marker line.
The refusal names the file, the candidate lines and the collector's reason, never a line's text. The upload takes the
sidecar from beside raw/, where the collector writes it (serve/bundle.py `from_directory`). One postgresql.conf case
stays open (serve/faithful.py, DATA.md): a setting withheld for a control character or secret pattern, with no
pg_settings or pg_file_settings row naming its line, still reads as absent.

The sidecar is bound to the bytes (refutation 005, WH-4). `apply`, the runner's entry to the pass, first runs
`serve.faithful.check_binding`: for every file held above, the collector's REDACTION-MANIFEST.json from the same run
(beside raw/ or inside it; read by `from_directory` into `Collected.records` and never uploaded) must record the
file's digest as collected and the same withheld rows as the sidecar, or the upload is refused as `collector_refused`.
The binding has a limit (refutation 006, G-1; DATA.md). Records from another run are caught only when a file that
holds a withheld line differs, byte for byte, from that run's file. Records kept from an earlier run of the same server
pass if the withheld lines sit at the same places with the same marker, even where a line that was a comment is now a
rule: the frozen collector writes the same marker text for both, so the bytes and their digest are identical. The
customer must use the sidecar and manifest written by the same collector run as raw/. It closes when the collector's
whole-line marker for a withheld rule or setting is no longer a comment (tests/serving/test_faithful.py pins the gap).

SQL expressions (raw/catalog_snapshot.json `policies[].polqual` and `policies[].polwithcheck`, and
raw/declaration.json `declared_predicate`, the one expression the declared profile compares them with, and the bucket names of
raw/declaration.json `supabase.buckets` and `supabase.buckets_without_policy`, each numbered as its literal `'name'`
would be and written `<withheld literal N>`; a storage.objects policy's literals and these names are numbered by their
exact text, so bucket ids match only when byte-identical): every quoted
string literal (standard `'...'` with `''`, `E'...'` with backslash escapes, `U&'...'`, `B'...'`, `X'...'`, `N'...'`
and dollar-quoted `$tag$...$tag$`) is replaced by `'<withheld literal N>'`, except a standard-quoted `'...'` setting name
directly after `current_setting(` or `pg_catalog.current_setting(`, not qualified by another schema (a configuration setting name, not a customer value; issue #2551), which is kept; the
values compared with it are still withheld. Double-quoted identifiers are kept. N numbers
the distinct literals of one upload in order of first sight, compared as derive.py compares expressions (whitespace runs
collapsed, lower case), so an expression equals the declared predicate after the pass exactly when it did before
(derive.py build_m5 `term`); N says only that two literals of one upload were equal, never what they held. An
expression that cannot be tokenised safely (an unterminated quote or identifier, or an SQL comment) is withheld whole as
one marker; a policy expression that is present but not a string is withheld whole too. The JSON is re-serialised in
the collector's own style (sorted keys, two-space indent, UTF-8, final newline) only when something was withheld;
otherwise its bytes are untouched.

A JSON file the pass must read but cannot parse, or must re-serialise but that holds a string that is not valid
Unicode (a lone surrogate escape), is `bad_input`: it could not be checked, so it is not sent.
"""
from __future__ import annotations

import json
import re

from serve.bundle import MAX_NAME, parse_json
from serve.faithful import (DECLARATION, HBA_TYPES, INCLUDES, REDACTED_LINE, SIDECAR, SNAPSHOT, TOP,  # noqa: F401
                            WITHHELD_VALUE, _conf_value, _derive_lines, _directives, _hba_logical, _hba_tokens, _reach,
                            _resolve, conf_reading, continuation, grammars, setting_locations)
from serve import faithful
from serve.outcomes import Refusal, malformation
from serve.secrets import TEMPLATED_MAX, filled_by_literal, untemplated

WITHHELD_COMMENT = '# <withheld comment>'
UNPARSEABLE_MARK = '<withheld: a line PostgreSQL cannot parse>'
LITERAL_MARK = "'<withheld literal %d>'"
# The frozen collector's fixed comment markers (collect_pg.py WITHHELD_COMMENT and REDACTED_LINE): no customer text.
COLLECTOR_MARKERS = frozenset({WITHHELD_COMMENT, REDACTED_LINE})
POLICY_FIELDS = ('polqual', 'polwithcheck')
_BREAK = re.compile('([\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029])')        # str.splitlines boundaries other than \n
_DOLLAR = re.compile(r'\$(?:[^\W\d][\w]*)?\$')
_WS = re.compile(r'\s+')
_SETTING_CALL = re.compile(r'(?<![\w$."])(?:pg_catalog\s*\.\s*)?current_setting\s*\(\s*$',   # issue #2551
                           re.IGNORECASE)
COUNT_KEYS = ('comments', 'lines', 'literals', 'expressions', 'not_observed')
# serve-013: `withhold_files` adds `files`, the number of files the pass covered (configuration files read with a
# grammar, and the JSON files whose SQL expressions it reads); 0 for a bundle whose profile names no PostgreSQL input
FILES_KEY = 'files'

EXPRESS_PROFILE = 'typescript-express-declared-model'
EXPRESS_REPOSITORY_PREFIX = 'raw/repository/'
EXPRESS_SOURCE_SUFFIXES = ('.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.mts', '.cts')
EXPRESS_PACKAGE_FILES = frozenset(('package.json', 'package-lock.json'))
_EXPRESS_CHECKED = 'express_checked'
_EXPRESS_PATH = re.compile(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_-][A-Za-z0-9_.-]*){0,10}\Z')
# Configuration secrets stay outside the submitted source snapshot.
_EXPRESS_DENIED_FRAGMENTS = ('.env', 'credential')
_EXPRESS_EXCLUDED_DIRS = frozenset((
    'node_modules', 'bower_components', 'dist', 'build', 'out', 'coverage', 'vendor', 'vendored', 'testdata',
    '__pycache__', 'venv', 'virtualenv', 'env', 'site-packages', 'dist-packages', 'certs', 'certificates',
    'secrets', 'keys', 'credential',
))
_EXPRESS_EXCLUDED_STEMS = frozenset((
    'key', 'keys', 'private-key', 'private_key', 'secret', 'secrets', 'token', 'tokens', 'credential',
))
_EXPRESS_SECRET_MARK = re.compile(
    r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'
    r'|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b'
    r'|\b(?:gh[pousr]_|github_pat_|npm_|sk_live_)[A-Za-z0-9_-]{20,}\b'
    r'|\bxox[baprs]-[A-Za-z0-9-]{20,}\b',
)
_EXPRESS_SECRET_FIELD = (
    r'(?:api[_-]?key|(?:access|auth|refresh)[_-]?token|client[_-]?secret|_authToken'
    r'|(?:session|signing|jwt|cookie|private)[_-]?(?:key|secret)|password|passwd|secret|authorization)'
)
_EXPRESS_SECRET_NAME = re.compile(_EXPRESS_SECRET_FIELD, re.IGNORECASE)
_EXPRESS_SECRET_LITERAL = re.compile(
    r'\b' + _EXPRESS_SECRET_FIELD + r'["\x27]?\s*[:=]\s*["\x27\x60][^"\x27\x60\r\n]+["\x27\x60]',
    re.IGNORECASE,
)
_EXPRESS_URL = re.compile(r'(?:\b[A-Za-z][A-Za-z0-9+.-]*:)?//[^\s"\x27\x60<>\\]+')
_EXPRESS_SECRET_QUERY = re.compile(
    r'(?:[?&]|&amp;)(?:token|authorization|auth|(?:access|auth|refresh)[_-]?token|api[_-]?key|key|secret|password|passwd'
    r'|credential|signature|sig|x-(?:amz|goog)-(?:credential|signature|security-token))=',
    re.IGNORECASE,
)
_MASKED_PASSWORD = re.compile(r'\*{3,}|x{6,}|X{6,}')       # a masked example password (serve/secrets.py placeholders)
_HEX_DIGITS = frozenset('0123456789abcdefABCDEF')



class _Unsafe(Exception):
    """An SQL expression that cannot be tokenised safely."""


def empty_counts():
    return {k: 0 for k in COUNT_KEYS}


# ---------- lines ----------
def _split(data):
    """[(body, cr, newline)] with body the line without its '\\n' and trailing '\\r' run; bytes decode as UTF-8 with
    surrogateescape, so encoding the pieces back gives the same bytes."""
    parts = bytes(data).split(b'\n')
    out = []
    for n, part in enumerate(parts):
        last = n == len(parts) - 1
        if last and not part:
            break
        text = part.decode('utf-8', 'surrogateescape')
        body = text.rstrip('\r')
        out.append((body, text[len(body):], not last))
    return out


def _join(lines):
    return ''.join(b + cr + ('\n' if nl else '') for b, cr, nl in lines).encode('utf-8', 'surrogateescape')


def _continues(body, cr=''):
    """A line ending in a backslash continues (pg_hba.conf grammar, major 16 and later), unless two or more carriage
    returns end it: PostgreSQL strips one, and derive.py splits at each, so neither joins it to the next line."""
    return len(cr) <= 1 and body.rstrip().endswith('\\')


def _blank_comment(text):
    """A comment that holds nothing (only '#' and whitespace) or only a collector marker is kept as written."""
    return text.rstrip() == '#' or text.strip() == '#' or text in COLLECTOR_MARKERS


def _conf_comment(body):
    """The index of the comment's '#' in a postgresql.conf line, None for no comment; _Unsafe for an unterminated
    single-quoted value."""
    i, n, quoted = 0, len(body), False
    while i < n:
        c = body[i]
        if quoted:
            if c == '\\':
                i += 2
                continue
            if c == "'":
                if body[i + 1:i + 2] == "'":
                    i += 2
                    continue
                quoted = False
        elif c == "'":
            quoted = True
        elif c == '#':
            return i
        i += 1
    if quoted:
        raise _Unsafe('unterminated value')
    return None


def _hba_comment(body, quoted):
    """(index of the comment's '#' or None, quote state at the end) for one pg_hba.conf-grammar line."""
    for i, c in enumerate(body):
        if c == '"':
            quoted = not quoted
        elif c == '#' and not quoted:
            return i, False
    return None, quoted


def _comment_text(text):
    """The replacement for comment text (from its '#', or a whole continued line): `# <withheld comment>`, then for each
    character derive.py splits lines at (module docstring) that character and, for the text after it, the same marker
    (whitespace alone is kept), so derive.py's line numbering is unchanged."""
    parts = _BREAK.split(text)
    out = [WITHHELD_COMMENT]
    for k in range(1, len(parts), 2):
        seg = parts[k + 1]
        out.append(parts[k] + (seg if not seg.strip() else WITHHELD_COMMENT))
    return ''.join(out)


def _marked(text, first=UNPARSEABLE_MARK):
    """The replacement for a line that cannot be classified: the marker, then each character derive.py splits lines at,
    each followed by the marker again (whitespace alone is kept), so derive.py numbers the lines as before."""
    parts = _BREAK.split(text)
    out = [first]
    for k in range(1, len(parts), 2):
        seg = parts[k + 1]
        out.append(parts[k] + (seg if not seg.strip() else UNPARSEABLE_MARK))
    return ''.join(out)


def _withheld(prefix, cont, text=''):
    return prefix + _comment_text(text) + (' \\' if cont else '')


def _conf_lines(lines, counts, marked):
    out = []
    for n, (body, cr, nl) in enumerate(lines):
        try:
            at = _conf_comment(body)
        except _Unsafe:
            out.append((_marked(body), cr, nl))
            counts['lines'] += 1
            marked.add(n)
            continue
        if at is None or _blank_comment(body[at:]):
            out.append((body, cr, nl))
        else:
            out.append((_withheld(body[:at], False, body[at:]), cr, nl))
            counts['comments'] += 1
    return out


def _groups(lines, cont):
    group = []
    for line in lines:
        group.append(line)
        if not (cont and _continues(line[0], line[1])):
            yield group
            group = []
    if group:
        yield group


def _hba_lines(lines, counts, cont, marked):
    out = []
    for group in _groups(lines, cont):
        new, quoted, in_comment = [], False, False
        for k, (body, cr, nl) in enumerate(group):
            more = k < len(group) - 1 or (cont and _continues(body, cr))   # a last line may continue into nothing
            if in_comment:                               # a continued comment: the whole line is comment text
                lead = body[:len(body) - len(body.lstrip())]
                new.append((_withheld(lead, more, body[len(lead):]), cr, nl))
                counts['comments'] += 1
                continue
            at, quoted = _hba_comment(body, quoted)
            if at is None:
                new.append((body, cr, nl))
            elif _blank_comment(body[at:]) and not more:
                new.append((body, cr, nl))
            else:
                new.append((_withheld(body[:at], more, body[at:]), cr, nl))
                counts['comments'] += 1
                in_comment = more
        if quoted:                                       # an unterminated field: the group becomes one marked record
            new = [(_marked(body, UNPARSEABLE_MARK if k == 0 else '')
                    + (' \\' if k < len(group) - 1 or (cont and _continues(body, cr)) else ''), cr, nl)
                   for k, (body, cr, nl) in enumerate(group)]
            counts['lines'] += 1
            marked.update(range(len(out), len(out) + len(group)))
        out.extend(new)
    return out


def _unknown_lines(lines, counts):
    out, carry = [], False
    for body, cr, nl in lines:
        stripped = body.lstrip()
        more = _continues(body, cr)
        if carry:
            out.append((_withheld('', more), cr, nl))
            counts['comments'] += 1
        elif not any(c in body for c in '#\'"'):
            out.append((body, cr, nl))
        elif stripped.startswith('#'):
            if _blank_comment(stripped) and not more:
                out.append((body, cr, nl))
            else:
                out.append((_withheld(body[:len(body) - len(stripped)], more), cr, nl))
                counts['comments'] += 1
        else:
            out.append((_withheld('', more), cr, nl))
            counts['lines'] += 1
        carry = (carry or stripped.startswith('#') or (any(c in body for c in '#\'"'))) and more
    return out


def withhold_config(data, grammar, *, continuation=True, counts=None, marked=None):
    """One configuration file's bytes with its comment text withheld (module docstring). `grammar` is 'conf', 'hba',
    'ident', 'plain' or 'unknown'. `marked`, when given, receives the 0-based numbers of the lines replaced by the
    unparseable-line marker. Never raises on any input; whether derive.py reads the result as it read the input is
    checked by `withhold_files`."""
    counts = counts if counts is not None else empty_counts()
    marked = marked if marked is not None else set()
    lines = _split(data)
    if grammar == 'conf':
        new = _conf_lines(lines, counts, marked)
    elif grammar in ('hba', 'ident', 'plain'):
        new = _hba_lines(lines, counts, continuation, marked)
    else:
        new = _unknown_lines(lines, counts)
    return _join(new)


# ---------- what derive.py reads from one file ----------
def hba_reading(data, cont):
    """derive.py parse_hba's reading of one file: [(start line, tokens)] per logical line that has tokens, with the
    tokens of a line derive.py counts as a malformed record replaced by ('<malformed record>',): derive.py keeps only
    the error `<file>:<start> malformed record` from such a line, so any two such lines read the same."""
    out = []
    for start, tokens in _hba_logical(data, cont):
        kind = tokens[0]
        if kind not in INCLUDES and (kind not in HBA_TYPES or len(tokens) < (4 if kind == 'local' else 5)):
            tokens = ['<malformed record>']
        out.append((start, tuple(tokens)))
    return out


def _passline_of(data, number):
    """The 1-based physical line (PostgreSQL's numbering, lines end at '\\n') that holds derive.py's line `number`."""
    seen = 0
    for n, (body, cr, nl) in enumerate(_split(data), 1):
        seen += len((body + cr + ('\n' if nl else '')).splitlines()) or 1
        if seen >= number:
            return n
    return max(1, len(_split(data)))


def _first_difference(a, b):
    for x, y in zip(a, b):
        if x != y:
            return min(x[0], y[0])
    rest = a[len(b):] or b[len(a):]
    return rest[0][0]


def _check_reading(name, grammars_reached, before, after, cont, marked, unknown=False):
    """`bad_input` when derive.py would read `after` differently from `before` in any grammar that reaches the file.
    `unknown`: no include reaches the file by a path the pass can follow (refutation 004, WH-3), so both grammars'
    readings are held."""
    both = len(grammars_reached & {'conf', 'hba'}) > 1
    for grammar in sorted({'conf', 'hba'} if unknown else grammars_reached & {'conf', 'hba'}):
        if grammar == 'conf':
            a, b = conf_reading(before), conf_reading(after)
        else:
            a, b = hba_reading(before, cont), hba_reading(after, cont)
        if a == b:
            continue
        line = _passline_of(before, _first_difference(a, b))
        near = ''.join(b for b, _, _ in _split(before)[max(0, line - 2):line])
        if line - 1 in marked:
            why = ('is a line PostgreSQL cannot parse (an unclosed quote), and the check would read it as a setting or '
                   'a rule. Fix that line, then run again')
        elif both:
            why = ('belongs to a file that both postgresql.conf and pg_hba.conf include, and its comment cannot be '
                   'withheld so that both read it as before. Include the file from one of them only, then run again')
        elif unknown:
            why = ('belongs to a file no include in postgresql.conf or pg_hba.conf reaches by a path the check can '
                   'follow, so its grammar is not known, and its text cannot be withheld without changing what the '
                   'check could read from it. Include the file by a plain relative path, or leave it out of the '
                   'upload, then run again')
        elif _BREAK.search(near):
            why = ('holds a comment with a carriage return, vertical tab, form feed or Unicode line separator in it; '
                   'the check would read the text after that character as a separate line, so the comment cannot be '
                   'withheld without changing what the check reads. Remove that character, then run again')
        else:
            why = ('cannot have its comment withheld without changing what the check reads from the file. Check the '
                   'line, then run again')
        raise Refusal('bad_input', 'line %d of %s %s; nothing was sent' % (line, name, why), path=name, line=line,
                      malformation=malformation('reading_changed', file=name, line=line))


# ---------- SQL expressions ----------
def _identish(c):
    return c.isalnum() or c in '_$'


def _sql_pieces(text):
    """[(is_literal, text)] for an SQL expression; _Unsafe when it cannot be tokenised safely."""
    pieces, i, seg, n = [], 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':                                      # a quoted identifier: kept, but skipped as a unit
            j = i + 1
            while True:
                k = text.find('"', j)
                if k < 0:
                    raise _Unsafe('unterminated identifier')
                if text[k + 1:k + 2] == '"':
                    j = k + 2
                    continue
                break
            i = k + 1
            continue
        if text.startswith('--', i) or text.startswith('/*', i):
            raise _Unsafe('comment')
        if c == "'":
            start, escapes = i, False
            if i >= 1 and text[i - 1] in 'eEbBxXnN' and (i < 2 or not _identish(text[i - 2])):
                start, escapes = i - 1, text[i - 1] in 'eE'
            elif i >= 2 and text[i - 2:i] in ('U&', 'u&') and (i < 3 or not _identish(text[i - 3])):
                start = i - 2
            j = i + 1
            while True:
                if j >= n:
                    raise _Unsafe('unterminated literal')
                ch = text[j]
                if escapes and ch == '\\':
                    j += 2
                    continue
                if ch == "'":
                    if text[j + 1:j + 2] == "'":
                        j += 2
                        continue
                    break
                j += 1
            if start > seg:
                pieces.append((False, text[seg:start]))
            pieces.append((True, text[start:j + 1]))
            i = seg = j + 1
            continue
        if c == '$' and (i == 0 or not _identish(text[i - 1])):
            m = _DOLLAR.match(text, i)
            if m:
                tag = m.group(0)
                k = text.find(tag, m.end())
                if k < 0:
                    raise _Unsafe('unterminated dollar quote')
                if i > seg:
                    pieces.append((False, text[seg:i]))
                pieces.append((True, text[i:k + len(tag)]))
                i = seg = k + len(tag)
                continue
        i += 1
    if seg < n:
        pieces.append((False, text[seg:]))
    return pieces


def _norm_sql(text):
    """derive.py norm_sql."""
    return _WS.sub(' ', str(text).strip().strip('()')).strip().lower()


class Literals:
    """The numbering of one upload's withheld literals and expressions (module docstring)."""

    def __init__(self):
        self.numbers = {}

    def mark(self, key):
        if key not in self.numbers:
            self.numbers[key] = len(self.numbers) + 1
        return LITERAL_MARK % self.numbers[key]


def _setting_call(before):
    """Whether `before` ends in an open `current_setting(` or `pg_catalog.current_setting(` call, not one qualified by
    another schema: a qualifier dot written with spaces before it still names another schema (refutation r3 HIGH-1)."""
    m = _SETTING_CALL.search(before)
    return bool(m) and not before[:m.start()].rstrip().endswith('.')


def withhold_sql(text, literals, counts, exact=False):
    """An SQL expression with every string literal but a `current_setting(` setting name withheld; the whole expression
    as one marker when it cannot be tokenised safely. Never raises. With `exact` (a storage.objects policy, refutation
    7043), each literal is numbered by its exact text, apart from the normalised key, so a bucket id matches a declared
    bucket only when byte-identical."""
    if not isinstance(text, str):
        counts['expressions'] += 1
        return literals.mark('value:' + json.dumps(text, sort_keys=True, default=repr))
    try:
        pieces = _sql_pieces(text)
    except _Unsafe:
        counts['expressions'] += 1
        return literals.mark('expr:' + _norm_sql(text))
    out = []
    for is_literal, piece in pieces:
        if is_literal and piece.startswith("'") and out and _setting_call(out[-1]):
            out.append(piece)                     # issue #2551: a current_setting name is not a customer value
        elif is_literal:
            counts['literals'] += 1
            out.append(literals.mark(('exact:' + piece) if exact else ('lit:' + _WS.sub(' ', piece).lower())))
        else:
            out.append(piece)
    return ''.join(out)


def _dump(doc, name):
    """The frozen collector's JSON style (collect_pg.py dump); `bad_input` for a string that is not valid Unicode (a
    lone surrogate escape), which cannot be written back (refutation 003, B3)."""
    try:
        return (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    except UnicodeEncodeError:
        raise Refusal('bad_input', '%s holds a string that is not valid Unicode (a lone surrogate escape), so its SQL '
                      'expressions could not be written back with their literals withheld; nothing was sent' % name,
                      path=name, malformation=malformation('json_unicode', file=name)) from None


def _load(files, name):
    try:
        return parse_json(bytes(files[name]))
    except Refusal:
        raise Refusal('bad_input', '%s is not valid JSON, so its SQL expressions could not be checked for string '
                      'literals; nothing was sent' % name, path=name,
                      malformation=malformation('json_file', file=name)) from None


def _withhold_json(files, literals, counts):
    out = {}
    if SNAPSHOT in files:
        doc, changed = _load(files, SNAPSHOT), False
        rows = doc.get('policies') if isinstance(doc, dict) else None
        for row in rows if isinstance(rows, list) else ():
            if not isinstance(row, dict):
                continue
            storage = row.get('schema') == 'storage' and row.get('polrelid') == 'objects'
            for key in POLICY_FIELDS:
                if row.get(key) is not None:
                    new = withhold_sql(row[key], literals, counts, exact=storage)
                    if new != row[key]:
                        row[key], changed = new, True
        if changed:
            out[SNAPSHOT] = _dump(doc, SNAPSHOT)
    if DECLARATION in files:
        doc, changed = _load(files, DECLARATION), False
        if isinstance(doc, dict) and doc.get('declared_predicate') is not None:
            new = withhold_sql(doc['declared_predicate'], literals, counts)
            if new != doc['declared_predicate']:
                doc['declared_predicate'], changed = new, True
        supa = doc.get('supabase') if isinstance(doc, dict) else None
        tenant = supa.get('tenant') if isinstance(supa, dict) else None
        if isinstance(tenant, dict) and isinstance(tenant.get('caller'), str):
            # tenant-key-001: the declared caller-tenant expression, numbered as the non-storage policies are
            new = withhold_sql(tenant['caller'], literals, counts)
            if new != tenant['caller']:
                tenant['caller'], changed = new, True
        for key in SUPABASE_BUCKET_KEYS if isinstance(supa, dict) else ():
            if isinstance(supa.get(key), list):
                supa[key] = [bucket_mark(b, literals, counts) if isinstance(b, str) else b for b in supa[key]]
                changed = True
        if changed:
            out[DECLARATION] = _dump(doc, DECLARATION)
    return out


#: supabase-profile-001 (refutation 6938 HIGH-2): the declared bucket names, compared by the checker with the bucket_id
#: literals of the storage.objects policies, which this pass withholds
SUPABASE_BUCKET_KEYS = ('buckets', 'buckets_without_policy')


def bucket_mark(name, literals, counts):
    """A declared bucket name as the number its literal `'name'` takes in this upload's numbering, without the quotes
    (`<withheld literal N>`): a storage.objects policy's `bucket_id = 'name'` reads `bucket_id = '<withheld literal N>'`,
    so the checker compares the two by number and never sees the name. Both are keyed by their exact text (refutation
    7043): ids differing in case or spacing take different numbers."""
    counts['literals'] += 1
    return literals.mark("exact:'%s'" % name.replace("'", "''"))[1:-1]



def express_path_allowed(rel):
    """A checkout-relative path eligible for the Express input and detection passes."""
    if not isinstance(rel, str) or len(EXPRESS_REPOSITORY_PREFIX) + len(rel) > MAX_NAME:
        return False
    if not _EXPRESS_PATH.fullmatch(rel):
        return False
    return javascript_path_allowed(rel)


def javascript_path_allowed(rel):
    lower = rel.lower()
    parts = lower.split('/')
    return (
        not any(term in '/' + lower for term in _EXPRESS_DENIED_FRAGMENTS)
        and not _EXPRESS_EXCLUDED_DIRS.intersection(parts[:-1])
        and parts[-1].rsplit('.', 1)[0] not in _EXPRESS_EXCLUDED_STEMS
        and not _EXPRESS_SECRET_MARK.search(rel)
    )


def express_inventory_omission(rel):
    """Whether screening a tracked name would hide source or package input from the Express reader."""
    candidate = rel.endswith(EXPRESS_SOURCE_SUFFIXES) or rel.rsplit('/', 1)[-1] in EXPRESS_PACKAGE_FILES
    return candidate and not express_path_allowed(rel)


def express_repository_kind(rel):
    """The Express snapshot's selected files, after the checkout path rails."""
    if not express_path_allowed(rel):
        return None
    if rel.endswith(EXPRESS_SOURCE_SUFFIXES):
        return 'source'
    if rel.rsplit('/', 1)[-1] in EXPRESS_PACKAGE_FILES:
        return 'package'


def _express_credential_text(text):
    if _EXPRESS_SECRET_MARK.search(text):
        return True
    for match in _EXPRESS_URL.finditer(text):
        tail = match.group().split('//', 1)[1]
        authority = re.split(r'[/#?]', tail, maxsplit=1)[0]
        if _express_userinfo_credential(authority, filled_by_literal(text, match.end())) \
                or _EXPRESS_SECRET_QUERY.search(tail):
            return True
    return False


def _express_userinfo_credential(authority, filled=False):
    """A URL's user information carries a credential when it is longer than TEMPLATED_MAX characters, holds a password
    other than a mask (***, xxxxxx), or has a user part shaped like an access token: 16 or more characters with a digit,
    both letter cases, or only hex digits. A plain account name (postgres@, git@, guest@) is not a secret, and a bare
    template reference ({name}, ${name}, %s) is filled in at run time, so neither counts; a reference with a default
    (${NAME:-value}) keeps the default, which counts as a password."""
    userinfo, at, _host = authority.rpartition('@')
    if not at:
        return False
    if len(userinfo) > TEMPLATED_MAX:
        return True
    user, colon, password = untemplated(userinfo).partition(':')
    if password and not _MASKED_PASSWORD.fullmatch(password):
        return True
    if filled and ':' in userinfo and userinfo.partition(':')[2]:
        return True                      # the password's template is filled by a string literal on the same line
    return len(user) >= 16 and (any(c.isdigit() for c in user) or (user.lower() != user and user.upper() != user)
                                or all(c in _HEX_DIGITS for c in user))


def _express_json_credentials(doc):
    """Read decoded strings and sensitive field names even when JSON uses escapes."""
    todo = [doc]
    while todo:
        item = todo.pop()
        if isinstance(item, str):
            if _express_credential_text(item):
                return True
        elif isinstance(item, list):
            todo.extend(item)
        elif isinstance(item, dict):
            if any(isinstance(value, str) and value and _EXPRESS_SECRET_NAME.fullmatch(key)
                   for key, value in item.items()):
                return True
            todo.extend(item)
            todo.extend(item.values())
    return False


def check_express_file(name, data, kind_of=express_repository_kind):
    """Refuse disallowed paths and recognizable credential material before any upload."""
    kind = None
    if name.startswith(EXPRESS_REPOSITORY_PREFIX):
        kind = kind_of(name[len(EXPRESS_REPOSITORY_PREFIX):])
        if kind is None and name != EXPRESS_REPOSITORY_PREFIX + 'declaration.json':
            raise Refusal('bad_input', 'the Express input contains a repository path outside the allowed file set')
    elif (name not in (DECLARATION, 'raw/REPOSITORY.json')
          and not (kind_of is not express_repository_kind and name == 'raw/NEXTJS-ROOTS.json')):
        raise Refusal('bad_input', 'the Express input contains a file outside the allowed file set')
    try:
        text = bytes(data).decode('utf-8')
    except UnicodeDecodeError:
        raise Refusal('bad_input', 'the Express input is not UTF-8', path=name) from None
    credential = _express_credential_text(text) or bool(_EXPRESS_SECRET_LITERAL.search(text))
    if kind != 'source':
        try:
            doc = parse_json(data)
        except Refusal as error:
            raise Refusal(error.outcome, 'the Express metadata could not be read as bounded JSON', path=name) from None
        credential = credential or _express_json_credentials(doc)
        if not isinstance(doc, dict):
            raise Refusal('bad_input', 'the Express metadata must be a JSON object', path=name)
        if name == 'raw/REPOSITORY.json' and isinstance(doc.get('files'), list):
            for row in doc['files']:
                if isinstance(row, dict) and isinstance(row.get('path'), str):
                    rel = row['path']
                    if kind_of(rel) is None and rel != 'declaration.json':
                        raise Refusal('bad_input', 'the Express manifest names a path outside the allowed file set')
    if credential:
        raise Refusal('bad_input', 'possible embedded credential material in the Express input. Remove it before '
                      'retrying', path=name)


# ---------- the pass ----------
def covers(profile):
    """True when the profile's input allow-list (a loaded row, or the client's allow-list from the API listing: both
    have `required` and `optional` rules with `matches`) names a PostgreSQL file of its own: one of the top-level files
    of serve/faithful.py `TOP`, or the catalog snapshot (REFUTATION-SERVE-013 B-1), so the pass applies (module
    docstring, serve-013). Of the two JSON files whose SQL literals the pass withholds (raw/catalog_snapshot.json,
    raw/declaration.json), only the snapshot decides: raw/declaration.json is a name the python-auth-declared-model
    row requires too, and its bundle holds Python source, not PostgreSQL configuration (issue #236, REG-007). The
    decision is the profile's, by the files only PostgreSQL rows list, never by a name another profile shares."""
    rules = tuple(profile.required) + tuple(profile.optional)
    names = [name for name, _ in TOP] + [SNAPSHOT]
    return any(rule.matches(name) for name in names for rule in rules)


def withhold_files(files, covered=True, literals=None):
    """(files with comment text and SQL literals withheld, counts). The input mapping is not changed. `bad_input` when
    derive.py would read any configuration file differently after the pass, and `collector_refused` when a line the
    frozen collector withheld whole may hide a rule or setting (serve/faithful.py `check`, the server's own check, run
    here on the collector's bytes before anything else; module docstring). With `covered` false (a profile whose inputs
    name no PostgreSQL file, `covers`) the files are returned byte for byte and the counts cover no file."""
    counts = empty_counts()
    new = {name: bytes(data) for name, data in files.items()}
    if not covered:                                              # serve-013: nothing here is a PostgreSQL input
        counts[FILES_KEY] = 0
        return new, counts
    faithful.check(new, as_collected=True)
    counts['not_observed'] = len(faithful.markers.scan(new))   # RF-28 markers: kept byte for byte, never a comment
    cont = faithful.check_continuation(new)     # a backslash then blanks: refused before anything is withheld
    reach = _reach(new, cont)
    read = grammars(new, cont)
    counts[FILES_KEY] = len(read) + sum(1 for n in (SNAPSHOT, DECLARATION) if n in new)   # serve-013: files covered
    for name, grammar in sorted(read.items()):
        reached = reach.get(name, set())
        base = new[name]
        marked = set()
        out = withhold_config(base, grammar, continuation=cont, counts=counts, marked=marked)
        _check_reading(name, reached, base, out, cont, marked, unknown=grammar == 'unknown')
        new[name] = out
    new.update(_withhold_json(new, Literals() if literals is None else literals, counts))
    return new, counts


def apply(collected, profile=None):
    """Withhold in a `bundle.Collected` in place; returns it with `withheld` set to the counts. This is the runner's one
    entry to the pass (api and local mode; a connection or an artefacts directory): before any byte changes, the
    collector's REDACTION-MANIFEST.json (`collected.records`, never uploaded) must bind its sidecar to the bytes as
    collected for every file in which a collector marker may hide a rule or setting (serve/faithful.py `check_binding`,
    refutation 005, WH-4); then `withhold_files` runs the count, reason and location checks and the pass. `profile` is
    the allow-list the bundle was read under; the pass and the binding apply only when it `covers` PostgreSQL inputs
    (serve-013). None keeps the pass on, as before."""
    from action import nextjs_collect
    if getattr(profile, 'id', None) in (EXPRESS_PROFILE, nextjs_collect.PROFILE):
        kind = nextjs_collect.repository_kind if profile.id == nextjs_collect.PROFILE else express_repository_kind
        for name, data in collected.files.items():
            check_express_file(name, data, kind)
        collected.literals = None
        collected.withheld = dict(empty_counts(), **{FILES_KEY: 0, _EXPRESS_CHECKED: len(collected.files)})
        return collected
    covered = True if profile is None else covers(profile)
    if covered:
        faithful.check_binding(collected.files, (collected.records or {}).get(faithful.MANIFEST))
    collected.literals = Literals() if covered else None     # issue #2928: `with_declaration` numbers in this pass
    collected.files, collected.withheld = withhold_files(collected.files, covered=covered, literals=collected.literals)
    return collected


def with_declaration(collected, data):
    """Issue #2928: (the files of `collected`, already through `apply`, plus raw/declaration.json = `data`, counts). The
    declaration's `declared_predicate` literals are withheld continuing that pass's numbering, so a literal the
    snapshot also holds reads the snapshot's own marker (as one pass over both gives, `action.collect._gather`); the
    other files are not passed over again. With no numbering from that pass (a profile `covers` rejects, or a bundle
    that never passed through `apply`) the literals are withheld in a fresh numbering, as `withhold_files` withholds
    JSON whatever the profile: the declaration's bytes are never returned unwithheld. `collected` is not changed."""
    counts = dict(empty_counts(), **(collected.withheld or {}))
    files = dict(collected.files, **{DECLARATION: bytes(data)})
    lits = getattr(collected, 'literals', None)
    counts[FILES_KEY] = counts.get(FILES_KEY, 0) + 1
    files.update(_withhold_json({DECLARATION: files[DECLARATION]}, Literals() if lits is None else lits, counts))
    return files, counts


def _n(count, one, many):
    return '%d %s' % (count, one if count == 1 else many)


def describe(counts):
    """One plain sentence, counts only. A bundle in which the pass covered no file (serve-013: the HTTP profile's
    response heads carry no configuration comments or SQL literals) says so rather than counting zero of each; counts
    recorded before `files` existed read as before."""
    c = dict(empty_counts(), **(counts or {}))
    if _EXPRESS_CHECKED in c:
        return ('The runner screened %s for prohibited paths and recognized credential material. '
                'The accepted input bytes were kept as written.'
                % _n(c[_EXPRESS_CHECKED], 'Express input file', 'Express input files'))
    if (counts or {}).get(FILES_KEY) == 0 and not any(c[k] for k in COUNT_KEYS):
        return ('Withheld in the runner before anything was sent: nothing to withhold — the withholding pass covers '
                'PostgreSQL configuration and pg_hba files and the SQL literals in the catalog snapshot and the '
                'declaration, and this profile\'s inputs name none of them.')
    text = ('Withheld in the runner before anything was sent: %s and %s.'
            % (_n(c['comments'], 'configuration comment', 'configuration comments'),
               _n(c['literals'], 'string literal in SQL expressions', 'string literals in SQL expressions')))
    extra = []
    if c['expressions']:
        extra.append(_n(c['expressions'], 'SQL expression', 'SQL expressions') + ' withheld whole')
    if c['lines']:
        extra.append(_n(c['lines'], 'configuration line', 'configuration lines') + ' PostgreSQL cannot parse, kept '
                     'as a marked unparseable line')
    if c['not_observed']:
        extra.append(_n(c['not_observed'], 'rule or setting line', 'rule or setting lines') + ' the collector '
                     'withheld, kept as its marker and read as not observed')
    if extra:
        text += ' Also: %s.' % '; '.join(extra)
    return text


def summary_markdown(counts):
    return '\n### Withheld in the runner\n\n%s\n' % describe(counts)

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.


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
