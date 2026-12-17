"""The secret-pattern registry (issue #1819): the one place serve/ and action/ compile a pattern for Assure's own API
key. Standard library only, so the public Action tree ships it (action/client.py imports it; action/build_dist.py
follows the import).

- `KEY_RE`: an Assure API key, `asr_<8 hex key id>_<43 url-safe base64 characters>`; group 1 is the key id, group 2 the
  secret. serve/keys.py authenticates with it and action/client.py checks the key a token exchange returns with it.
- `KEY_PREFIX_RE`: the key-shaped prefix `asr_<8 hex>_` alone; action/source_contract.py refuses a contract value that
  holds it.
- `PATTERNS`: name -> compiled pattern for the secrets `screen` looks for in free text.
- `screen(text)`: the names of the `PATTERNS` that occur in `text`, in `PATTERNS` order; `()` for none. A name, never
  the matched value.
- `untemplated(text)`: `text` with its bare template references ({name}, ${name}, {{ name }}, %s) removed; a
  connection URI whose password is only such references is filled in at run time. A field that carries a default
  (${NAME:-value}, `||'value'`, os.getenv('NAME', 'value'), `|default('value')`) is kept, since the default is a
  literal that may be the password.

The module is named after what it holds; it imports the standard library's `secrets` nowhere, and the modules that
need both read this one as `serve.secrets` (an absolute `import secrets` still names the standard library's).
"""
from __future__ import annotations

import math
import re

KEY_RE = re.compile(r'asr_([0-9a-f]{8})_([A-Za-z0-9_-]{43})')
KEY_PREFIX_RE = re.compile(r'asr_[0-9a-f]{8}_')
PATTERNS = {'assure_key': KEY_RE}


def screen(text):
    """The names of the PATTERNS found in `text` (a str; anything else is the TypeError `re` raises), in PATTERNS order;
    `()` when none is found."""
    return tuple(name for name, rx in PATTERNS.items() if rx.search(text))


_D5 = '-' * 5
_PRIVATE_KEY_RE = re.compile(_D5 + r'BEGIN (?:[A-Z0-9]{1,20} ){0,3}' + 'PRIVATE' + ' ' + 'KEY' + r'(?: BLOCK)?' + _D5)
_TOKEN_PARTS = (('gh' + '[pousr]_', '[A-Za-z0-9]{36,255}'), ('github' + '_pat_', '[A-Za-z0-9_]{22,255}'),
                ('(?:AK' + 'IA|AS' + 'IA)', '[0-9A-Z]{16}'), ('xox' + '[abprs]-', '[A-Za-z0-9-]{10,200}'),
                ('sk' + '-ant-', '[A-Za-z0-9_-]{20,300}'), ('sk' + '-or-v1-', '[0-9a-f]{32,128}'),
                ('sk' + '-(?:proj-)?', '[A-Za-z0-9_-]{20,300}'), ('(?:sk|rk)' + '_(?:live|test)_', '[A-Za-z0-9]{16,200}'),
                ('AI' + 'za', '[0-9A-Za-z_-]{35}'), ('gl' + 'pat-', '[A-Za-z0-9_-]{20,200}'))
_TOKEN_RE = re.compile(r'(?<![A-Za-z0-9_-])(?:' + '|'.join(p + b for p, b in _TOKEN_PARTS) + r')(?![A-Za-z0-9_-])')
_SECRET_NAMES = ('password', 'passwd', 'pwd', 'passphrase', 'secret', 'token', 'apikey', 'api_key', 'accesskey',
                 'access_key', 'privatekey', 'private_key', 'clientsecret', 'client_secret', 'credential')
_ASSIGNMENT_RE = re.compile(r'(?<![A-Za-z0-9_.-])(?P<name>[A-Za-z_][A-Za-z0-9_.-]{0,63})["\']?[ \t]{0,8}'
                            r'(?::=|=>|=|:)[ \t]{0,8}(?P<q>["\'`]?)(?P<val>[^\s"\'`,;]{12,512})')
_URI_PASSWORD_RE = re.compile(r'(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]{0,30}://[^:/\s@]{0,128}:(?P<pw>[^@/\s]{1,256})@')
_PLACEHOLDER_RE = re.compile(r'\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|<[^>]{1,64}>|\*{3,}|x{6,}|X{6,}|\[REDACTED:[a-z_]+\]')
# A bare reference that code fills in at run time: a Jinja or Mustache field ({{ name }}), a JavaScript template or
# shell expansion (${name}, ${a.b}), an f-string or str.format field ({name}, {0}, {}, {a.b[0]!r}), a printf field (%s,
# %(name)s). Only a name, never an expression: a default, a call or a filter keeps its literal text. No repeated part
# can match a brace or the character that ends it, so one pass is linear.
TEMPLATE_FIELD_RE = re.compile(r'\{\{[ \t]*[A-Za-z_][\w.]*[ \t]*\}\}|\$\{[A-Za-z_][\w.]*\}'
                               r'|\{(?:(?:[A-Za-z_][\w.]*|\d+)(?:\[(?:\d+|\x27\w+\x27|"\w+")\])*(?:![rsa])?)?\}'
                               r'|%(?:\([A-Za-z_]\w*\))?s')
TEMPLATED_MAX = 256                     # untemplated leaves longer text as it is; the URI password groups stop at 256


def untemplated(text):
    """`text` with every bare template reference removed, in one pass; '' when it holds nothing else. Text longer than
    TEMPLATED_MAX characters is returned unchanged."""
    if len(text) > TEMPLATED_MAX:
        return text
    return TEMPLATE_FIELD_RE.sub('', text)


# A template whose field is filled on the same line by a string literal ('...%s...' % "lit", '{}'.format("lit")):
# the literal is the password, and it counts as one.
_FILLED_BY_LITERAL_RE = re.compile(r'["\'`][ \t]*(?:%[ \t]*\(?[ \t]*["\']|\.format[ \t]*\([ \t]*(?:\w+[ \t]*=[ \t]*)?["\'])')
FILLED_SCAN_MAX = 1024                 # how far past the URL the same line is read for a literal fill


def filled_by_literal(text, pos):
    """True when the line of `text` from `pos` (a URL's end) fills a template with a string literal."""
    end = text.find('\n', pos, pos + FILLED_SCAN_MAX)
    return bool(_FILLED_BY_LITERAL_RE.search(text, pos, end if end >= 0 else min(len(text), pos + FILLED_SCAN_MAX)))


def uri_password_counts(password, text, end):
    """A URI password other than a placeholder counts when it keeps literal text once its bare template references are
    removed, or when its references are filled by a string literal on the same line."""
    if _PLACEHOLDER_RE.fullmatch(password):
        return False
    return bool(untemplated(password)) or filled_by_literal(text, end)


def _entropy(text):
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(text))
    return -sum(c / n * math.log2(c / n) for c in counts.values()) if text else 0.0


def secret_kind(text):
    """(line, kind) of the first secret in `text`, or None. Kinds: private_key, key_prefix, assignment,
    uri_password; never the value."""
    for kind, rx in (('private_key', _PRIVATE_KEY_RE), ('key_prefix', _TOKEN_RE)):
        m = rx.search(text)
        if m:
            return text.count('\n', 0, m.start()) + 1, kind
    for m in _URI_PASSWORD_RE.finditer(text):
        if uri_password_counts(m.group('pw'), text, m.end()):
            return text.count('\n', 0, m.start()) + 1, 'uri_password'
    for m in _ASSIGNMENT_RE.finditer(text):
        name = m.group('name').lower().replace('-', '_')
        flat = name.replace('_', '').replace('.', '')
        val = m.group('val')
        if not any(k in name or k.replace('_', '') in flat for k in _SECRET_NAMES):
            continue
        if _PLACEHOLDER_RE.fullmatch(val) or val.startswith(('$', '%(', '{{')) or any(c in val for c in '()[]{}<>'):
            continue                                  # a placeholder or code (a call, an index, a template)
        if _entropy(val) >= 3.0 and any(c.isdigit() for c in val) and any(c.isalpha() for c in val):
            return text.count('\n', 0, m.start()) + 1, 'assignment'
    return None
