"""The job summary (Markdown) and GitHub annotations for a verdict envelope, and the summary for a failure envelope.

Wording rules (INTERFACE-CONTRACT-OB-001 section 5) bind: vacuous is never shown as holds; deviates is never called a
failure; non-verdict statuses are never shown as satisfied; a result with no verdict reads "No verdicts"; an input-integrity
gate (a0) reads "No reading: input integrity". Words only: no tick, cross or coloured symbol. Every string that could
derive from customer input is bounded to 300 characters and escaped for Markdown and HTML, and a URL, `www.` name or
e-mail address in it is shown as a code span, so it never becomes a clickable link; annotation messages and properties
are escaped per the workflow-command rules so that no value can start a new command.

A row's reason follows its status text in brackets only when it differs from that text.

`not_observed_lines` (the RF-28 collector's withheld lines) are listed under "Not observed: lines the collector
withheld", one line each: `not observed: <file> line <N> (<reason in plain words>)`. A failure envelope whose detail
carries a malformation (serve/outcomes.py) adds one line naming its kind, file, line, field and expected form.

The policy line states the run's exit in plain words from `policy.reason`: `policy_met`, `policy_failed`, `no_verdict`
("No verdicts: nothing was checked, so the job stops with exit 3."), `input_integrity`, `machines_refused` or `never`.

The first line says how many machines were read and how many were refused, then the outcome (DIRECTOR_DIRECTION-057 item
3; coordination 1591): "## Assure: 5 of 8 machines read, 3 refused. Readings", or "No machine could be read (8 refused)"
when none was. `machines_line(envelope)` gives that phrase (the Action's stdout line uses it too), or None for an
envelope without `machines` (an older server), whose headline is unchanged. Each refused machine is listed with its
reason. An inferred set (`source: inferred`) says so in the first line, in the Action's stdout line, and in a note
printed whether or not a machine was refused (refutation-007 G3).

An envelope whose profile is scoped by another unit (`scope_observed`, serve/envelope.py) leads with that scope:
`first_line(envelope)` is "1 of 2 endpoints observed, 1 refused; 5 of 5 machines read, none refused", with "(accepted
scope reduced)" after the scope phrase when a unit was removed from the accepted scope; each refused unit is listed
under "<Label> not <verb>" with its reason, and the policy reason `scope_refused` has its own plain line. For a
machine-scoped envelope `first_line` is `machines_line`, unchanged.

SELFHOSTED-001 (the self-hosted lab run, 5 Oct 2026):
- A reason the checker writes as a bound comparison, "domain bound exceeded (users 5 > 6 or databases 4 > 3)", prints
  every comparison, true or false. The checker's text is shown unchanged; a serving-side gloss follows it, naming only
  the bounds actually exceeded: "in plain words: domain bound exceeded: databases 4 (cap 3)" (`bound_gloss`).
- A `fails` row whose reason is empty (the declared profile's rows) shows its witness from the envelope's `readings`
  (`witnesses` or `witness` of that obligation), bounded and escaped like any reason (`witness_text`).
- A failure page names a check only when the check reached the server: the server's check id came back in
  `detail.check_id`. A refusal in the runner before anything was sent reads "No check was sent."; an `api_unreachable`
  or `api_error` with no check id from the server reads "No check id came back from the API." (`check_line`).

Refutation-010 (5 Oct 2026):
- G1: a typed refusal the API answered without a check id (the client marks it `detail.answered`) reads "The API
  refused the request before a check started; the collected files were sent and not kept." The upload left the
  runner, so "No check was sent." is kept for refusals raised in the runner.
- Round 2 G1: the client marks which request the API answered (`detail.answered`: 'profiles', 'check' or 'poll').
  A refusal of `GET /v1/profiles`, which comes before anything is collected (a wrong or revoked key, a rate limit),
  reads "The API refused the request for the profile list before anything was collected; nothing from your system
  was sent."; a refused poll reads "Check <id>. The check was sent; the API refused the poll for its result."
  (`check_line`).
- F1: a `bad_input` caused by a workflow input (fail-on, allow-partial, the artefacts path, another named input) shows
  that input's next step under "What to do" (`next_step`); the envelope's `action` is unchanged.

serve-016 (DIRECTOR_DECISION-073 and Addendum 1; DESIGN-004 section 2): an envelope that carries `colour` leads with
one deterministic line in closed words (`verdict_line`), the job summary's headline, the Action's one first notice and
the subject of its log line:
- red: "red: <coverage>; <bounds>[; prove-class obligations: p (unproven: u)]; disproven: <id> — <object>, <access
  path>, <locator>" from the first of `red_findings` and its first witness ("disproven: k, first <id> — …" when k > 1
  are disproven, issue #1038); a prove-class obligation with no holds
  reads "not proven: <id> — <reason>; <action>", and a security obligation the strict preset names "unresolved by your
  choice (strict): <id> — <reason>; <action>".
- green: "green: <coverage>; <bounds>[; prove-class ...]; nothing disproven; established: h of N; not established:
  n", where N counts every obligation reading and h the holds on machines that were read (one denominator,
  REFUTATION-028 F7); with no holds (coordination 2098, item A21) "green: <coverage>; <bounds>[; prove-class ...];
  nothing could be established (0 of N obligations hold); not established: n", so a count never reads as success.
- red after REFUTATION-028 and round 2 (`decide`): a fails reading on a read machine is red whatever fail-on says; a
  status you name in fail-on also turns the reading red and sets the exit. A status chosen that is not a verdict reads
  "stopped by your choice: <status> — <id>"; a red line whose exit is 0 ends "(exit 0 by your fail-on: <words>)", and
  one whose exit 1 comes from another finding than the one it leads with ends "(exit 1 by your fail-on: <status> —
  <id>)". The yellow action for the representation case is "re-collect with the pinned collector" (2133's example);
  the summary prints the gate's reason and the file it names under it (R2-7).
- DD-073 Addendum 2: `meaning_line` gives one plain sentence per colour from a closed template, and `why_lines` one line
  per disproven or deviating obligation from its statement and the profile's consequence ("Consequence not yet stated
  for <id>." where none is given); nothing is written by a model. One line per not-established obligation follows,
  "<id> <short name>: <reason sentence>. <Action>.[ — quote USD a–b]" (`not_established_line`, issue #7160).
- yellow: "yellow: could not look: <reason>; <action>".
The coverage is "[E of F <units> <verb>; ]N of M machines read[, K refused]" (with "(inferred)" for an inferred machine
set, refutation-007 G3); the bounds "declared premises: n; version pins: <pins or none>", where an observed profile that
declares nothing reads "declared premises: none (observed profile)"; on the new core's road (readings carrying `kernel_run`) an observed profile that holds no version pin leaves the "; version pins" clause out (`_bounds_words`). Heading 2073's build notes, as REFUTATION-028
corrected them: every green line ends "not established: n — top action: <action>[ — quote USD a–b]", the action of the
most frequent reason class leaving out the representation fallback when any other class is present (N1; 2129 W2, W3) unless no machine's collection was read (issue #1208, `collection_unread`); deviates readings on read machines are their own count,
"deviations: d", never folded into not-established (N2); a prove-class obligation whose inputs could not be read reads
"not proven: <id> — input not observed" (N5); the strict preset with no obligation marked adds "strict: no obligations
marked" after the bounds (N6). The reason words and actions
are the closed table of DESIGN-004 section 2 (`REASON_WORDS`). Green reads "nothing disproven" within these bounds,
never "safe". An envelope without `colour` (an older server) renders as before. `red_findings` and `could_not_look`
are the policy's own tests (serve/envelope.py imports them), kept here because this module ships in the Action.

serve-019 (DD-071; DESIGN-004 Addendum 2): an envelope that carries `requirements` (the matcher's rows, sent only
when the check carried requirements.md text) adds "requirements: h hold, n not established[, d disproven]" to the
first line after the not-established count (`requirements_words`; before the finding on a red line; S2-1: a row that
holds on an assumed grade is counted after h under its grades, "k holds on assumed code"), one line per
requirement under the not-established list ("### Requirements: ...", then '<id> — "<sentence>" — <state> — <reason
class>[ — <locator>] — <action>[ — quote USD a–b]', `requirement_line`), "<u> of <N> requirements in requirements.md could be read." after
the meaning sentence, and one annotation per requirement that does not hold (`::error` when disproven). `decide` reads
the rows as findings (`red_findings`): a disproven requirement is a disproof with its matched obligation's witness, and
one that reads not proven binds exit 1 under every fail-on; a row whose obligation is already named is listed once.

serve-014: a claim-tree report that was not written reads one line, the same on the report page and in the Action's job
summary: "The report was withheld: <reason in plain words>." (`report_withheld_line`), from REPORT_WITHHELD for the
fallback reasons; any other reason (a typed refusal's own text) is bounded and escaped like any customer string.
A written body enters the job summary through `report_markdown`: at most REPORT_CAP characters, every line HTML-escaped
with link brackets, pipes, backticks and tildes escaped and link-shaped text as a code span, so it can carry its one
bold span and its paragraphs and nothing else; `report_page_line(url)` names the page as a code span.

The pull request comment (issue #2189; the demo-grade comment, 13 Oct 2026, `pr_comment_markdown`) labels each rule by
its requirement id and sentence, says per holding rule what was checked in the checker's own words (never the default
holds sentence), reads each rule not checked yet as one plain sentence for its reason class, and closes with what
Assure read, the profile and the commit. Its one link is the file:line of a broken rule at the commit's blob on
GitHub, built only from the Action's validated repository name, a commit id and a repository path and line; customer
text in it stays a code span.
"""
from __future__ import annotations

import ast
import contextvars
import datetime
import hashlib
import html
import json
import math
import re
import unicodedata
from types import MappingProxyType

from .outcomes import (BRIDGE_DOC_RE, OUTCOMES, REPO_PATH_RE, RETIRED_PLAN_NAMES, RULE_LINES, UNBOUND,
                       identity_required_step)
from . import pg_nextsteps
from . import outcomes as _outcomes     # BILL-STRINGS-1: PRO_CREDIT_ON_SALE, read at call time

CAP = 300
MAX_ANNOTATIONS = 50
COLLAPSE_SHARED_ACTIONS = 5     # issue #458: more rows than this sharing one next step print it once
MAX_REQUIREMENT_LINES = 256                       # serve-019: requirements.md holds at most 256 lines
REPORT_WITHHELD = {'lint_failed': 'the written text did not pass the deterministic check',
                   'writer_unavailable': 'the writer could not be reached', 'profile_unqualified': 'the writer is not yet qualified for this profile',
                   'cost_intent_not_recorded': 'Assure could not record the cost of the writer call before making it, so the writer was not called; nothing was charged',   # BILL-WIRE-1 slice 4a
                   'writer_substituted': 'another model answered in place of the qualified writer',   # serve-015
                   # serve-015 (REFUTATION-027-R2 F2): the worker's attempts are bounded; the charge is 0
                   'settlement_failed': 'the report could not be settled after three attempts; nothing was charged'}
# serve-015: why a withheld report was still charged, said on its cost line
REPORT_CHARGED_WHY = {'lint_failed': 'the writer was called; the gate refused its text',
                      'writer_substituted': 'the writer was called; another model answered'}
# serve-015: why a withheld report was charged nothing, said on its cost line whatever its charge reads
REPORT_UNCHARGED_WHY = {'settlement_failed': REPORT_WITHHELD['settlement_failed']}
_MD_SPECIAL = re.compile(r'([\\`*_\[\]|~])')   # customer text never starts a line, so # and - need no escape
REPORT_CAP = 8000
_REPORT_SPECIAL = re.compile(r'([\\`\[\]|~])')    # a written body keeps its * (one bold span) and nothing else
_CONTROL = re.compile(r'[\x00-\x1f\x7f-\x9f]')


def _clip(value, cap=CAP):
    s = '' if value is None else str(value)
    s = _CONTROL.sub(' ', s)
    return s if len(s) <= cap else s[:cap - 1] + '…'


# A URL (any scheme://), a www. name or an e-mail address: rendered as a code span, never as a link (ACTION-07).
_LINKISH = re.compile(r'(?i)\b[a-z][a-z0-9+.-]*://[^\s`<>"\']*|\bwww\.[^\s`<>"\']*'
                      r'|[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+')


def _esc_plain(s):
    return _MD_SPECIAL.sub(r'\\\1', html.escape(s, quote=True))


def _esc_line(s):
    """`esc` for a line whose parts were bounded one by one (serve-016: the verdict line): escaped, never clipped whole."""
    s = _CONTROL.sub(' ', '' if s is None else str(s))
    out, pos = [], 0
    for m in _LINKISH.finditer(s):
        out.append(_esc_plain(s[pos:m.start()]))
        out.append('`%s`' % m.group(0).replace('`', ''))
        pos = m.end()
    out.append(_esc_plain(s[pos:]))
    return ''.join(out)


def pqc_headline(status, premises, claim=None):
    if status != 'HOLDS' or not premises:
        return status
    claim = claim or {}
    theorem = claim.get('theorem')
    if (claim.get('basis') == 'theorem' and isinstance(theorem, dict)
            and isinstance(theorem.get('name'), str) and theorem['name'].strip()
            and isinstance(theorem.get('file'), str) and theorem['file'].strip()
            and re.fullmatch(r'[0-9a-f]{64}', str(theorem.get('statement_sha256', '')))):
        return 'HOLDS (proved under named premises)'
    return 'HOLDS under named premises'


def esc(value, cap=CAP):
    """Bounded (`cap`), single-line, HTML- and Markdown-escaped text; link-shaped parts become code spans."""
    s = _clip(value, cap)
    out, pos = [], 0
    for m in _LINKISH.finditer(s):
        out.append(_esc_plain(s[pos:m.start()]))
        out.append('`%s`' % m.group(0))      # a code span shows its text literally: no link, no HTML, no Markdown
        pos = m.end()
    out.append(_esc_plain(s[pos:]))
    return ''.join(out)


def label(status):
    return str(status).replace('_', ' ')


BASIS_CLAUSE = 'on %s; %d unproved item%s, listed on the proof tree page'
BASIS_JOIN = ', '
BASIS_COUNT = '%d on %s'
BASIS_UNSTATED = 'a basis not stated'
BASIS_CLAUSE_UNCOUNTED = 'on %s; unproved items not counted, listed on the proof tree page'
BASIS_UNREAD = '%d with rows not read'
LIMIT_LABEL = 'Limit'
LIMIT_BOUND = 1024
LIMIT_ITEM = '  - %s: %s'
LIMIT_NOT_SHOWN = '%d not shown'
LIMITS_HEAD = 'Limits'
LIMITS_ITEM = '- %s: %s'
from .genesis_label import LABEL as GENESIS_LABEL
HELD_LABEL = 'Held at'
HELD_PAIR = "release %s; the run was made at release %s and carried here by a read of the server's source"


def _basis_labelled(row):
    if not isinstance(row, dict) or ('basis' not in row and 'unproved' not in row):
        return False
    unproved = row.get('unproved', [])
    return not (row.get('basis') == 'theorem' and isinstance(unproved, list) and not unproved)


def _basis_shown(row):
    return _clip(row['basis'], 40) if isinstance(row.get('basis'), str) else BASIS_UNSTATED


def _basis_count(row):
    unproved = row.get('unproved', [])
    return len(unproved) if isinstance(unproved, list) else None


def _basis_words(shown, count):
    if count is None:
        return BASIS_CLAUSE_UNCOUNTED % shown
    return BASIS_CLAUSE % (shown, count, '' if count == 1 else 's')


def _genesis_carried(row):
    genesis = row.get('genesis') if isinstance(row, dict) and isinstance(row.get('basis'), str) else None
    return type(genesis) is str and bool(genesis)


def _genesis_words(carried, clause):
    return GENESIS_LABEL + (' ' + clause if clause else '') if carried else clause


def basis_clause(row):
    carried = _genesis_carried(row)
    return _genesis_words(carried, _basis_words(_basis_shown(row), _basis_count(row))
                          if carried or _basis_labelled(row) else '')


def basis_clause_of(rows):
    carried = isinstance(rows, list) and any(_genesis_carried(r) for r in rows)
    labelled = [r for r in rows if _basis_labelled(r) or _genesis_carried(r)] if isinstance(rows, list) else []
    if not labelled:
        return ''
    labelled = labelled[:1] if any(_basis_shown(r) != _basis_shown(labelled[0]) for r in labelled) else labelled
    counts = [_basis_count(r) for r in labelled]
    return _genesis_words(carried, _basis_words(_basis_shown(labelled[0]), None if None in counts else sum(counts)))


def pr_holds_basis_clause(rows):
    """Describe each supporting basis without giving one row another row's proof."""
    groups = {}
    for row in rows:
        genesis = _genesis_carried(row)
        unproved = row.get('unproved')
        conditional = genesis or (row.get('basis') == 'theorem' and bool(
            row.get('premises') or (isinstance(unproved, list) and unproved)))
        if conditional or _basis_labelled(row):
            groups.setdefault((_basis_shown(row), conditional, genesis), []).append(row)
    if not groups or (len(groups) == 1 and not next(iter(groups))[1]):
        return basis_clause_of(rows)
    parts = []
    for (basis, conditional, genesis), members in sorted(groups.items()):
        counts = [_basis_count(row) for row in members]
        words = _genesis_words(genesis, _basis_words(basis, None if None in counts else sum(counts)))
        if conditional:
            label = 'HOLDS (proved under named premises)' if len(groups) == 1 else 'Under named premises'
            words = label + '. ' + words
        parts.append(words)
    if len(parts) == 1:
        return parts[0]
    return 'Supporting readings: ' + ' / '.join(parts)


def _basis_rows(env, requirement):
    if not isinstance(requirement, dict) or not isinstance(requirement.get('matched_obligations'), list):
        return []
    return _pr_matched_rows(env, requirement)


def _basis_accounting_rows(env, requirement):
    state = requirement.get('state') if isinstance(requirement, dict) else None
    if state == 'holds' and not assumed_grades(requirement):      # S2-1: a holds's basis is a plain holds's
        return [r for r in _basis_rows(env, requirement) if r.get('status') == 'holds']
    return []


def _limit_text(value, bound=LIMIT_BOUND):
    if not isinstance(value, str) or len(value.encode('utf-8', 'surrogatepass')) > bound:
        return None
    t = format_space(_clip(value, len(value))).strip()
    return t or None


def _limits_members(rows):
    shown, not_shown = [], 0
    for r in rows:
        limits = r.get('limits') if isinstance(r, dict) else None
        if limits is None:
            continue
        if not isinstance(limits, list):
            not_shown += 1
            continue
        for x in limits:
            w = _limit_text(x.get('what')) if isinstance(x, dict) else None
            if w is None:
                not_shown += 1
            elif w not in shown:
                shown.append(w)
    return {**({'limits': shown} if shown else {}), **({'limits_not_shown': not_shown} if not_shown else {})}


def _limit_lines(item, form=LIMIT_ITEM, name=LIMIT_LABEL):
    return [form % (name, _esc_line(w)) for w in item.get('limits') or ()] + (
        [form % (name, LIMIT_NOT_SHOWN % item['limits_not_shown'])] if item.get('limits_not_shown') else [])


def _held_of(rows):
    held = []
    for r in rows:
        items = r.get('held_at') if isinstance(r, dict) else None
        if items is not None:
            held += items if isinstance(items, list) else [items]
    return held


def _held_members(held):
    pairs, not_shown = [], 0
    for x in held if isinstance(held, list) else ([] if held is None else [held]):
        if isinstance(x, dict) and (x.get('by') == 'run' or x.get('by', '') is None and x.get('from', '') is None and (
                x.get('release', 0) is None or isinstance(x.get('release'), str))):
            continue
        pair = (_limit_text(x.get('release')), _limit_text(x.get('from'))) if isinstance(x, dict) and x.get(
            'by') == 'carried' else (None, None)
        if None in pair:
            not_shown += 1
        elif pair not in pairs:
            pairs.append(pair)
    return pairs, not_shown


def _held_item(rows):
    held = _held_of(rows)
    return {'held_at': held} if held else {}


def _held_lines(held, form=LIMIT_ITEM, name=HELD_LABEL):
    pairs, not_shown = _held_members(held)
    return [form % (name, HELD_PAIR % (_esc_line(a), _esc_line(b))) for a, b in pairs] + (
        [form % (name, LIMIT_NOT_SHOWN % not_shown)] if not_shown else [])


def _held_block(items):
    lines = []
    for h in items:
        lines += _held_lines(h.get('held_at'), LIMITS_ITEM, _esc_line(_clip(
            h['requirement'] if h.get('requirement') is not None else h.get('id'))))
    return [HELD_LABEL] + lines + [''] if lines else []


def _limits_block(items):
    lines = []
    for h in items:
        lines += _limit_lines(h, LIMITS_ITEM, _esc_line(_clip(
            h['requirement'] if h.get('requirement') is not None else h.get('id'))))
    return [LIMITS_HEAD] + lines + [''] if lines else []


def _kept_with_limits(entries, bound):
    out, kept = [], 0
    for line, extra in entries:
        if len(out) + 1 + len(extra) > bound:
            break
        out += [line] + extra
        kept += 1
    return out, kept


def _basis_unread(requirement):
    return isinstance(requirement, dict) and requirement.get('matched_obligations') is not None and not isinstance(
        requirement.get('matched_obligations'), list)


#: SMALL-TRUTHS-1 item 6: a bare machine word, such as the new core's claim `reason` (answer_word, unit_not_built,
#: interpreter_form_not_read): a code, never words a customer reads
_CODE_REASON = re.compile(r'[a-z][a-z0-9_]*')


def _extra_reason(row):
    """The reason is shown beside the status text only when it adds something: for the observed profile the two are
    equal on every verdict (contract section 5), and the summary would otherwise say each one twice. A reason that is
    a bare machine word is a code, not words, and is never shown (SMALL-TRUTHS-1 item 6); the words for its class are
    on the row's not-established entry and next step."""
    reason = row.get('reason')
    return bool(reason) and str(reason) != str(row.get('status_text') or '') \
        and _CODE_REASON.fullmatch(str(reason)) is None


# The checker's bound text (assure/.../derive_observed.py): "domain bound exceeded (users 5 > 6 or databases 4 > 3)".
_BOUND_RE = re.compile(r'domain bound exceeded \(([a-z_ ]+ [0-9]+ > [0-9]+(?: or [a-z_ ]+ [0-9]+ > [0-9]+)*)\)')
_BOUND_PART_RE = re.compile(r'([a-z_ ]+?) ([0-9]+) > ([0-9]+)')


def bound_gloss(reason):
    """'in plain words: domain bound exceeded: databases 4 (cap 3)' for a checker reason that lists bound comparisons,
    naming only the bounds whose count is over the cap; None when the reason lists none or none is exceeded."""
    m = _BOUND_RE.search('' if reason is None else str(reason))
    if m is None:
        return None
    over = []
    for part in m.group(1).split(' or '):
        p = _BOUND_PART_RE.fullmatch(part.strip())
        if p and int(p.group(2)) > int(p.group(3)):
            over.append('%s %s (cap %s)' % (p.group(1).strip(), p.group(2), p.group(3)))
    return 'in plain words: domain bound exceeded: %s' % ', '.join(over) if over else None


def _reason(reason):
    """An escaped, bounded reason, with the bound gloss after it when it has one."""
    gloss = bound_gloss(reason)
    return esc(reason) + ('; %s' % esc(gloss) if gloss else '')


MAX_WITNESSES = 5
# The witness fields shown first, in this order; a witness with none of them shows its own scalar fields.
_WITNESS_KEYS = ('path', 'command', 'outcome', 'old_row', 'new_row', 'role', 'capability', 'object', 'owner', 'reason')
_FLAG_KEYS = frozenset({'execution_authorized', 'hardware_authorized', 'industrial_release_authorized',
                        'physical_validation', 'release_allowed', 'self_approved', 'simulation'})


def _scalar(v):
    return isinstance(v, (str, int, float)) and not isinstance(v, bool)


def _one_witness(w):
    if _scalar(w):
        return str(w)
    if not isinstance(w, dict):
        return None
    pair = _declared_actual_words(w)
    if pair is not None:                                 # issue #492: M7 SU-1's {declared, actual} lists
        return pair
    items = [(k, w[k]) for k in _WITNESS_KEYS if _scalar(w.get(k))]
    if not items:
        items = [(k, v) for k, v in sorted(w.items(), key=lambda kv: str(kv[0]))
                 if isinstance(k, str) and k not in _FLAG_KEYS and _scalar(v)][:6]
    return ', '.join('%s %s' % (k.replace('_', ' '), v) for k, v in items) or None


def witness_text(envelope, row):
    """'witness: path postgres:direct, command SELECT, outcome allowed, ...' (or 'witnesses: a; b; and N more') for a
    row from the obligation's `witnesses` list or `witness` object in the envelope's `readings`; None when there is
    none. Never raises: a reading of another shape gives None."""
    try:
        rd = (envelope.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = None
        if isinstance(obs, dict):
            ob = obs.get(row.get('id'))
        elif isinstance(obs, list):
            ob = next((o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None)
        if not isinstance(ob, dict):
            return None
        ws = ob.get('witnesses')
        ws = ws if isinstance(ws, list) else ([ob['witness']] if isinstance(ob.get('witness'), dict) else [])
        parts = [p for p in (_one_witness(w) for w in ws[:MAX_WITNESSES]) if p]
        if not parts:
            return None
        more = len(ws) - MAX_WITNESSES
        return '%s: %s%s' % ('witness' if len(ws) == 1 else 'witnesses', '; '.join(parts),
                             '; and %d more' % more if more > 0 else '')
    except (AttributeError, TypeError):
        return None


def _row_extra(env, r):
    """The bracketed text after a row's status text: its reason when that adds something, or for a `fails` row with
    no reason, its witness; None when neither. A `fails` row whose reason is its first witness's words (issue #492,
    serve/envelope.py witness_reasons) shows the fuller witness line instead of repeating them."""
    if r.get('status') in ('fails',) + ASSUMED_DISPROVEN and (not _extra_reason(r) or r.get('reason') == witness_words(env, r)):
        w = witness_text(env, r)
        if w:
            return esc(w)
    if _extra_reason(r) and reason_code(env.get('readings'), r) is None:     # STEP-WORDS-1: a code adds no words
        plain = _refusal_md(env, r.get('reason')) if r.get('status') in ('representation', 'not_evaluated') else None
        return plain or _reason(r.get('reason'))
    return None


def _machines(env):
    m = env.get('machines')
    if not isinstance(m, dict):
        return None
    read, refused, total = m.get('read'), m.get('refused'), m.get('total')
    if not isinstance(read, list) or not isinstance(refused, list) or type(total) is not int:
        return None
    return m


def _machines_words(env, m):
    """'5 of 8 machines read, 3 refused[, 2 out of scope][ (inferred)]': the one machines phrase every surface prints
    (serve-077 r3, REFUTATION-PR114-001 M1). A machine a scope limit names is out of scope, not refused, and leaves
    the total (3817 point 2); without a limit the phrase is byte-identical to the base's."""
    limited = scope_limited_machines(env)
    refused = [r for r in m['refused'] if not (isinstance(r, dict) and r.get('machine') in limited)]
    line = '%d of %d machines read' % (len(m['read']), int(m['total']) - len(limited))
    line += ', %d refused' % len(refused) if refused else ''
    line += ', %d out of scope' % len(limited) if limited else ''
    return line + (' (inferred)' if m.get('source') == 'inferred' else '')


def machines_line(envelope):
    """'5 of 8 machines read, 3 refused', '8 of 8 machines read, none refused', 'No machine could be read (8 refused)',
    or None when the envelope carries no `machines` block. An inferred set (`source: inferred`) says so in the phrase
    itself: '8 of 8 machines read, none refused (inferred)', 'No machine could be read (8 refused, inferred)'
    (refutation-007 G3). Scope-limited machines read as `verdict_line` reads them: '5 of 5 machines read, 3 out of
    scope', 'No machine could be read (5 refused, 3 out of scope)' (serve-077 r3, M1; #158 N7), so the report
    projection, the stored record and the Action's fallback agree."""
    m = _machines(envelope) if isinstance(envelope, dict) else None
    if m is None:
        return None
    n_read, n_refused, total = len(m['read']), len(m['refused']), int(m['total'])
    inferred = m.get('source') == 'inferred'
    if n_read == 0:
        # #158 (REFUTATION-PR114-003 N7): the scope rule `_machines_words` applies, so a scope-limited machine is
        # out of scope here too: 'No machine could be read (5 refused, 3 out of scope)'
        limited = scope_limited_machines(envelope)
        n_refused = len([r for r in m['refused'] if not (isinstance(r, dict) and r.get('machine') in limited)])
        inner = ['%d refused' % n_refused] if n_refused else []
        inner += ['%d out of scope' % len(limited)] if limited else []
        inner += ['inferred'] if inferred else []
        return 'No machine could be read' + (' (%s)' % ', '.join(inner) if inner else '')
    if n_refused == 0:
        return '%d of %d machines read, none refused' % (n_read, total) + (' (inferred)' if inferred else '')
    return _machines_words(envelope, m)


def _scope(env):
    sc = env.get('scope_observed') if isinstance(env, dict) else None
    if not isinstance(sc, dict):
        return None
    if not isinstance(sc.get('expected'), list) or not isinstance(sc.get('observed'), list) \
            or not isinstance(sc.get('refused'), list):
        return None
    return sc


def scope_line(envelope):
    """'1 of 2 endpoints observed, 1 refused', '2 of 2 endpoints observed, none refused', with ' (accepted scope
    reduced)' when a unit was removed from the accepted scope; None for an envelope without `scope_observed`."""
    sc = _scope(envelope)
    if sc is None:
        return None
    n_obs, n_ref, total = len(sc['observed']), len(sc['refused']), len(sc['expected'])
    label, verb = _clip(sc.get('label') or 'units'), _clip(sc.get('verb') or 'observed')
    line = '%d of %d %s %s, %s' % (n_obs, total, label, verb, ('%d refused' % n_ref) if n_ref else 'none refused')
    if any(isinstance(r, dict) and r.get('reason') == 'removed from the accepted scope' for r in sc['refused']):
        line += ' (accepted scope reduced)'
    return line


def report_withheld_line(reason):
    """serve-014: the one line a withheld or refused report reads (module docstring)."""
    words = REPORT_WITHHELD.get(reason) if isinstance(reason, str) else None
    if words is None:
        words = esc(reason).rstrip('.') if reason else 'no reason was given'
    return 'The report was withheld: %s.' % words


def report_markdown(text):
    """serve-014: a written report body for the job summary (module docstring)."""
    t = '' if text is None else str(text)
    if len(t) > REPORT_CAP:
        t = t[:REPORT_CAP - 1] + '…'
    lines = []
    for line in t.split('\n'):
        line = _CONTROL.sub(' ', line).lstrip('#').strip()          # no heading, no raw control character
        out, pos = [], 0
        # readable-report-001: a `code span` stays one (the gate's `quotes` clause holds each to the record, verbatim);
        # a code span renders no link and no markup, so its text is kept as written
        for m in _REPORT_SPAN.finditer(line):
            out.append(_report_plain(line[pos:m.start()]))
            out.append(m.group(0))
            pos = m.end()
        out.append(_report_plain(line[pos:]))
        lines.append(''.join(out))
    return '\n'.join(lines).strip()


_REPORT_SPAN = re.compile(r'`[^`\n]{1,200}`')


def _report_plain(text):
    """Report text outside a code span: each link-like run shown as code, the rest escaped (serve-014)."""
    out, pos = [], 0
    for m in _LINKISH.finditer(text):
        out.append(_REPORT_SPECIAL.sub(r'\\\1', html.escape(text[pos:m.start()], quote=True)))
        out.append('`%s`' % m.group(0).replace('`', ''))
        pos = m.end()
    out.append(_REPORT_SPECIAL.sub(r'\\\1', html.escape(text[pos:], quote=True)))
    return ''.join(out)


def _money(v, places):
    return ('%%.%df' % places) % float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else '?'


def report_cost_line(record):
    """serve-015: the report's one usage line for the job summary, or None for a record without a line charge (an
    earlier server's): "Report: cost USD x.xxx, charged USD y.yyy, allowance remaining USD z.zz"."""
    cost = record.get('cost') if isinstance(record, dict) else None
    if not isinstance(cost, dict) or 'charge_usd' not in cost:
        return None
    line = 'Report: cost USD %s, charged USD %s, allowance remaining USD %s' % (
        _money(cost.get('usd') or 0.0, 3), _money(cost.get('charge_usd'), 3), _money(cost.get('allowance_remaining'), 2))
    why = REPORT_CHARGED_WHY.get(((record.get('fallback') or {}).get('reason')))
    charged = cost.get('charge_usd')
    if why and isinstance(charged, (int, float)) and not isinstance(charged, bool) and charged > 0:
        line += ' (%s)' % why
    free = REPORT_UNCHARGED_WHY.get(((record.get('fallback') or {}).get('reason')))
    if free:
        line += ' (%s)' % free
    return line


# serve-035 (DD-094 §7 (2); REFUTATION-036 F1): the API's replay marker. A verdict the API served from its store
# (`replay: true`) says so in the job summary's first lines, with the first check's time; a stored report's line names
# the first check's charge and this run charges nothing. A time of any other form is never printed.
FIRST_CHECKED_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
REPLAY_LINE = 'Stored verdict for the same request, first recorded %s. No charge for this run.'
# issue #8272: the engine the stored verdict came from, its commit's first 12 hex digits, when it names one
REPLAY_ENGINE = ' by engine %s'
COMMIT_RE = re.compile(r'[0-9a-f]{40}')
EARLIER_RUN = 'in an earlier run'


def first_checked(doc):
    """serve-035: the `first_checked_at` of an envelope as the API wrote it, or None."""
    t = doc.get('first_checked_at') if isinstance(doc, dict) else None
    return t if isinstance(t, str) and FIRST_CHECKED_RE.fullmatch(t) else None


def replay_line(envelope):
    """serve-035: "Stored verdict for the same request, first recorded <time>. No charge for this run." for an
    envelope the API marked `replay: true`, else None. Issue #8272: when the stored verdict names its engine, "by engine
    <first 12 hex digits>" follows the time."""
    if not isinstance(envelope, dict) or envelope.get('replay') is not True:
        return None
    when = first_checked(envelope) or EARLIER_RUN
    eng = envelope.get('engine')
    commit = eng.get('commit') if isinstance(eng, dict) else None
    if isinstance(commit, str) and COMMIT_RE.fullmatch(commit):          # issue #8272: name the engine it came from
        when += REPLAY_ENGINE % commit[:12]
    return REPLAY_LINE % when


def report_replay_line(record, first_checked_at=None):
    """serve-035: the usage line of a stored report (`replay: true`): "Report: cost USD x.xxx, charged USD y.yyy on
    the first check <time>; nothing was charged this run", or None for a record without a line charge."""
    cost = record.get('cost') if isinstance(record, dict) else None
    if not isinstance(cost, dict) or 'charge_usd' not in cost:
        return None
    when = ('on the first run %s' % first_checked_at) if isinstance(first_checked_at, str) \
        and FIRST_CHECKED_RE.fullmatch(first_checked_at) else EARLIER_RUN
    return 'Report: cost USD %s, charged USD %s %s; nothing was charged this run' % (
        _money(cost.get('usd') or 0.0, 3), _money(cost.get('charge_usd'), 3), when)


def report_exhausted_line(needed_usd, admits=None, overage_budget_usd=None, *, agent=False):
    """serve-015: the line for a report refused `allowance_exhausted`. serve-039 fix 2 (REFUTATION-FIX1-001 MEDIUM-2,
    LOW-4): the Action's client keeps only scalar detail values, so the line keys on `overage_budget_usd`, which every
    budget refusal carries. A budget of 0 (none set) says a top-up or a budget set with PATCH /v1/account; a budget
    above 0 that is spent says a raise with PATCH /v1/account or a top-up (issue #3078: the customer sets it, never
    Symbolia). `agent` (the Action) adds "(or ask your agent to)" after the call. Without the figure, `admits` (a list,
    when the caller has it) decides as before: one that does not name `allow_overage` says the no-budget sentence."""
    needed = _money(needed_usd, 3)
    call = 'PATCH /v1/account' + (' (or ask your agent to)' if agent else '')
    budget = overage_budget_usd if isinstance(overage_budget_usd, (int, float)) \
        and not isinstance(overage_budget_usd, bool) else None
    if budget is not None:
        if budget > 0:
            return 'Report: allowance exhausted: USD %s needed; raise your spending limit with %s, or top up' % (
                needed, call)
        return 'Report: allowance exhausted: USD %s needed; top up, or set a spending limit with %s' % (needed, call)
    if isinstance(admits, list) and 'allow_overage' not in admits:
        return 'Report: allowance exhausted: USD %s needed; top up, or set a spending limit with %s' % (needed, call)
    return 'Report: allowance exhausted: USD %s needed; allow additional charges in the workflow settings, or top up' % needed


# serve-019 (DD-072 Addendum 10): the allowance line a check response's `usage` block adds when a threshold is crossed
USAGE_LINE_NAMES = {'report': 'Report allowance', 'formalisation': 'Formalisation allowance',
                    'proof_search': 'Proof search allowance'}
_MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def usage_notice_lines(block):
    """Issue #3078: after the line notices, one "Allowance and overage budget: 80 % used (USD 24.00 of 30.00); ..."
    line when the block's `budget` was crossed since the last check (`crossed` true).
    One line per usage line whose threshold was crossed since the last check (`crossed` true): "Report allowance:
    90 % used (USD 4.50 of 5.00); resets 1 Nov; past the limit: metered at cost x 1.2", or "...; past the limit: hard
    stop (overage budget USD 0.00)". A once-only balance (`renews` false) reads "Report allowance: 90 % used (USD
    0.90 of 1.00); does not renew; past the limit: reports stop", with ", and USD x is owed" after "does not renew"
    while something is owed. Issue #5415 (F3): when a line says `overage_crossed`, one more line follows: "Overage
    budget: 90 % used (USD 4.50 of 5.00); resets 1 Nov; past the budget: hard stop". [] for none, or for a block of
    another shape."""
    lines = block.get('lines') if isinstance(block, dict) and isinstance(block.get('lines'), dict) else {}
    resets = block.get('resets') if isinstance(block, dict) else None
    m = re.fullmatch(r'[0-9]{4}-([0-9]{2})-([0-9]{2})', resets) if isinstance(resets, str) else None
    when = '%d %s' % (int(m.group(2)), _MONTHS[int(m.group(1)) - 1]) if m and 1 <= int(m.group(1)) <= 12 else '?'
    out = []
    for name in sorted(lines, key=lambda n: list(USAGE_LINE_NAMES).index(n) if n in USAGE_LINE_NAMES else 99):
        ln = lines[name]
        if not isinstance(ln, dict) or ln.get('crossed') is not True or name not in USAGE_LINE_NAMES:
            continue
        if ln.get('renews') is False:              # serve-032 (DD-083): a once-only balance, never reset
            debt = ln.get('debt_usd') if isinstance(ln.get('debt_usd'), (int, float)) else 0
            owed = ', and USD %s is owed' % _money(debt, 2) if debt > 0 else ''
            out.append('%s: %s %% used (USD %s of %s); does not renew%s; past the limit: reports stop' % (
                USAGE_LINE_NAMES[name], ln.get('percent') if type(ln.get('percent')) is int else '?',
                _money(ln.get('used_usd'), 2), _money(ln.get('included_usd'), 2), owed))
            continue
        if ln.get('past_limit') == 'hard_stop':
            past = 'requests stop at the spending limit of USD %s' % _money(ln.get('overage_budget_usd') or 0.0, 2)
        else:
            margin = ln.get('margin') if isinstance(ln.get('margin'), (int, float)) else 0.2
            past = 'metered at cost x %s' % ('%g' % (1 + float(margin)))   # ASCII, as the docs write it
        out.append('%s: %s %% used (USD %s of %s); resets %s; past the limit: %s' % (
            USAGE_LINE_NAMES[name], ln.get('percent') if type(ln.get('percent')) is int else '?',
            _money(ln.get('used_usd'), 2), _money(ln.get('included_usd'), 2), when, past))
    # issue #5415 (F3): the account's post-paid overage nearing its budget, said once (every monthly line carries it)
    budget = next((ln for ln in lines.values() if isinstance(ln, dict) and ln.get('overage_crossed') is True), None)
    if budget is not None:
        out.append('Spending limit beyond the allowance: %s %% used (USD %s of %s); resets %s; past the budget: hard stop' % (
            budget.get('overage_percent') if type(budget.get('overage_percent')) is int else '?',
            _money(budget.get('overage_used_usd'), 2), _money(budget.get('overage_budget_usd'), 2), when))
    spend = block.get('budget') if isinstance(block, dict) else None
    if isinstance(spend, dict) and spend.get('crossed') is True:     # issue #3078: 80 % of allowance + budget, once
        out.append('Combined allowance and spending limit: %s %% used (USD %s of %s); resets %s; past it, requests are refused '
                   'until the reset unless you raise the budget (PATCH /v1/account)' % (
                       spend.get('percent') if type(spend.get('percent')) is int else '?',
                       _money(spend.get('spent_usd'), 2), _money(spend.get('limit_usd'), 2), when))
    return out


def report_page_line(url):
    """serve-014: the line that names the report page (the API's own URL, never customer text)."""
    return 'The report page: `%s` (send your API key in the Authorization header to open it).' % str(url).replace('`', '')


# issue #1262 (key expiry 1/5): from KEY_WARNING_DAYS before a key's `expires`, the API response (header
# Assure-Key-Warning) and the Action's summary carry this one line naming the date and the rotation path.
KEY_WARNING_DAYS = 14
KEY_EXPIRY_LINE = ('Your API key expires on %s (UTC). Rotate it before then: ask Symbolia to issue a new key for this '
                   'account and put it in the Authorization header (the Action input api-key).')


def key_expiry_line(expires, now=None):
    """The one warning line for a key whose `expires` (ISO `...Z`) is within KEY_WARNING_DAYS of `now`, else None."""
    try:
        pattern = '%Y-%m-%dT%H:%M:%S.%fZ' if '.' in expires else '%Y-%m-%dT%H:%M:%SZ'
        at = datetime.datetime.strptime(expires, pattern).replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if at - now > datetime.timedelta(days=KEY_WARNING_DAYS):
        return None
    return KEY_EXPIRY_LINE % expires


def first_line(envelope):
    """The first line's coverage phrase: the scope phrase then the machines phrase for a profile scoped by another
    unit, `machines_line` otherwise (None when the envelope carries neither)."""
    scope, machines = scope_line(envelope), machines_line(envelope)
    if scope is None:
        line = machines
    else:
        line = scope if machines is None else '%s; %s' % (scope, machines)
    if line is not None and http_has_needs_intent(envelope):     # serve-041 rule 3 (b)
        line += HTTP_NO_REQUIREMENT_TAIL
    return line


# serve-041: on the http-observed-baseline profile no requirements.md sentence can hold in this release, so a verdict
# with an intent-bound reading says so on its first line instead of pointing at requirements.md.
HTTP_PROFILE = 'http-observed-baseline'
HTTP_NO_REQUIREMENT_TAIL = '; no HTTP requirement can hold in this release'
HTTP_PLAIN_ACTION = ('no HTTP requirement can be stated in this release; the reading informs and asks nothing of you')
HTTP_INTENT_GROUP_ACTION = ('declare in raw/HTTP-INTENT.json the key each row names (docs/customer/VERDICTS.md); '
                            'requirements.md cannot state an HTTP requirement in this release')     # issue #2381
DEAD_END_ACTIONS = ('state it in requirements.md', 'Supply a trusted adapter binding')   # never on an HTTP row
# Issue #3222: a captured head carries no TLS session, so an M2 row of an https endpoint reads not_observed for the
# checker's reason 'TLS session not observed' (serve/http_facts.py field tls.status) on every head capture. That is a
# bound of the profile, not a fact the agent can collect: its entry says so, Symbolia owns it (#2181, live capture
# with TLS), and it is the top action only when no other entry remains (`top_entry`).
HTTP_TLS_BOUND_FIELD = 'tls.status'
HTTP_TLS_BOUND_ACTION = 'TLS is outside this profile (a captured head carries no TLS session); nothing to do'
HTTP_TLS_BOUND_OWNER = 'symbolia'
HTTP_TLS_BOUND_NEEDS = 'a live capture with TLS'
# Issue #4329: the green meaning sentence's "mostly because" when the top entry is that bound (`_meaning_line`)
HTTP_TLS_BOUND_BECAUSE = 'TLS is outside this profile (a captured head carries no TLS session)'
# STEP-WORDS-1: on the new core's road the kernel's claim carries no case, so the bound is keyed on the rule: the three
# rules of the profile's TLS machine (M2, serve/profiles/http-observed-baseline.json `machine_words`), each reading only
# `tls.*` facts (serve/http_facts.py FIELDS), which a captured head never carries
HTTP_TLS_BOUND_RULES = ('HTTP-TLS10-NEGOTIATION', 'HTTP-TLS11-NEGOTIATION', 'HTTP-TLS-SESSION-FACTS')


def profile_bound(entry):
    """True when a not-established entry is a bound of its profile (HTTP_TLS_BOUND_ACTION, issue #3222)."""
    e = entry if isinstance(entry, dict) else {}
    return e.get('reason_class') == 'not_observed' and e.get('action') == HTTP_TLS_BOUND_ACTION


def _asks_nothing(entry):
    """True for an entry whose next step asks nothing of anyone: a bound of the profile (`profile_bound`), or the HTTP
    profile's no-requirement words (serve-041, HTTP_PLAIN_ACTION)."""
    return profile_bound(entry) or (isinstance(entry, dict) and entry.get('action') == HTTP_PLAIN_ACTION)


def http_has_needs_intent(envelope):
    """True when `envelope` is an http-observed-baseline verdict with any needs_intent row or not-established entry."""
    env = envelope if isinstance(envelope, dict) else {}
    if env.get('profile') != HTTP_PROFILE:
        return False
    return (any(r.get('status') == 'needs_intent' for r in _rows(env))
            or any(isinstance(e, dict) and e.get('reason_class') == 'needs_intent'
                   for e in env.get('not_established') or ()))


LOCATOR_KEYS = frozenset({'path', 'line'})


def warning_locator(entry):
    """issue #900: (path, line) of a warning entry's optional `locator`, or None. The shape is closed: exactly the keys
    `path` (a repository path, `outcomes.REPO_PATH_RE` in full) and `line` (a positive int, not a bool); anything else
    is no locator, and the warning renders its text alone."""
    loc = entry.get('locator') if isinstance(entry, dict) else None
    if not isinstance(loc, dict) or set(loc) != LOCATOR_KEYS:
        return None
    path, line = loc['path'], loc['line']
    if not isinstance(path, str) or REPO_PATH_RE.fullmatch(path) is None:
        return None
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        return None
    return path, line


def _shown_warning(entry):
    """Whether a `warnings` entry is shown to a reader: a dict with non-empty `text`, other than a `declared_ignored`
    entry for one of the seven standing flags (issue #3269: an older drafted declaration carries them, the observed
    derive drops them as it drops any key, and they are internal record flags, never a customer's declaration; the
    envelope keeps the entry as served)."""
    return isinstance(entry, dict) and isinstance(entry.get('text'), str) and bool(entry['text']) and not (
        entry.get('kind') == 'declared_ignored' and entry.get('key') in _FLAG_KEYS)


def warning_text(entry):
    """issue #900: one warning's shown text: its `text`, then " (<path>:<line>)" when it carries a locator."""
    loc = warning_locator(entry)
    return entry['text'] if loc is None else '%s (%s:%d)' % (entry['text'], loc[0], loc[1])


def warning_texts(envelope):
    """serve-041: the text of each entry of the verdict's `warnings` list (an envelope without one has none); issue #900:
    an entry with a `locator` shows it after the text as "(<path>:<line>)"."""
    env = envelope if isinstance(envelope, dict) else {}
    w = env.get('warnings')
    return [warning_text(w_) for w_ in w if _shown_warning(w_)] if isinstance(w, list) else []


WARNING_TITLES = {'endpoint_non_success': 'Assure endpoint', 'known_limit': 'Assure known limit',
                  'declared_ignored': 'Assure declaration key ignored', 'dynamic_registration': 'Assure dynamic registration',
                  'declaration_not_read': 'Assure declaration not read', 'stored_methods_not_evaluated': 'Assure stored method not evaluated'}


def warning_items(envelope):
    """serve-048: (kind, text) of each entry of the verdict's `warnings` list, in order, for the annotation titles."""
    env = envelope if isinstance(envelope, dict) else {}
    w = env.get('warnings')
    return [(w_.get('kind'), warning_text(w_)) for w_ in w if _shown_warning(w_)] if isinstance(w, list) else []


WARNING_LINE = '- Warning: %s'


def pr_warning_lines(env):
    """Print the stored-method warning in the job summary's format, followed by a blank line."""
    for kind, text in warning_items(env):
        if kind == 'stored_methods_not_evaluated':
            return [WARNING_LINE % _esc_line(text), '']
    return []


# ---------- serve-016: the policy's tests and the verdict line (module docstring) ----------
STRICT = 'unresolved-security'
COLOURS = ('green', 'red', 'yellow')
# DESIGN-004 section 2: each closed reason class in words; not_observed adds its locator.
REASON_WORDS = {'not_observed': 'a fact was not collected', 'missing_method': 'no method for this shape',
                'not_observable_at_pin': 'not observable at collector pin',
                'missing_baseline': 'no pinned baseline for major', 'needs_intent': 'depends on what the system is for',
                'representation': 'the input could not be represented'}
DJANGO_NON_SESSION_ACTION = ('This model contains no non-session credential. If the app accepts a token, identify its actual '
                             'type and issuer in the declaration and resubmit. Otherwise applicability remains unestablished.')
# UNREAD-SENTENCE-1: the reason class of a claim the check did not reach a decision on, written beside the obligation in
# `readings` (serve/kernel_status.py NOT_DECIDED_ROWS). It names no cause, no owner and no action: every road of its class
# reads the one sentence, true of each.
NOT_DECIDED = 'not_decided'
NOT_DECIDED_WORDS = 'the check did not reach a decision on this rule'
# The green opening where any not-established row is of the class: only the decided checks found no contradiction.
NOT_DECIDED_OPENING = 'No decided check found a contradiction in your %s.'
NOT_DECIDED_OTHERS = 'The other %d could not be completed; each is listed below.'
NOT_DECIDED_COLLAPSE = 'These %d rules were not decided: '
NOT_DECIDED_MAPPED = ' — matched to: '
NOT_DECIDED_MAPPED_PR = ' · matched to: '
# STATUS-TRUTH-1: the two classes of a new-core claim that serve/kernel_status.py `kernel_class` reads. A rule the core
# has not built (NOT_BUILT): no input changes it, Symbolia's, no step. A rule part of whose input was not read
# (PART_UNREAD): where the claim names the place in its own words the row names it (LOCATED_STEP) and the step is the
# customer's; where it names none, the row says so and stays Symbolia's. Neither is "a later profile version".
NOT_BUILT = 'not_built'
# COLLECTED-REPRESENTATION-YELLOW-1b: the core's reason on a row of the class NOT_BUILT (serve/kernel_status.py
# NOT_BUILT_KEYS, read here as _BESIDE_MEMBER reads BESIDE, so the Action's closure of this file is unchanged)
NOT_BUILT_REASON = 'unit_not_built'
PART_UNREAD = 'part_unread'
NOT_BUILT_WORDS = 'Assure does not decide this rule on this profile yet; no input changes that'
PART_UNREAD_WORDS = ('part of the input this rule reads was missing, withheld or unreadable, and Assure cannot yet name '
                     'which part')
PART_UNREAD_NAMED_WORDS = 'part of the input this rule reads was not read; the step names the place'
NOT_BUILT_HEADING = 'Not decided on this profile yet'
PART_UNREAD_HEADING = 'Part of the input not read'
# STATUS-TRUTH-2: a claim the footing rule turned (serve/kernel_status.py NOT_FOOTED; its reason premise_unfooted or
# reading_below_asked) is withheld as missing_method and reads its cause's own words: the sentence the list of rules
# not decided already gives that cause (NOT_DECIDED_REASONS), as a class's words. Symbolia's; no step; it stands with
# the rules not decided on this profile yet. Never "a later profile version".
NOT_FOOTED = 'not_footed'
NOT_FOOTED_WORDS = {'premise_unfooted': 'the premise of this rule is not yet footed; that is for Assure to do',
                    'reading_below_asked': ('the reading Assure made of this rule falls short of what the rule asks; '
                                            'that is for Assure to do'),
                    # RE-PIN-PREP-1: the core's reason from aca40679 (ANSWER-WORDS.json), its neighbour's form
                    'read_back_unchecked': ('Assure could not check back the reading it made of this rule; that is for '
                                            'Assure to do')}
KERNEL_CLASSES = (NOT_BUILT, PART_UNREAD, NOT_FOOTED)
LOCATED_STEP = '%s line %d: %s'
LOCATED_PLACE = '%s line %d'
LOCATED_MORE = ' (and %d more in the proof tree)'


def located_step(causes):
    """The step a PART_UNREAD row names from its reading's located causes (serve/kernel_status.py `located_causes`):
    the first as '<path> line <n>: <work>', the count of any others after it; where that would pass CAP, the place
    alone. None where there is no cause."""
    causes = [c for c in causes or () if isinstance(c, dict)]
    if not causes:
        return None
    first = causes[0]
    more = LOCATED_MORE % (len(causes) - 1) if len(causes) > 1 else ''
    whole = LOCATED_STEP % (first['path'], first['line'], first['work']) + more
    return whole if len(whole) <= CAP else LOCATED_PLACE % (first['path'], first['line']) + more
CLASS_ACTIONS = {'missing_method': 'a method is a later profile version',
                 'missing_baseline': 'pin the baseline (Symbolia)', 'needs_intent': 'state it in requirements.md',
                 'representation': 're-collect with the pinned collector',
                 'not_observable_at_pin': 'collect with the collector successor (Symbolia)'}
# A profile with no collector has nothing to re-collect with: its `representation` next step names its own input form.
# The one place the choice is made; every other profile keeps CLASS_ACTIONS['representation'] byte for byte.
# Issue #420: the pointer is followed by the machine's own reason (the profile's scope_notes[1]) when the row has one,
# never a fixed claim that the section is absent (the section may be present but malformed, or a field of it missing).
NO_COLLECTOR_REPRESENTATION = {
    'mysql-declared-model': 're-collect with the MySQL collector and your declaration file',
    # Issue #794: no server is contacted; the input is the repository and raw/declaration.json themselves
    'python-auth-declared-model': 'rewrite the registration the reason names as a static route registration, or move '
                                  'it outside app_roots, and resubmit the repository and declaration'}
# NEXT-STEP-MENDS-1 (G2): on the new core's road (the readings carry `kernel_run`) the declared PostgreSQL road hands the
# core raw/declaration.json beside the collected files (serve/kernel_pin.py, its contract row's `declaration` and
# `input`), and a `representation` word there can come from either: a declaration member absent or outside the form a
# rule reads (OpenPremise e2d51cdf kernel/src/pd/tls/mod.rs `tls_floor`, `key_file_mode`, `key_owner`; pd/hba/mod.rs an
# intended flow's method or address) or a collected value (an access-file line, a release). The claim names neither
# (that profile's claims table keys no answer item), so the step is true of both and names no cause it cannot see.
# Re-collecting cannot change a declaration, which the collector never writes. The earlier road keeps its words.
KERNEL_REPRESENTATION = {
    'postgresql-declared-model': 'a value this rule reads, in raw/declaration.json or a collected file, is missing or '
                                 'in a form the check does not read; add or correct it and send the check again '
                                 '(DECLARATIONS.md lists each declaration member)'}
REASON_CLIP = 200
_STRUCTURAL_REASON_CLIP = 1024
_PYTHON_INPUT_ACTION = 'review the repository or declaration input the reason names and resubmit'
_PYTHON_LINE_ACTION = 'review that line in the repository or the declaration and resubmit'   # issue #4731
_PYTHON_LINES_ACTION = 'review those lines in the repository or the declaration and resubmit'   # r1 MEDIUM-1
# rescue a3: a refusal whose cause is a library read only under a pinned release is not about the line
_PYTHON_PIN_ACTION = 'pin that library\'s release in a dependency file and resubmit'
_PYTHON_REGISTRATION_LINE_ACTION = ('rewrite that registration as a static route registration, or move it outside '
                                    '`app_roots`, and resubmit the repository and declaration')   # u2: a field, a span
_PYTHON_BOUND_ACTION = 'reduce the input to the bound the reason names and resubmit the repository and declaration'
_STRUCTURAL_REFUSAL = re.compile(r'([a-z][a-z0-9_]+) \(([^,()\r\n]{1,200}), ([1-9][0-9]*),')


def source_candidates(source, files):
    """The repository paths (raw/repository/ stripped) of the manifest `files` that a structural refusal's recorded
    `source` (a dotted module, or a file name ending .py or .html) can name: <stem>.py, <stem>/__init__.py and the
    literal name. More than one is ambiguous and is never guessed."""
    stem = source.replace('.', '/')
    names = {'raw/repository/' + stem + '.py', 'raw/repository/' + stem + '/__init__.py'}
    if source.endswith(('.py', '.html')):
        names.add('raw/repository/' + source)
    return {n[len('raw/repository/'):] for f in files or () if isinstance(f, dict)
            and isinstance(n := f.get('path'), str) and n in names}


# ---------- issue #4230: a coverage proposal as the next step (the Director, 18 Oct 2026) ----------
# A refusal of a shape no checker reads yet, and a not-established row whose gap is coverage Assure does not have, name
# one more next step: the customer's agent may build a generalised fixture, an acceptance and a planted defect on its
# own side (the `assure` skill's coverage guide) and propose it to POST /v1/coverage/proposals, which stores it for
# Symbolia's review and never runs it. A refusal or row whose fix is the customer's own (an input fault, a fact to
# collect, an intent to state) keeps its own step and names no proposal; for `collector_refused` that is every
# malformation kind but the two withheld-shape ones (COVERAGE_COLLECTOR_KINDS). Closed: the shape is a closed code or the row's
# id and reason class, the place a validated path and line; nothing is free text from the input.
COVERAGE_ROUTE = 'POST /v1/coverage/proposals'
COVERAGE_GUIDE = 'skills/assure/references/coverage.md'
# Issue #4374: `unknown_profile` is an input to correct (its own step names the served ids), so it names no proposal.
# #4256 r2 (review-wave HIGH-1): of the collector check's refusals (serve/faithful.py), only a withheld pg_hba.conf
# rule or setting line is a shape Assure cannot read yet; the other kinds (a sidecar or manifest absent, unreadable or
# of another run; two collectors' output mixed; a continuation of another major) are the customer's own input faults.
COVERAGE_COLLECTOR_KINDS = frozenset({'rule_withheld', 'setting_withheld'})
# The python-auth reader's refusal classes that name a code shape it does not read yet (the checker's REFUSAL_CLASSES
# less the ones whose fix is the customer's: representation, declaration_invalid, undeclared_app_object, the
# definition and shadowing faults, bound, parser_unavailable and parse_error, and #4373 library_version_unresolved: a
# declared guard library's version that its lock or the runner's LIBRARY-VERSIONS.json does not read, a fact the
# customer corrects at the lock or the declaration).
COVERAGE_REFUSAL_KINDS = frozenset({
    'dynamic_registration', 'unknown_registration_form', 'unknown_guard_form', 'guard_shape', 'reflection_primitive',
    'unattributed_credential_write', 'unrecognised_credential_op', 'unresolved_call', 'call_depth',
    'app_object_escape', 'attribute_store', 'unsupported_server_idiom', 'credential_kind_unsupported',
    'language_unsupported', 'conditional_registration', 'outside_view'})
# Issue #5069: `representation` is not one: its owner is the customer's agent (CLASS_OWNERS), whose fix is a faithful
# input (its row's own reason), so it keeps its own next step and names no proposal.
COVERAGE_CLASSES = ('missing_method', 'scope_mismatch', 'not_observable_at_pin', 'missing_baseline')
_COVERAGE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}')
_COVERAGE_AT = re.compile(r'(?:%s)(?::[1-9][0-9]{0,6})?' % REPO_PATH_RE.pattern)


def coverage_step(shape, at=None):
    """{route, guide, shape, at}: the proposal route, the guide the customer's agent follows, the shape it answers and
    where the reading points (a path or path:line), or None for at."""
    return {'route': COVERAGE_ROUTE, 'guide': COVERAGE_GUIDE, 'shape': shape,
            'at': at if isinstance(at, str) and _COVERAGE_AT.fullmatch(at) else None}


def refusal_coverage(outcome, detail):
    """The coverage step of a refusal (`coverage_step`), or None. A `profile_refused` whose `kind` is a shape the reader
    does not read yet (COVERAGE_REFUSAL_KINDS), a `collector_refused` whose malformation kind is a rule or setting
    shape the collector withholds and Assure cannot read yet (COVERAGE_COLLECTOR_KINDS; every other kind of that
    outcome is an input fault with its own next step: the sidecar or manifest of the same run, one collector's output);
    any other refusal names its own fix (`unknown_profile`: a profile id from GET /v1/profiles). `at` is the refusal's
    `path` when it is a path or path:line (with its `line` when the path carries none), else its malformation's file
    and line."""
    d = detail if isinstance(detail, dict) else {}
    m = d.get('malformation')
    if outcome == 'profile_refused':
        kind = d.get('kind')
        if not (isinstance(kind, str) and kind in COVERAGE_REFUSAL_KINDS):
            return None
        shape = kind
    elif outcome == 'collector_refused':                       # #4256 r2: an input fault names no proposal
        kind = m.get('kind') if isinstance(m, dict) else None
        if not (isinstance(kind, str) and kind in COVERAGE_COLLECTOR_KINDS):
            return None
        shape = kind
    else:
        return None
    at = d.get('path') if isinstance(d.get('path'), str) and _COVERAGE_AT.fullmatch(d['path']) else None
    if at is not None and ':' not in at and type(d.get('line')) is int and d['line'] > 0:
        at = '%s:%d' % (at, d['line'])
    if at is None and isinstance(m, dict) and isinstance(m.get('file'), str) and m['file'] != 'other':
        line = m.get('line')
        at = m['file'] + (':%d' % line if type(line) is int and line > 0 else '')
    return coverage_step(shape, at)


# Issue #6052 (REFUTATION-r2 HIGH-1): the python-auth profile stores a refused machine's reason as 'the checker refused
# the machine: <row reason>' (serve/profiles.py), the row reason being 'refused guard listed on a route: <guard>
# (<kind>: <text>[ at <path>:<line>])[, <guard> (...)]' or 'incomplete reading: <kind> (<module>, <line>, <what>)[; ...]'
# (python-auth grade.py); a refusal row of an envelope without a machines block carries the row reason alone.
_RELAYED = 'the checker refused the machine: '
_ROUTE_GUARDS = 'refused guard listed on a route: '
_INCOMPLETE = 'incomplete reading: '
_ROUTE_GUARD = re.compile(r'(?:^|, )([A-Za-z_][A-Za-z0-9_.]{0,127}) \(([a-z_]+): ')
_INCOMPLETE_KIND = re.compile(r'(?:^|; )([a-z_]+) \(')
_REFUSED_AT = re.compile(r' at (%s:[1-9][0-9]{0,6})\)?$' % REPO_PATH_RE.pattern)


def _reader_refusals(reason):
    """[(shape, guard, at)] of a refused machine's reason: each guard listed on a route and refused for a shape the
    reader does not read yet (COVERAGE_REFUSAL_KINDS), with the ' at <path>:<line>' its entry ends with (None when it
    names none); each such kind of an incomplete reading (guard and at None: it names a module, not a path). [] for
    a reason that is not text or names neither form."""
    if not isinstance(reason, str):
        return []
    text = reason[len(_RELAYED):] if reason.startswith(_RELAYED) else reason
    out = []
    if text.startswith(_ROUTE_GUARDS):
        body = text[len(_ROUTE_GUARDS):]
        found = list(_ROUTE_GUARD.finditer(body))
        for i, m in enumerate(found):
            if m.group(2) in COVERAGE_REFUSAL_KINDS:
                entry = body[m.end():found[i + 1].start() if i + 1 < len(found) else len(body)]
                at = _REFUSED_AT.search(entry)
                out.append((m.group(2), m.group(1), at.group(1) if at else None))
    elif text.startswith(_INCOMPLETE):
        for m in _INCOMPLETE_KIND.finditer(text[len(_INCOMPLETE):]):
            if m.group(1) in COVERAGE_REFUSAL_KINDS and (m.group(1), None, None) not in out:
                out.append((m.group(1), None, None))
    return out


def quote_unavailable(env):
    """Issue #6052: why a formalisation quote of this verdict cannot execute, {reason, refused: [{machine, shape, guard,
    at}]}. reason 'reader_coverage_gap' when a refused machine (`refused_machine_entries`) names a shape the reader does
    not read yet (`_reader_refusals`), one entry per such shape; else 'execution_not_served' with no machines: the free
    quote is not an executable offer (serve/formalisation.py `free_quote` mints every quote with execution_available
    false)."""
    refused = [{'machine': r.get('machine'), 'shape': shape, 'guard': guard, 'at': at}
               for r in refused_machine_entries(env) for shape, guard, at in _reader_refusals(r.get('reason'))]
    return {'reason': 'reader_coverage_gap' if refused else 'execution_not_served', 'refused': refused}


def requirement_coverage(row):
    """The coverage step of a not-established requirement row whose reason class is coverage (COVERAGE_CLASSES), or
    None: shape '<id>: <reason class>', at 'requirements.md:<line>' when the row carries its line, else the row's own
    evidence locator (`requirement_locator`) when it is a path."""
    r = row if isinstance(row, dict) else {}
    cls, rid = r.get('reason_class'), r.get('id')
    if r.get('state') != 'not_established' or cls not in COVERAGE_CLASSES:
        return None
    # #4910: requirements without an explicit id use req- plus the full SHA-256.
    if not (isinstance(rid, str) and (_COVERAGE_ID.fullmatch(rid)
                                    or re.fullmatch(r'req-[0-9a-f]{64}', rid))):
        return None
    line = r.get('line')
    at = 'requirements.md:%d' % line if type(line) is int and line > 0 else requirement_locator(r)
    return coverage_step('%s: %s' % (rid, cls), at)


def entry_coverage(entry):
    """The coverage step of a not-established obligation entry whose reason class is coverage, or None: shape
    '<machine> <id>: <reason class>'."""
    e = entry if isinstance(entry, dict) else {}
    cls, oid, machine = e.get('reason_class'), e.get('id'), e.get('machine')
    if cls not in COVERAGE_CLASSES or not (isinstance(oid, str) and _COVERAGE_ID.fullmatch(oid)):
        return None
    where = '%s ' % machine if isinstance(machine, str) and _COVERAGE_ID.fullmatch(machine) else ''
    return coverage_step('%s%s: %s' % (where, oid, cls))


def verdict_coverage(envelope):
    """(first step, count) over a verdict's coverage rows: its requirement rows first, else its not-established
    obligation entries; (None, 0) when none is coverage."""
    env = envelope if isinstance(envelope, dict) else {}
    steps = [s for s in (requirement_coverage(r) for r in requirement_rows(env) or ()) if s is not None]
    if not steps:
        steps = [s for s in (entry_coverage(e) for e in env.get('not_established') or ()) if s is not None]
    return (steps[0], len(steps)) if steps else (None, 0)


def coverage_words(step):
    """One sentence for a coverage step, from its closed fields."""
    s = step if isinstance(step, dict) else {}
    shape = _clip(s.get('shape')) if isinstance(s.get('shape'), str) else 'this shape'
    at = s.get('at') if isinstance(s.get('at'), str) and _COVERAGE_AT.fullmatch(s['at']) else None
    return ('Propose coverage for %s%s: %s. Your agent builds a small generalised fixture, an acceptance and a planted '
            'defect from %s and asks you before it sends anything; Symbolia reviews the proposal and nothing in it '
            'runs.' % (shape, ' at %s' % at if at else '', COVERAGE_ROUTE, COVERAGE_GUIDE))


COVERAGE_NAMED = 10
COVERAGE_CAP = 2 * CAP       # the coverage line's own bound: it names rules by the comment's labels, then a count


def coverage_rows(envelope):
    """The rows a verdict's coverage line counts, in `verdict_coverage`'s order, each (requirement id, None, label) or
    (None, (machine, obligation id), label): its coverage requirement rows, else its coverage obligation entries, an
    entry a requirement row matches standing as that row, which is counted only by its own coverage step
    (`requirement_coverage`, issue #4627: never by the entry's class), and an entry no row matches only when the
    comment keeps it (`_pr_row_stays`, issue #3150). The label is the one the pull request comment gives the row (`_pr_label`: the
    requirement id, else the obligation's short name or phrase, its id only when it has neither). Issue #4626: an
    empty domain (issue #1292) has no next step, so neither its entry (`_empty_domain`) nor a requirement row that
    reads as one (`empty_domain_requirement`) is counted."""
    env = envelope if isinstance(envelope, dict) else {}
    out = [(r['id'], None, _clip(r['id'])) for r in requirement_rows(env) or ()
           if requirement_coverage(r) is not None and not _pr_paid_row(env, r)
           and empty_domain_requirement(r, env) is None]
    if out:
        return out
    _, by_ob = _pr_requirements(env)
    written, read = bool(requirement_rows(env)), _read_set(env)
    rows = {(r.get('machine'), r.get('id')): r for r in _obligation_rows(env) if not is_machine_refusal(r)}
    for e in env.get('not_established') or ():
        if entry_coverage(e) is None or _empty_domain(e, env):
            continue
        req = by_ob.get((e.get('machine'), e.get('id')))
        if req is not None:
            # issue #4627: the row stands for the entry and is counted by its own predicate (`requirement_coverage`),
            # never by the entry's class; a row that meets it and is not paid returned above, so none is counted here
            continue
        if _pr_row_stays(env, rows.get((e.get('machine'), e.get('id')), e), written, read):
            lab, name = _pr_label(env, None, e)
            out.append((None, (e.get('machine'), e.get('id')), name or lab))
    return out


def _pr_paid_row(env, r):
    """A known route or quoted formalisation keeps its ordinary explanation.

    These rows retain their existing next-step and coverage treatment. Footer
    claims separately require confirmed served tier evidence (#6332).
    """
    return isinstance(r, dict) and (premium_row(r) or _pr_formalisable(env, r))


def _pr_row_stays(env, row, written, read):
    """Issue #3150 x #4503: True when the pull request comment keeps an obligation row no requirement row matches under
    Not checked yet: a reading kept on a machine it could not read, or, when the customer wrote no rules, a row on a
    read machine that is not vacuous and not Symbolia's own gap. Only these rows are offered coverage and counted."""
    if kept_on_refused(env, row):
        return True
    if row.get('machine') not in read or written:
        return False
    cls = _pr_reason_class(env, row)
    return not (cls in ('vacuous', NOT_BUILT, NOT_FOOTED) or CLASS_OWNERS.get(cls) == 'symbolia')  # as pr_reading's quiet


def coverage_names(envelope):
    """The labels of a verdict's coverage rows (`coverage_rows`), each once: the labels the pull request comment gives
    those rules."""
    return list(dict.fromkeys(label for _, _, label in coverage_rows(envelope)))


def coverage_line(envelope):
    """The summary's and the pull request comment's one coverage line for a verdict, or None. Customer words only:
    the rules it names by the comment's labels (issue #4365: up to COVERAGE_NAMED and within COVERAGE_CAP, then a
    count), no obligation id or reason class; the shape and place travel in the JSON."""
    names = coverage_names(envelope)
    if not names:
        return None
    for k in range(min(len(names), COVERAGE_NAMED), -1, -1):
        shown = list(names[:k])
        rest = len(names) - k
        if rest:
            shown.append(_plural(rest, 'more rule', 'more rules') if k else _plural(rest, 'rule', 'rules'))
        rules = shown[0] if len(shown) == 1 else '%s and %s' % (', '.join(shown[:-1]), shown[-1])
        line = ('Add coverage: Assure does not cover %s here yet. Your agent can propose the coverage with %s, '
                'following %s; it asks you before it sends anything, and nothing it sends runs.'
                % (rules, COVERAGE_ROUTE, COVERAGE_GUIDE))
        if len(line) <= COVERAGE_CAP:
            return line
    return line


def _clip_entries(text, n):
    """`text` when it fits in `n` characters; else (issue #3174: never cut mid-entry) its whole '; '-separated
    entries that fit, then '; …', or, with no whole entry, its words that fit, then ' …'. Refs #3201: an entry that
    ends at the cut fits, so the separator is looked for in `text[:n + 2]`, never only inside the cut."""
    if len(text) <= n:
        return text
    cut = text[:n]
    if '; ' in text[:n + 2]:
        return text[:text[:n + 2].rindex('; ')] + '; …'
    return (cut[:cut.rindex(' ')] if ' ' in cut else cut) + ' …'


def kernel_representation_step(profile_id, readings):
    """NEXT-STEP-MENDS-1 (G2): the `representation` step of `profile_id` on the new core's road (`readings` carry
    `kernel_run`), from KERNEL_REPRESENTATION; None on the earlier road and for any profile it does not list."""
    run = readings.get('kernel_run') if isinstance(readings, dict) else None
    return KERNEL_REPRESENTATION.get(profile_id) if isinstance(run, dict) else None


def representation_action(profile_id=None, reason=None, files=()):
    """The next step of a `representation` row for the profile `profile_id` (None or unlisted: the engine-wide text).
    For a profile of NO_COLLECTOR_REPRESENTATION, `reason` (the row's own reason, clipped to REASON_CLIP) follows the
    pointer after ': ' when given; the pointer alone otherwise."""
    pointer = NO_COLLECTOR_REPRESENTATION.get(profile_id)
    if pointer is None:
        return CLASS_ACTIONS['representation']
    if profile_id == 'python-auth-declared-model' and isinstance(reason, dict):
        reason = (str(reason.get('reason') or '').strip() or str(reason.get('status_text') or '').strip()
                  or 'see the reason')
    original = str(reason).strip() if reason is not None else ''
    words = _clip_entries(original, REASON_CLIP)
    if profile_id == 'python-auth-declared-model' and words:
        if words.startswith('bound:'):
            return '%s: %s' % (_PYTHON_BOUND_ACTION, words)
        # A long source locator may finish after the displayed suffix's limit.
        entries = _refusals(original)
        if not entries:
            return '%s: %s' % (_PYTHON_INPUT_ACTION, words)
        # issue #4731: the line in plain words, never the class code, with or without the input's file list (u2:
        # without it the module stays 'module <name>', as `refusal_words` says)
        return '%s; %s' % (refusal_words(original, files), _refusal_pointer(entries))
    return '%s: %s' % (pointer, words) if words else pointer


# STEP-WORDS-1: the python-auth step of a `representation` row on the new core's road, whose reason is the kernel's
# code and names no input: _PYTHON_INPUT_ACTION without "the reason names" (the scope reader's finding, DESIGN.md 2)
_PYTHON_KERNEL_INPUT_ACTION = 'review the repository or declaration input and resubmit'


# STEP-WORDS-1 (the form reader's conditions on #8847): words keyed on the kernel's code and the word beside it, where
# the class's own are not true of the pair; each listed in the unit's DESIGN.md with its nearest neighbour.
# `KERNEL_PAIR_WORDS` in place of PR_UNCHECKED_WORDS['representation'] ("the check could not read this part in the form
# it is written": nothing was read in a wrong form); `KERNEL_PAIR_STEPS` in place of the class's step. The interpreter
# step is the kernel's own work for the reason, word for word (claims.rs WORK_NOT_LOOKED_AT, 74dcaf17:846).
_PY = 'python-auth-declared-model'
_REQUIREMENT_LINE_STEP = ('write this requirement in requirements.md again as one sentence of its kind that names '
                          'every value')
KERNEL_PAIR_WORDS = {
    (_PY, 'answer_word', 'holds_on_assumed_machinery'):
        'outside code receives the application, and your declaration states no machinery condition for it',
    (_PY, 'interpreter_files_not_looked_at', None):
        'your declaration states no Python release, and the files that would name it were not looked at',
    # LOCK-DISAGREEMENT-READ-1 (entry-2's ruling 136383, set A): the core withheld the rule because the declaration and
    # the lock file name different releases of a package it rests on (serve/kernel_status.py CAUSE_BESIDE)
    (_PY, 'premise_unfooted', 'pysyn.pinned_package_version_disagrees'):
        ('your declaration and your lock file name different releases of a package this rule rests on, so Assure '
         'leaves the rule undecided'),
    # DECLARATION-JUDGE-1 (set A; the meaning reviewer's 136453 item 5): the core's answer word for an application of a
    # shape this profile does not read yet (serve/kernel_status.py: missing_method, ours), read on every surface
    (_PY, 'answer_word', 'folder_not_a_tried_application'):
        'the application in this folder is not written in a form this profile reads yet, so no rule is decided'}
# FINAL-SERIES-1 (the meaning reviewer's ruling, entry-2's bus record 136187): the Python interpreter turn's step, from
# one source for both floors so the two cannot drift. NEXT-STEP-MENDS-1's INTERPRETER_RELEASE_STEP (206 characters) is
# the head and the tail; the pair's step for interpreter_files_not_looked_at adds the one clause (244 characters), and
# on the strict floor, where files not looked at would give only an assumed release, the step is
# INTERPRETER_RELEASE_STEP without it (representation_step).
_RELEASE_STEP_HEAD = ('state the Python release your app runs on, as three numbers such as 3.12.4, in your declaration '
                      '(.assure/declaration.json with the Action, raw/declaration.json with the API)')
_RELEASE_STEP_FILES = ', or send the files it did not look in'
_RELEASE_STEP_TAIL = '; DECLARATIONS.md names the field'
_PY_NOT_LOOKED_AT = (_PY, 'interpreter_files_not_looked_at', None)
KERNEL_PAIR_STEPS = {
    _PY_NOT_LOOKED_AT: _RELEASE_STEP_HEAD + _RELEASE_STEP_FILES + _RELEASE_STEP_TAIL,
    # the act is the requirement line (claims.rs 727-733); unreachable while Assure hands the kernel no reading grades
    ('postgresql-declared-model', 'reading_below_asked', None): _REQUIREMENT_LINE_STEP,
    (_PY, 'reading_below_asked', None): _REQUIREMENT_LINE_STEP,
    # LOCK-DISAGREEMENT-READ-1 (136383, set A): shown after the core's own sentence where the road carries it
    # (representation_step)
    (_PY, 'premise_unfooted', 'pysyn.pinned_package_version_disagrees'): 'Make the two releases agree.'}
# serve/kernel_status.py BESIDE, and (LOCK-DISAGREEMENT-READ-1) CAUSE_BESIDE, whose member the Python road writes on the
# entry only where a row keys the claim by its cause's construct, with the core's sentence beside it as _CAUSE_WORK
# (serve/kernel_answer_python.py CAUSE_WORK) where it passed the guard
_BESIDE_MEMBER = {'answer_word': 'answer_word', 'answer_uncertain': 'answer_reason',
                  'premise_unfooted': 'cause_construct'}
_CAUSE_MEMBERS = ('cause_construct',)
_CAUSE_WORK = 'cause_work'


def kernel_pair(profile_id, readings, row):
    """STEP-WORDS-1: (profile, code, word beside it) of a row whose reason is the kernel's code (`reason_code`), the
    word read from its readings entry by the member serve/kernel_status.py BESIDE names; None for any other row."""
    code = reason_code(readings, row)
    if code is None:
        return None
    entry = _pr_reading_ob({'readings': readings}, row) or {}
    member = _BESIDE_MEMBER.get(code)
    beside = entry.get(member) if member else None
    return profile_id, code, beside if isinstance(beside, str) else None


def kernel_pair_words(env, row):
    """NOT-DECIDED-PAIR-WORDS-1: the plain words KERNEL_PAIR_WORDS keeps for a row's kernel pair (`kernel_pair`), or
    None. The one lookup the pull-request comment (`_pr_unchecked_words`) and the list of rules not decided
    (`rules_not_decided`) both read, so the two surfaces cannot drift."""
    return KERNEL_PAIR_WORDS.get(kernel_pair(env.get('profile'), env.get('readings'), row))


def kernel_cause_pair_words(env, entry):
    """LOCK-DISAGREEMENT-READ-1: `kernel_pair_words` of the row a not-established entry ({machine, id}) stands for,
    where its reading entry carries a member of _CAUSE_MEMBERS (the status table keyed it by its cause's construct);
    else None, so every other entry's reason words are as before."""
    if not isinstance(env, dict) or not isinstance(entry, dict):
        return None
    row = next((r for r in _rows(env) if r.get('machine') == entry.get('machine') and r.get('id') == entry.get('id')),
               None)
    reading = _pr_reading_ob(env, row) if row is not None else None
    if not isinstance(reading, dict) or not any(isinstance(reading.get(m), str) for m in _CAUSE_MEMBERS):
        return None
    return kernel_pair_words(env, row)


def entry_pair_words(env, entry):
    """DECLARATION-JUDGE-1: `kernel_pair_words` of the row a not-established entry ({machine, id}) stands for, or
    None; the reason words of an entry of a class other than representation read it (`reason_words`)."""
    if not isinstance(env, dict) or not isinstance(entry, dict):
        return None
    row = next((r for r in _rows(env) if r.get('machine') == entry.get('machine') and r.get('id') == entry.get('id')),
               None)
    return kernel_pair_words(env, row) if row is not None else None


def kernel_work(readings, row):
    """STEP-WORDS-1: the kernel's own `answer_item.work` the road carried on the row's entry, a non-empty text, or
    None."""
    item = (_pr_reading_ob({'readings': readings}, row) or {}).get('answer_item')
    work = item.get('work') if isinstance(item, dict) else None
    return work.strip() if isinstance(work, str) and work.strip() else None


def _premise_floor(readings):
    """The premise floor of the new core's run the readings carry (`kernel_run.premise_floor`, as kernel_premise_lines
    reads it), or None: no run, or no floor stated, is the general case."""
    run = readings.get('kernel_run') if isinstance(readings, dict) else None
    return run.get('premise_floor') if isinstance(run, dict) else None


def representation_step(profile_id=None, readings=None, row=None):
    """STEP-WORDS-1: the next step of a `representation` row on the new core's road. A cause-specific step
    carries the kernel's guarded claim sentence when it fits. Other rows use `answer_item.work` where available,
    then the pair's step (`KERNEL_PAIR_STEPS`), then the profile or class fallback."""
    if row is not None:
        pair = kernel_pair(profile_id, readings, row)
        step = KERNEL_PAIR_STEPS.get(pair)
        if step is not None and pair[1] == 'premise_unfooted':
            # LOCK-DISAGREEMENT-READ-1 (136383): the guarded claim sentence and its step take precedence over the
            # generic answer item's work.
            work = (_pr_reading_ob({'readings': readings}, row) or {}).get(_CAUSE_WORK)
            joined = '%s %s' % (work, step) if isinstance(work, str) and work else None
            return joined if joined is not None and len(joined) <= CAP else step
        work = kernel_work(readings, row)
        if work is not None:
            return work
        if step is not None and pair == _PY_NOT_LOOKED_AT and _premise_floor(readings) == 'strict':
            return INTERPRETER_RELEASE_STEP          # FINAL-SERIES-1 (136187): strict, no "or send the files" clause
        if step is not None:
            return step
    if profile_id == _PY:
        return _PYTHON_KERNEL_INPUT_ACTION
    # FINAL-SERIES-1 row 233 (entry-2's ruling 136185, choice C): where the chain has no step of its own for the row,
    # the class's fallback gives way to NEXT-STEP-MENDS-1's step for the profile on the new core's road
    return kernel_representation_step(profile_id, readings) or representation_action(profile_id)


def _refusal_pointer(entries):
    """The python-auth step for a structural refusal's entries (`_refusals`, non-empty): the pin, the stage-1 token's
    step, the registration rewrite, or review that line / those lines."""
    first = entries[0]['cls']
    return (_PYTHON_PIN_ACTION if entries[0]['library']
            else _STAGE1_ACTIONS[first] if first in _STAGE1_ACTIONS
            else _PYTHON_REGISTRATION_LINE_ACTION if first == 'dynamic_registration'
            else _PYTHON_LINE_ACTION if len(_shown_refusals(entries)) == 1 else _PYTHON_LINES_ACTION)


# Issue #4731: the checker's structural refusal classes (assure/checkers/python-auth-declared-model REFUSAL_CLASSES and
# the stage-1 tokens) in plain words, from this closed table only; an unlisted class reads REFUSAL_FALLBACK.
REFUSAL_WORDS = {
    'unrecognised_session_op': 'a session operation Assure does not read yet',
    'unrecognised_credential_op': 'a credential operation Assure does not read yet',
    'unattributed_session_write': 'a session write Assure cannot attribute to a route',
    'unattributed_credential_write': 'a credential write Assure cannot attribute to a route',
    'unsupported_server_idiom': 'a server idiom Assure does not read yet',
    'unrecognised_import': 'an import Assure does not read yet',
    'dynamic_registration': 'a route registered at run time',
    'unknown_registration_form': 'a route registration Assure does not read yet',
    'conditional_registration': 'a route registered only under a condition',
    'undeclared_app_object': 'an app object the declaration does not name',
    'unknown_decorator': 'a guard Assure does not read yet',
    'unknown_guard_form': 'a guard Assure does not read yet',
    'guard_shape': 'a guard of a shape Assure does not read yet',
    'definition_absent': 'a name whose definition is not in the repository',
    'ambiguous_definition': 'a name with more than one definition',
    'definition_mismatch': 'a definition that does not match the declaration',
    'shadowed_name': 'a name the repository shadows',
    'shadowed_import': 'an import the repository shadows',
    'reflection_primitive': 'a reflective call Assure does not follow',
    'unresolved_call': 'a call Assure could not resolve',
    'call_depth': 'a call chain deeper than Assure follows',
    'app_object_escape': 'an app object passed where Assure cannot follow it',
    'attribute_store': 'an attribute store Assure does not follow',
    'credential_kind_unsupported': 'a kind of credential Assure does not read yet',
    'parser_unavailable': 'a file no parser is available for',
    'parse_error': 'a file Assure could not parse',
    'language_unsupported': 'a language Assure does not read yet',
    'library_version_unresolved': 'a library whose version Assure could not resolve',
    'outside_view': 'a session operation outside any view',
    # r1 MEDIUM-1: the stage-1 tokens the checker writes into a reason (its own words: disclosure.py)
    'unregistered_blueprint': 'a blueprint whose registration Assure cannot place',
    'session_write_without_identity': 'a session write with no identity key declared',
    'dynamic_registration_loop': 'routes registered in a loop'}
REFUSAL_FALLBACK = 'a line Assure does not read yet'
# r1 MEDIUM-1: the stage-1 tokens that carry no line ('<token> (<module>, 0, <name>)', '<token> (<field>)'), in words
_STAGE1_REFUSAL = re.compile(r'(declared_app_object_unbound) \(([^,()\r\n]{1,200}), 0, ([^,()\r\n]{1,80})\)'
                             r'|(no_routes_extracted) \(([^,()\r\n]{1,80})\)')
_STAGE1_ACTIONS = {'declared_app_object_unbound': "fix the declaration's `app_objects` module or name and resubmit",
                   'no_routes_extracted': ("check that the declaration's `app_roots` and `app_objects` point at the "
                                           'served app and resubmit')}
# issue #7160: the python-auth steps a row's own action may end on ('<refusal words>; <step>')
_PYTHON_STEPS = (_PYTHON_INPUT_ACTION, _PYTHON_LINE_ACTION, _PYTHON_LINES_ACTION, _PYTHON_PIN_ACTION,
                 _PYTHON_REGISTRATION_LINE_ACTION, _PYTHON_BOUND_ACTION) + tuple(_STAGE1_ACTIONS.values())
_SPAN = re.compile(r'`([A-Za-z0-9_./:()\-\' ,=\[\]{}"]{1,250})`')
# r1 HIGH-1: a call the customer wrote, whatever its arguments ('Api(app, prefix=\'/v1\')'), named before the
# checker's own explanation
_REFUSAL_CALL = re.compile(r'[A-Za-z_][A-Za-z0-9_.]{0,79}\([^`\r\n]{0,160}\)')
_REFUSAL_PIN = re.compile(r'([A-Za-z_][A-Za-z0-9_.]{0,79}) is read only under a pinned release: ')
# u2: the names an explanation quotes from the customer's input: the keywords an Api call takes ('it takes a, b')
_REFUSAL_TAKES = re.compile(r'\bit takes ((?:[A-Za-z_][A-Za-z0-9_]{0,79}|None)(?:, (?:[A-Za-z_][A-Za-z0-9_]{0,79}|None))*)')
_RAW_CODE = re.compile(r'\b[a-z]+(?:_[a-z0-9]+)+\b')
MAX_REFUSAL_WORDS = 2               # r1 MEDIUM-1: the first two entries in words (the registration site too), then more


_REFUSAL_WHY_CLIP = 120
_REFUSAL_PIN_CLIP = 240


def _clip_words(text, n):
    """`text` when it fits in `n` characters, else its words that fit, then ' …'."""
    if len(text) <= n:
        return text
    cut = text[:n]
    return (cut[:cut.rindex(' ')] if ' ' in cut else cut) + ' …'


def _balanced(text):
    """`text` without the closing parentheses at its end that it never opened."""
    while text.endswith(')') and text.count(')') > text.count('('):
        text = text[:-1]
    return text


def _entry_body(text, start):
    """The text of a structural entry from `start` (after '<line>,') to the parenthesis that closes the entry, or
    to the end of `text` when the reason was cut."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            if depth == 0:
                return text[start:i]
            depth -= 1
    return text[start:]


def _split_why(body):
    """(thing, explanation) at the first ': ' outside brackets, or (body, None)."""
    depth = 0
    for i, c in enumerate(body):
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
        elif c == ':' and depth == 0 and body[i + 1:i + 2] == ' ':
            return body[:i], body[i + 2:]
    return body, None


def _refusals(reason):
    """The structural entries of `reason`, in order: dicts of `cls`, `source`, `line`, `what` (the thing it names when
    it is a plain name or a call the customer wrote, else None), `why` (the checker's own explanation after
    '<what>: ', else None), `library` (the library the entry says is read only under a pinned release, else None),
    and for a stage-1 token with no line (`stage1`) its module or field and name. The pin is looked for in the whole
    entry, never only in a parsed `<what>` (r1 HIGH-1)."""
    text = str(reason or '')[:_STRUCTURAL_REASON_CLIP]
    found, end = [], 0
    for m in _STRUCTURAL_REFUSAL.finditer(text):
        if m.start() < end:
            continue
        body = _entry_body(text, m.end())
        end = m.end() + len(body)
        raw = body.strip()
        what, why = (raw, None) if _PR_UNREAD_WHAT.fullmatch(raw) else (None, None)
        if what is None:
            thing, why = _split_why(raw)
            if why is not None:
                why = _balanced(why.strip()).replace('`', '')
                thing = thing.strip()
                what = thing if _PR_UNREAD_WHAT.fullmatch(thing) or _REFUSAL_CALL.fullmatch(thing) else None
        pin = _REFUSAL_PIN.search(raw)
        if pin and why is None:
            why = _balanced(raw[pin.start():]).replace('`', '')
        found.append({'pos': m.start(), 'cls': m.group(1), 'source': m.group(2).strip(), 'line': m.group(3),
                      'what': what, 'why': why, 'library': pin.group(1) if pin else None})
    for m in _STAGE1_REFUSAL.finditer(text):
        found.append({'pos': m.start(), 'cls': m.group(1) or m.group(4), 'stage1': (m.group(2) or m.group(5),
                      m.group(3)), 'library': None})
    return sorted(found, key=lambda e: e['pos'])


def _first_refusal(reason):
    """The first entry of `_refusals(reason)`, or None."""
    entries = _refusals(reason)
    return entries[0] if entries else None


def _entry_words(e, files):
    """One entry of `refusal_words`, after 'Assure could not read '."""
    if 'stage1' in e:
        where, name = e['stage1']
        if e['cls'] == 'no_routes_extracted':
            return 'any route in the declared app roots (with no route, no obligation can be checked)'
        return ('the declared app object `%s` in module `%s` (the declaration names an object Assure cannot find, so '
                'its routes are not read)' % (name.replace('`', '').strip(), where.replace('`', '').strip()))
    source, line, what, why = e['source'], e['line'], e['what'], e['why']
    prefix = ''
    if '/' not in source:
        literal = source.endswith(('.py', '.html'))
        candidates = source_candidates(source, files)
        if len(candidates) == 1:
            source = next(iter(candidates))
        elif len(candidates) > 1 or not literal:
            prefix = 'source ' if literal else 'module '
    phrase = REFUSAL_WORDS.get(e['cls'], REFUSAL_FALLBACK)
    if why:                             # the pin cause alone when it names one: it is what the customer can change
        pin = _REFUSAL_PIN.search(why)
        why = _clip_words(_balanced(why[pin.start():]), _REFUSAL_PIN_CLIP) if pin else _clip_words(why, _REFUSAL_WHY_CLIP)
        # u2: a code span only for a name the explanation quotes (the pinned library, the customer's keywords),
        # never for the checker's own words; an explanation with any other code in it is left out, the phrase kept
        names = {pin.group(1)} if pin else set()
        takes = _REFUSAL_TAKES.search(why)
        names |= set(takes.group(1).split(', ')) if takes else set()
        names = sorted((n for n in names if '_' in n), key=len, reverse=True)
        if names:
            why = re.sub(r'(?<![A-Za-z0-9_.`])(%s)(?![A-Za-z0-9_`])' % '|'.join(map(re.escape, names)), r'`\1`', why)
        if _RAW_CODE.search(re.sub(r'`[^`]*`', '', why)) is None:
            phrase = why if pin else '%s: %s' % (phrase, why)
        elif pin:                       # r1 HIGH-1: the pin is said even when the rest of its reason is code
            phrase = '`%s` is read only under a pinned release' % pin.group(1)
    shown = what.replace('`', '') if what else None
    return '%s at %s`%s:%s` (%s)' % ('`%s`' % shown if shown and _SPAN.fullmatch('`%s`' % shown) else 'a line',
                                     prefix, source.replace('`', ''), line, phrase)


def refusal_words(reason, files=()):
    """'Assure could not read `<what>` at `<path>:<line>` (<plain phrase>)' for the first structural refusals in
    `reason` (`<class> (<module>, <line>, <what>)`; r1 MEDIUM-1: up to MAX_REFUSAL_WORDS, joined by ' and ', and the
    stage-1 tokens that carry no line), the module resolved as `representation_action` does (`source_candidates`; none
    or several: 'module <name>' or 'source <name>'), the phrase from REFUSAL_WORDS, then the checker's own explanation
    of `<what>` when it gives one (rescue a3, r1 HIGH-1: a library pin the cause names stays said, whatever the call's
    arguments), with each name it quotes from the customer's input or a library a code span, and left out when it
    carries any other code (u2); then ', and other lines' when the reason names more. The customer's names sit in
    code spans, never rewritten; None when `reason` names no structural refusal. The reason itself is never changed."""
    entries = _refusals(reason)
    if not entries:
        return None
    shown = _shown_refusals(entries)
    return 'Assure could not read %s%s' % (' and '.join(_entry_words(e, files) for e in shown),
                                           ', and other lines' if len(entries) > len(shown) else '')


def _shown_refusals(entries):
    """The entries `refusal_words` says: a pin cause alone (it is the step), else up to MAX_REFUSAL_WORDS at
    different places (a second entry at the same line as the first adds no place)."""
    room = 1 if entries[0]['library'] else MAX_REFUSAL_WORDS
    shown, places = [], set()
    for e in entries:
        place = (e.get('source'), e.get('line'), e.get('stage1'))
        if place not in places and len(shown) < room:
            places.add(place)
            shown.append(e)
    return shown


def _esc_spans(s):
    """`_esc_line` for text that carries `refusal_words` code spans: each span of a name or locator stays a code span."""
    s = '' if s is None else str(s)
    out, pos = [], 0
    for m in _SPAN.finditer(s):
        out.append(_esc_line(s[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(_esc_line(s[pos:]))
    return ''.join(out)


def _refusal_md(env, reason):
    """The Markdown of a structural `reason`: the text before its 'incomplete reading:' (escaped), then
    `refusal_words`; None when the reason names no structural refusal."""
    if env.get('profile') != 'python-auth-declared-model':      # the checker's classes; another profile's reason stays
        return None
    files = (env.get('input') or {}).get('files', ()) if isinstance(env.get('input'), dict) else ()
    words = refusal_words(reason, files)
    if words is None:
        return None
    lead = str(reason)[:_first_refusal(reason)['pos']].rstrip()
    lead = lead[:-len('incomplete reading:')].rstrip() if lead.endswith('incomplete reading:') else lead
    return (esc(lead) + ' ' if lead else '') + _esc_spans(words)


# coordination 2102 A22: who can establish each class, and what it needs (not_observed: 'collect <locator>';
# missing_baseline: the major; representation: the row's reason). `unsupported` (A25): the product's own limits.
CLASS_OWNERS = {'not_observed': 'agent', 'needs_intent': 'operator', 'missing_baseline': 'symbolia',
                'not_observable_at_pin': 'symbolia',
                'missing_method': 'symbolia', 'representation': 'agent'}
CLASS_NEEDS = {'needs_intent': 'a requirements.md sentence', 'missing_baseline': 'a pinned baseline for major %s',
               'not_observable_at_pin': 'a collector successor that observes it',
               'missing_method': 'a method for this input shape', 'representation': 'a faithful input: %s'}
UNSUPPORTED_CLASSES = ('representation', 'missing_method')


def _rows(env):
    return [r for r in env.get('rows') or [] if isinstance(r, dict)]


def _read_set(env):
    m = _machines(env)
    return set(m['read']) if m is not None else {r.get('machine') for r in _rows(env)}


def gate_stopped(envelope):
    """True when the input-integrity gate stopped the whole run (issue #7951): `a0` is set and no machine in
    `machines.read` carries a row of a verdict status (`_verdicts`). An envelope with `a0` and no `machines` block
    counts as stopped. Main's assembler refuses every machine whenever `a0` is set, so on every envelope it produces
    this is exactly `a0 is not None`."""
    env = envelope if isinstance(envelope, dict) else {}
    if env.get('a0') is None:
        return False
    m = _machines(env)
    if m is None:
        return True
    read, verdicts = set(m['read']), _verdicts(env)
    return not any(r.get('machine') in read and r.get('status') in verdicts and not turned(r) for r in _rows(env))


def could_not_look(envelope):
    """True when nothing could be read at all: the input-integrity gate stopped the check (`gate_stopped`: `a0` and no
    machine read), no machine was read, or a row with a selected scope observed none of its units (DESIGN-004 section
    1 row 3 as corrected by the remodel lane for serve-016: "no machine read, OR a scoped row with no unit observed").
    An envelope without `machines` looked unless `a0` is set or its scope observed nothing."""
    env = envelope if isinstance(envelope, dict) else {}
    if gate_stopped(env):
        return True
    sc = _scope(env)
    if sc is not None and not sc['observed']:
        return True
    m = _machines(env)
    return m is not None and (not m['read'] or not decided_rows(env))


def decided_rows(envelope):
    """The rows that decide a rule: a row of a verdict status, vacuous included, on a machine that was read, that is
    not turned (`turned`). A vacuous row decides its rule: nothing in the change fell in its scope (the chief of
    staff's reading B), but only while no other rule went undecided: when the only such rows are vacuous and any other
    obligation row decided no rule, none of them decides (VACUOUS-ONLY-NO-READING-1, the Director's (c) as the chief
    of staff's 131028 reads it). A run with none of them reached no reading of the change, whatever its rows say: it
    takes the no-reading road in full (`could_not_look`: exit 3, yellow), never a clean pass and never a stop."""
    env = envelope if isinstance(envelope, dict) else {}
    read, deciding = _read_set(env), _verdicts(env)
    rows = [r for r in _rows(env) if r.get('status') in deciding and r.get('machine') in read and not turned(r)]
    if any(r.get('status') != 'vacuous' for r in rows):
        return rows
    kept = {id(r) for r in rows}
    if any(id(r) not in kept and not is_machine_refusal(r) for r in _rows(env)):
        return []
    return rows


# COLLECTED-REPRESENTATION-YELLOW-1: the file an upload of collected files carries (the collector's side file)
COLLECTED_SIDE_FILE = 'raw/COLLECTION-SIDECAR.json'
REPRESENTATION = 'representation'


def collected_unrepresented(envelope):
    """COLLECTED-REPRESENTATION-YELLOW-1 (the meaning reviewer's 136280 item 2; RULINGS-17 items 6 to 10): True for an
    answer of the new core's road (`_kernel_road`) over collected files (the upload's `input.files` names
    COLLECTED_SIDE_FILE) whose rules the core tried are at least one and each `representation` and not turned, on a
    profile with no core-road representation step of its own (`kernel_representation_step` None: declared
    PostgreSQL's representation can come from its declaration, which re-collecting cannot change). A rule the core
    tried is an obligation row that is neither vacuous, nor a machine's refusal, nor of the class NOT_BUILT: a rule the
    core has not built says nothing about the customer's files (RULINGS-19 item 1). The class is read from the row's
    own reason, the core's word NOT_BUILT_REASON (its status is missing_method; its not-established entry may carry
    another class: the status table classes HBA-6's not_observable_at_pin on observed PostgreSQL). The core could not
    read the collected files as collected, so the run takes the yellow road's own words (`could_not_look`), never
    "decided no rule". Made from the core's statuses and the envelope's own fields; no `a0` is read or set."""
    env = envelope if isinstance(envelope, dict) else {}
    if not _kernel_road(env) or kernel_representation_step(env.get('profile'), env.get('readings')) is not None:
        return False
    files = env.get('input').get('files') if isinstance(env.get('input'), dict) else None
    if not any(isinstance(f, dict) and f.get('path') == COLLECTED_SIDE_FILE for f in files or ()):
        return False
    tried = [r for r in _rows(env) if not is_machine_refusal(r) and r.get('status') != 'vacuous'
             and r.get('reason') != NOT_BUILT_REASON]
    return bool(tried) and all(r.get('status') == 'representation' and not turned(r) for r in tried)


def decided_no_rule(envelope):
    """True when the run read its machines and decided no rule (`decided_rows` empty), the gate did not stop it and a
    selected scope observed its units: the road `could_not_look` takes for a run that looked and reached no reading,
    whose words say so (NO_RULE_DECIDED_WORDS) in the place of "nothing could be read".
    COLLECTED-REPRESENTATION-YELLOW-1: False for a run whose collected files the core could not represent
    (`collected_unrepresented`), which reads the yellow road's words."""
    env = envelope if isinstance(envelope, dict) else {}
    m = _machines(env)
    sc = _scope(env)
    return (m is not None and bool(m['read']) and not gate_stopped(env) and not (sc is not None and not sc['observed'])
            and not decided_rows(env) and not collected_unrepresented(env))


def all_vacuous(envelope):
    """True when the run has obligation rows and every one is a vacuous reading, not turned, on a machine that was
    read: a decided answer (green, exit 0) in which nothing in the change fell in the scope of a rule (the chief of
    staff's reading B). Its headline, step and meaning sentence say so (ALL_VACUOUS_*)."""
    env = envelope if isinstance(envelope, dict) else {}
    rows = [r for r in _rows(env) if not is_machine_refusal(r)]
    read = _read_set(env)
    return bool(rows) and all(r.get('status') == 'vacuous' and r.get('machine') in read and not turned(r) for r in rows)


ALL_VACUOUS_HEADLINE = 'Nothing in this change falls in the scope of the rules Assure reads.'
ALL_VACUOUS_STEP = ('No action from this run: every rule Assure reads had nothing in this change to apply to; this says '
                    'nothing about anything outside those rules.')
ALL_VACUOUS_MEANING = ('Nothing in your %s falls in the scope of the rules Assure reads, so each rule had nothing to '
                       'apply to.')
# The summary's top action on the road of a run that decided no rule (`check_summary.build_summary`): the rules not
# decided, each with its reason where the row records one (reader-4's 131043); the run details when none is listed
NO_RULE_DECIDED_TOP_ACTION = "Read the rules Assure did not decide, with each rule's reason where recorded."
NO_RULE_DECIDED_TOP_ACTION_EMPTY = 'Read the run details: no rule was decided.'


# The words of that road: the yellow line's reason and action ('<reason>; <action>', `_could_not_look_words`), the
# meaning sentence under it, and the policy line of the agents' reading.
NO_RULE_DECIDED_WORDS = ('no rule decided: Assure decided no rule; each rule it did not decide is listed below, with '
                         'its reason where recorded')
NO_RULE_DECIDED_MEANING = 'Assure read the %s and decided no rule, so nothing below is a finding about your %s. %s'
NO_RULE_DECIDED_POLICY = 'No reading: Assure decided no rule, so the job stops with exit %s.'


# The reason a rule was not decided, from the kernel's own cause on the row, and the words for a row whose claim
# carries none. Each turned cause is Assure's to finish, so none asks anything of the customer and none has a next step.
NOT_DECIDED_REASONS = {
    'premise_unfooted': ('The premise of this rule is not yet footed. That is for Assure to do; nothing is asked of '
                         'you.'),
    'reading_below_asked': ('The reading Assure made of this rule falls short of what the rule asks. That is for '
                            'Assure to do; nothing is asked of you.'),
    'read_back_unchecked': ('Assure could not check back the reading it made of this rule. That is for Assure to do; '
                            'nothing is asked of you.'),
}
NOT_DECIDED_NO_CAUSE = 'Assure did not decide this rule.'
NOT_DECIDED_HEAD = 'Rules Assure did not decide'


def rules_not_decided(envelope):
    """One {machine, id, reason, next_step} per obligation row that decided no rule (`decided_rows`), in row order:
    the reason from the kernel's cause on the row (NOT_DECIDED_REASONS), else NOT_DECIDED_NO_CAUSE; next_step None, as
    no cause carried today has a step that would make the rule decidable. A vacuous row on a read machine (nothing to
    check) and a machine's own refusal line are not listed. COLLECTED-REPRESENTATION-YELLOW-1: on the new core's road a
    row whose not-established entry is `representation` reads that class's words as a sentence and the entry's own step
    (was: NOT_DECIDED_NO_CAUSE and no step); NOT-DECIDED-PAIR-WORDS-1: where its kernel pair has plain words
    (`kernel_pair_words`, the pull-request comment's own lookup), those words in their place."""
    env = envelope if isinstance(envelope, dict) else {}
    read = _read_set(env)
    deciding = {id(r) for r in decided_rows(env)}
    # STATUS-TRUTH-1: a row whose not-established entry is of a class serve/kernel_status.py `kernel_class` reads gives
    # that class's sentence, and a named place as its step; COLLECTED-REPRESENTATION-YELLOW-1: and on the new core's
    # road, a representation entry
    stepped = (NOT_BUILT, PART_UNREAD, REPRESENTATION) if _kernel_road(env) else (NOT_BUILT, PART_UNREAD)
    classed = {(e.get('machine'), e.get('id')): e for e in env.get('not_established') or ()
               if isinstance(e, dict) and e.get('reason_class') in stepped}
    out = []
    for r in _rows(env):
        if id(r) in deciding or is_machine_refusal(r) or (r.get('status') == 'vacuous' and r.get('machine') in read):
            continue
        cause = r.get('reason') if isinstance(r.get('reason'), str) else None
        reason, step = NOT_DECIDED_REASONS.get(cause, NOT_DECIDED_NO_CAUSE), None
        e = classed.get((r.get('machine'), r.get('id')))
        if e is not None:
            step = e.get('action') if isinstance(e.get('action'), str) and e.get('action') else None
            reason = _sentence((kernel_pair_words(env, r) or REASON_WORDS[REPRESENTATION])
                               if e['reason_class'] == REPRESENTATION
                               else NOT_BUILT_WORDS if e['reason_class'] == NOT_BUILT
                               else PART_UNREAD_NAMED_WORDS if step else PART_UNREAD_WORDS)
        elif kernel_pair_words(env, r) is not None:     # DECLARATION-JUDGE-1: a pair of another class, its own words
            reason = _sentence(kernel_pair_words(env, r))
        out.append({'machine': r.get('machine'), 'id': r.get('id'), 'reason': reason, 'next_step': step})
    return out


def rules_not_decided_lines(envelope):
    """The job summary's lines for the verdict's `rules_not_decided`: a heading, then "- <name> (<id>): <reason>" per
    rule, with " Next step: <step>" only where one is set; [] when the verdict lists none."""
    env = envelope if isinstance(envelope, dict) else {}
    entries = [e for e in env.get('rules_not_decided') or () if isinstance(e, dict)]
    if not entries:
        return []
    out = ['### %s' % NOT_DECIDED_HEAD, '']
    for e in entries:
        ob_id = e.get('id')
        name = (_pr_words(env, ob_id, 'short_name') or _pr_phrase(env, ob_id)) if isinstance(ob_id, str) else None
        name = name.strip().rstrip('.') if isinstance(name, str) and name.strip() else None
        words = '%s (%s): %s' % (_clip(name) if name else 'Rule', _clip(ob_id), e.get('reason') or NOT_DECIDED_NO_CAUSE)
        if isinstance(e.get('next_step'), str) and e['next_step']:
            words += ' Next step: %s' % e['next_step']
        out.append('- %s' % _esc_line(words))
    return out + ['']


_VERDICTS_DEFAULT = ('holds', 'fails', 'deviates', 'vacuous')


KERNEL_WORD = 'kernel_word'
TURNED_WORD = 'not_established'
TURNED_STATUS = 'missing_method'
INTERPRETER_CLOSER = 'On Enterprise: confirm the Python release used to run the application.'
# NEXT-STEP-MENDS-1 (P-1): the step of a not-established row the interpreter item turned (its reason one of
# claims_floor.INTERPRETER_TURNS, the claim carrying `assumed`). The core turns a claim at that item only where the
# declaration states no release (OpenPremise e2d51cdf kernel/src/claims.rs interpreter_reading: no fact of
# pysyn.declared_interpreter_release and no gap of its construct), and every Python stack's declaration states it in one
# top-level member (kernel/src/pysyn/declared_release.rs MEMBER; three numbers), so stating it changes the row on every
# plan. The member is named in plain words, as every line a python-auth customer reads names a declaration field
# (issue #3118's rail; action/declaration_draft.py's phrase for it); DECLARATIONS.md names the field.
INTERPRETER_RELEASE_STEP = _RELEASE_STEP_HEAD + _RELEASE_STEP_TAIL   # FINAL-SERIES-1: one source (136187)


def interpreter_asks(work, row):
    """NEXT-STEP-MENDS-1 (P-1): the step of a not-established python-auth row from its premise work `work`
    (serve/envelope.py): INTERPRETER_CLOSER read as INTERPRETER_RELEASE_STEP where `row` carries `assumed` (an
    interpreter turn), each other closer as it is, joined as before."""
    assumed = isinstance(row, dict) and bool(row.get('assumed'))
    return ' '.join(INTERPRETER_RELEASE_STEP if assumed and w == INTERPRETER_CLOSER else w for w in work)


def turned(row):
    """A turned row: the rows in tests/serving/test_entry_switch_observed.py."""
    return (isinstance(row, dict) and row.get(KERNEL_WORD) == TURNED_WORD
            and row.get('status') in _VERDICTS_DEFAULT + ASSUMED_GRADES
            and (row.get('reason') in ('premise_unfooted', 'reading_below_asked', 'read_back_unchecked', None, '')
                 or (row.get('reason') == 'answer_word' and row.get('status') == 'vacuous')))


TURNED_WORDS = label(TURNED_WORD)


def turned_count(rows):
    """The turned rows counted: the rows in tests/serving/test_entry_switch_observed.py."""
    return len([r for r in rows or () if turned(r) and r.get('id') is not None])


def shown_status(row):
    """A row's status in words: the rows in tests/serving/test_entry_switch_observed.py."""
    return TURNED_WORDS if turned(row) else label((row or {}).get('status'))


def _verdicts(env):
    v = (env.get('vocabulary') or {}).get('verdict_statuses') if isinstance(env.get('vocabulary'), dict) else None
    return (set(v) if isinstance(v, list) else set(_VERDICTS_DEFAULT)) | {'vacuous'}


# REFUTATION-028-R3, R3-1: a row of a verdict status the checker kept on a machine it refused is read, on every
# surface, as what the not-established list calls it: not observed. These statuses stop the job on it when fail-on
# names them (the not-observed class of the closed table).
KEPT_READ_AS = 'not_observed'
# REFUTATION-028-R4, R4-1: a met status on a read machine is never a disproof or a choice to stop, under any vocabulary
# or fail-on (one kept on a refused machine is read as not observed: `kept_on_refused`; R5-5)
ASSUMED_HOLDS = ('holds_on_assumed_interpreter', 'holds_on_assumed_code')
ASSUMED_DISPROVEN = ('disproven_on_assumed_interpreter', 'disproven_on_assumed_code')
ASSUMED_GRADES = ASSUMED_HOLDS + ASSUMED_DISPROVEN
GRADE_JOIN = ' and '                  # one requirement on two grades names both: "holds on assumed interpreter and ..."
POSITIVE = ('holds',) + ASSUMED_HOLDS


def assumed_grades(row):
    """S2-1, KEY-RAILS node 3 (D-0484, D-0641: "The assumed grade is never shown as a plain holds"): every assumed
    grade a requirement row carries, distinct, in the order of ASSUMED_GRADES: its `assumed_grades` member (made where
    the row is made, serve/requirements.py `match`) and each of its details' `status`, so a row kept from before the
    member reads the same; () for a row that carries none. A requirement row is a plain holds only when its state is
    holds and this is empty. Every surface that shows, counts, lists or rolls up a requirement as holding asks it,
    and nothing else decides it (tests/serving/test_assumed_requirement_surfaces.py holds every comparison of a state
    with holds in serve/ to its site table)."""
    r = row if isinstance(row, dict) else {}
    member, details = r.get('assumed_grades'), r.get('details')
    carried = [g for g in member if isinstance(g, str)] if isinstance(member, list) else []
    carried += [d.get('status') for d in details if isinstance(d, dict) and isinstance(d.get('status'), str)] \
        if isinstance(details, list) else []
    return tuple(g for g in ASSUMED_GRADES if g in carried)


def _held_on_assumed(rows):
    """[(grades, [row])]: the requirement rows that hold on an assumed grade, each once under the grades it carries
    (`assumed_grades`), in row order, the groups in the order of ASSUMED_GRADES; [] when none does."""
    found = {}
    for r in rows or ():
        grades = assumed_grades(r) if isinstance(r, dict) and r.get('state') == 'holds' else ()
        if grades:
            found.setdefault(grades, []).append(r)
    return sorted(found.items(), key=lambda item: [ASSUMED_GRADES.index(g) for g in item[0]])


def grades_words(grades):
    """The tree's own words for `grades` (`label`), joined: 'holds on assumed code', or both on one requirement."""
    return GRADE_JOIN.join(label(g) for g in grades)


def assumption_lines(row):
    """Rule 2 (SERIES 2 mend 2; D-0641: "a holds under its own word with the one line beneath it"): the lines beneath a
    row's assumed grades, each once, in order, plain, in the words the summary's "Named assumptions" print
    (`kernel_premise_lines`): the row's own (an obligation reading), then each of its details' (a requirement row: every
    obligation it matched, in the order it matched them; a compiled row: every child's, in order). One reading's lines:
    "Assumes Python <release>." for an assumed interpreter, "<class> — <sentence> (<path:line>, ...)" for each piece of
    assumed code, and the premise sentence an assumed-code reading states when it carries no assumed code (the Express
    reading's form); [] for a row that carries none. Every surface that shows an assumed grade gives its lines from
    here (tests/serving/test_assumed_several_obligations.py)."""
    r = row if isinstance(row, dict) else {}
    out = []
    for reading in [r] + [d for d in (r.get('details') if isinstance(r.get('details'), list) else ())
                          if isinstance(d, dict)]:
        lines = []
        interpreter = reading.get('assumed')
        if isinstance(interpreter, dict):
            release = interpreter.get('text')
            lines.append('Assumes Python %s.' % release if release else
                         'The Python interpreter release could not be established.')
        for premise in reading.get('assumed_code') or ():
            if isinstance(premise, dict) and isinstance(premise.get('places'), list):
                places = ', '.join('%s:%s' % (p.get('path'), p.get('line')) for p in premise['places']
                                   if isinstance(p, dict))
                lines.append('%s — %s (%s)' % (premise.get('class'), premise.get('sentence'), places))
        premise = reading.get('premise')
        if (not reading.get('assumed_code') and reading.get('status') in ('holds_on_assumed_code', 'disproven_on_assumed_code')
                and isinstance(premise, str) and premise.strip()):
            lines.append(premise)
        out += [line for line in dict.fromkeys(lines) if line not in out]
    return out


ROLLUP_HELD = 'holds for %d of %d checks'
ROLLUP_GRADE = '; %d %s'
ROLLUP_UNDECIDED = '; %d not decided yet'


def rollup_words(words, undecided=False):
    """Ruling T's roll-up sentence over a goal's or a compiled line's children, one word each (`holds`, the ASSUMED_HOLDS
    grade a child holds on, or another state): 'holds for <plain> of <all> checks', then '; <n> <the grade's words>' for
    each ASSUMED_HOLDS grade a child holds on, in that order, present only when non-zero, then with `undecided` '; <k>
    not decided yet' for the rest. Rule 1 is the callers': a child's word is `holds` only where its state is holds and
    `assumed_grades` returns nothing. proof_tree.rollup says it with `undecided`, serve/requirements_compiler.py
    `rollup` without; assure/declare_proposal.rollup is its word-for-word copy for the drafter, which the package
    boundary keeps apart (tests/engine/test_assure_boundary; test_proof_tree_goals_accept holds the two equal)."""
    words = list(words)
    held = words.count('holds')
    graded = [(g, words.count(g)) for g in ASSUMED_HOLDS]
    rest = len(words) - held - sum(n for _g, n in graded)
    return (ROLLUP_HELD % (held, len(words)) + ''.join(ROLLUP_GRADE % (n, label(g)) for g, n in graded if n)
            + (ROLLUP_UNDECIDED % rest if undecided and rest else ''))
MET = POSITIVE + ('vacuous',)
NOT_OBSERVED_STATUSES = ('not_observed', 'missing_premise')
KEPT_WORDS = 'kept by the checker, read as not observed'


def kept_on_refused(envelope, row):
    """True when `row` is an obligation reading of a verdict status (or vacuous) that the checker kept on a machine
    it refused: coverage, read as not observed (R3-1). False for an envelope without `machines`."""
    env = envelope if isinstance(envelope, dict) else {}
    if not isinstance(row, dict) or row.get('id') is None or _machines(env) is None:
        return False
    return row.get('status') in _verdicts(env) and row.get('machine') not in _read_set(env) and not turned(row)


# ---------- supabase-profile-001: rows the managed provider holds ----------
# The observed PostgreSQL checker lists, on a managed Supabase host, the readings of machines M2, M3, M4 and SU-1 that
# are not verdicts under `readings.supabase.provider_managed` [{id, machine, status, text}]. Serving reads them and never
# derives them: they leave the not-established list, the first line counts them as `provider-managed: n`, they never
# bind an exit under strict or a chosen fail-on, and the summary lists them under their own heading.
PROVIDER_MANAGED_WORDS = 'provider-managed'


def provider_managed(envelope):
    """The well-formed `readings.supabase.provider_managed` entries: each with string `id`, `machine` and `text`, and a
    status that is not a verdict. [] when there are none."""
    env = envelope if isinstance(envelope, dict) else {}
    rd = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    block = rd.get('supabase') if isinstance(rd.get('supabase'), dict) else {}
    out = []
    for e in block.get('provider_managed') if isinstance(block.get('provider_managed'), list) else ():
        if (isinstance(e, dict) and all(isinstance(e.get(k), str) and e.get(k) for k in ('id', 'machine', 'text'))
                and e.get('status') not in _VERDICTS_DEFAULT):
            out.append(e)
    return out


def provider_managed_keys(envelope):
    """{(machine, id)} of `provider_managed`."""
    return {(e['machine'], e['id']) for e in provider_managed(envelope)}


# ---------- serve-077 (3817): the attribution consumer ----------
# OB-ATTRIBUTION-001 (#102) puts `readings.attribution` {rule, platform, extension_members, counts, scope_limits} on the
# observed checker's output and `findings` on every reading whose witnesses name a function: {object, object_kind, owner,
# owner_class (app | unknown | platform | extension), owner_class_basis, property, writers, witness_count, fix {kind,
# statement, then} | null, fix_note}. Serving reads them and never derives them.
OWNER_CLASSES = ('app', 'unknown', 'platform', 'extension')
OTHERS_CLASSES = ('platform', 'extension')          # someone else's: Supabase's or an extension's
PLATFORM_OWNED = 'platform_owned'


def attribution_block(envelope):
    """`readings.attribution` when it is an object, else None."""
    env = envelope if isinstance(envelope, dict) else {}
    rd = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    a = rd.get('attribution')
    return a if isinstance(a, dict) else None


def scope_limits(envelope):
    """The well-formed entries of `readings.attribution.scope_limits`: each with a `machines` list, `text` and
    `action` strings; [] when there are none."""
    a = attribution_block(envelope) or {}
    out = []
    for e in a.get('scope_limits') if isinstance(a.get('scope_limits'), list) else ():
        if (isinstance(e, dict) and isinstance(e.get('machines'), list) and isinstance(e.get('text'), str)
                and isinstance(e.get('action'), str)):
            out.append(e)
    return out


def scope_limited_machines(envelope):
    """The union of the scope limits' machines, within the envelope's own refused machines (3817 contract point 2;
    REFUTATION-PR114-001 L5: a limit naming a read machine never shrinks the denominator)."""
    env = envelope if isinstance(envelope, dict) else {}
    m = _machines(env)
    every = {r.get('machine') for r in m['refused'] if isinstance(r, dict)} if m is not None else None
    out = set()
    for e in scope_limits(env):
        out |= {x for x in e['machines'] if isinstance(x, str) and (every is None or x in every)}
    return out


def reading_findings(envelope, row):
    """The `findings` list of the row's own reading (each a dict with an `owner_class`), or None when the reading
    carries none."""
    env = envelope if isinstance(envelope, dict) else {}
    if not isinstance(row, dict):
        return None
    try:
        rd = (env.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = obs.get(row.get('id')) if isinstance(obs, dict) else next(
            (o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None) if isinstance(obs, list) \
            else None
    except (AttributeError, TypeError):
        return None
    found = ob.get('findings') if isinstance(ob, dict) else None
    if not isinstance(found, list):
        return None
    return [f for f in found if isinstance(f, dict) and f.get('owner_class') in OWNER_CLASSES]


def platform_owned(envelope, row):
    """True when the row is a `fails` reading whose findings are present, non-empty and all platform or extension:
    the disproof is someone else's (3817 contract point 1). A reading with no `findings` is the customer's, as today."""
    if not isinstance(row, dict) or row.get('status') != 'fails':
        return False
    found = reading_findings(envelope, row)
    return bool(found) and all(f.get('owner_class') in OTHERS_CLASSES for f in found)


def _findings_rows(env):
    """[(row, findings)] for every obligation row on a read machine whose reading carries findings, in row order."""
    read = _read_set(env)
    out = []
    for r in _obligation_rows(env):
        if r.get('machine') not in read or r.get('status') in MET:
            continue
        found = reading_findings(env, r)
        if found:
            out.append((r, found))
    return out


def red_findings(envelope):
    """What turns the colour red (DESIGN-004 section 1 row 4; REFUTATION-028 F1, F2), in order, as [(kind, obligation
    id, row or None)]:
    - 'disproven': on a machine that was read (REFUTATION-028-R2, R2-1: one rule for both conditions), every `fails`
      reading, whatever fail-on says, and every reading of a verdict status fail-on names (`deviates`). A `fails` row
      the checker kept on a machine it refused is coverage, never a disproof: the refusal is on the first line and the
      row is listed as not established (class not_observed);
    - 'not_proven': every prove-class obligation of `bias.prove` with no holds on a machine that was read (or
      'disproven' when it reads fails: listed above);
    - 'strict': under the strict preset, every obligation of `bias.security` with no verdict (a verdict status or
      vacuous) on a machine that was read (DD-079 W3: every unresolved security obligation binds, including an
      intent-bound one, reading "depends on what the system is for; state it in requirements.md", and one the pin
      could not observe, reading "not observable at collector pin <pin>"; the coverage count is observability only);
    - 'chosen': every reading of a non-verdict status fail-on names (`not_observed`, `not_collected`'s statuses):
      never "disproven", always "stopped by your choice".
    An obligation is listed once, under its first kind."""
    env = envelope if isinstance(envelope, dict) else {}
    pol = env.get('policy') if isinstance(env.get('policy'), dict) else {}
    words = [s for s in pol.get('fail_on') or () if isinstance(s, str)]
    named = set(words) - {STRICT}
    verdicts = _verdicts(env)
    rows, read = _rows(env), _read_set(env)
    out = [('disproven', r.get('id'), r) for r in rows                    # R4-1: holds and vacuous never are
           if r.get('machine') in read and r.get('status') not in MET and not turned(r)
           and (r.get('status') in ('fails',) + ASSUMED_DISPROVEN or (r.get('status') in named and r.get('status') in verdicts))]
    # serve-077: a platform-owned disproof is listed after the customer's own, so the first line leads with theirs
    out = [f for f in out if not platform_owned(env, f[2])] + [f for f in out if platform_owned(env, f[2])]
    listed = {(r.get('machine'), r.get('id')) for _, _, r in out}
    by_id = {}
    for r in rows:
        if r.get('id') is not None:
            by_id.setdefault(r.get('id'), r)
    bias = env.get('bias') if isinstance(env.get('bias'), dict) else {}
    for i in bias.get('prove') or ():
        r = by_id.get(i)
        if r is not None and ((r.get('machine'), i) in listed
                              or (r.get('status') in POSITIVE and r.get('machine') in read and not turned(r))):
            continue
        out.append(('not_proven', i, r))
    managed = provider_managed_keys(env)
    if STRICT in words:
        named_ids = {i for _, i, _ in out}
        # DD-079 W3: every unresolved security obligation binds, intent-bound and unobservable at the pin included
        for i in list(bias.get('security') or ()):
            r = by_id.get(i)
            if i in named_ids or (r is not None and r.get('status') in verdicts and r.get('machine') in read
                                  and not turned(r)):
                continue
            if r is not None and (r.get('machine'), i) in managed:       # supabase-profile-001: the provider's
                continue
            out.append(('strict', i, r))
    named_ids = {i for _, i, _ in out if i is not None}
    for r in rows:
        key = (r.get('machine'), r.get('id'))
        if key in listed or (r.get('id') is not None and r.get('id') in named_ids) or key in managed:
            continue
        if r.get('status') in named and r.get('status') not in verdicts and not turned(r) \
                and r.get('status') not in MET:                      # a turned row is never filed as chosen
            out.append(('chosen', r.get('id'), r))
        elif kept_on_refused(env, r) and named & set(NOT_OBSERVED_STATUSES):        # R3-1 (i)
            out.append(('chosen', r.get('id'), dict(r, status=KEPT_READ_AS)))
    return out + _requirement_findings(env, out)            # serve-019: the requirement rows, after the readings


# REFUTATION-028-R2, R2-10 (a): the reason for each kind of finding that sets exit 1, in the order the reason is chosen
EXIT_REASONS = (('disproven', 'disproven'), ('not_proven', 'not_proven'), ('strict', 'unresolved_strict'),
                ('chosen', 'stopped_by_choice'))


def _prove_ids(env):
    b = env.get('bias') if isinstance(env.get('bias'), dict) else {}
    return set(b.get('prove') or ())


def binding_reason(envelope, finding):
    """The reason a finding sets exit 1 under the request's fail-on, or None when it does not bind
    (REFUTATION-028-R5, R5-1: one rule; R6-1): a prove-class obligation binds unless it holds on a read machine, whatever
    kind it is listed under, `never` included: `disproven` when it reads fails and fail-on names fails, else
    `not_proven`. Otherwise a disproof of a status fail-on names (`disproven`), a strict finding
    (`unresolved_strict`) and a chosen non-verdict status (`stopped_by_choice`) bind; under `never` nothing else does
    (DD-076 rail 1, heading 2241: the reviewer's Q3 recommendation, Add.1's bias binds the exit). A prove-class obligation whose `fails` reading is platform-owned still binds exit 1
    as `not_proven`: it is red unless proven, and no ownership sets that aside (REFUTATION-PR114-001 L4)."""
    env = envelope if isinstance(envelope, dict) else {}
    pol = env.get('policy') if isinstance(env.get('policy'), dict) else {}
    named = {s for s in pol.get('fail_on') or () if isinstance(s, str)} - {STRICT}
    kind, ob_id, row = finding
    status = row.get('status') if isinstance(row, dict) else None
    if isinstance(row, dict) and row.get('requirement') is not None and kind == 'not_proven':
        return 'not_proven'                        # serve-019: a prove-class requirement binds as its obligation does
    read = _read_set(env)
    held = {r.get('id') for r in _rows(env)
            if r.get('status') in POSITIVE and r.get('machine') in read and not turned(r)}
    named_failure = status in named or (status in ASSUMED_DISPROVEN and 'fails' in named)
    # REFUTATION-028-R6, R6-1: the prove branch only when the obligation holds on no read machine
    if ob_id is not None and ob_id in _prove_ids(env) and ob_id not in held:
        return 'disproven' if kind == 'disproven' and named_failure else 'not_proven'
    if not named and STRICT not in (pol.get('fail_on') or ()):
        return None
    if kind == 'disproven':
        if platform_owned(env, row):                 # serve-077 (3817 point 1): someone else's disproof never binds
            return None
        return 'disproven' if named_failure else None
    return dict(EXIT_REASONS).get(kind)


def binding_findings(envelope):
    """The findings that set exit 1 under the request's fail-on (`binding_reason`)."""
    env = envelope if isinstance(envelope, dict) else {}
    return [f for f in red_findings(env) if binding_reason(env, f) is not None]


def decide(envelope):
    """(colour, exit, reason) for an envelope (serve-016 after REFUTATION-028 and its rounds). The colour says whether
    anything is red: yellow 3 `could_not_look` when nothing could be read and no prove-class obligation is unproven (a
    prove-class obligation where nothing could be read is red, DD-073 Addendum 1); red when anything is in
    `red_findings`; green otherwise. `policy.reason` names the exit's cause and nothing else (R2-2): the binding reason
    first in EXIT_REASONS order (`binding_reason`; a prove-class obligation that does not hold on a read machine binds
    under every fail-on, `never` included); a red finding nothing binds stays red with exit 0, `never` under fail-on
    never, else `disproven`, and the first line says "(exit 0 by your fail-on: ...)"."""
    env = envelope if isinstance(envelope, dict) else {}
    found = red_findings(env)
    unproven = any(k == 'not_proven' for k, _, _ in found)
    looked = not could_not_look(env)
    colour = 'yellow' if not looked and not unproven else 'red' if found else 'green'
    pol = env.get('policy') if isinstance(env.get('policy'), dict) else {}
    never = not [s for s in pol.get('fail_on') or () if isinstance(s, str)]
    if colour == 'yellow':
        return colour, 0 if never else 3, 'never' if never else 'could_not_look'
    if colour == 'green':
        return colour, 0, 'never' if never else 'nothing_disproven'
    reasons = {binding_reason(env, f) for f in found}
    for _, reason in EXIT_REASONS:
        if reason in reasons:
            return colour, 1, reason
    if never:
        return colour, 0, 'never'
    # serve-077 (3817 point 1): red with exit 0 because every disproof fail-on names is platform-owned
    named = {s for s in pol.get('fail_on') or () if isinstance(s, str)} - {STRICT}
    if any(k == 'disproven' and isinstance(r, dict) and r.get('status') in named and platform_owned(env, r)
           for k, _, r in found):
        return colour, 0, PLATFORM_OWNED
    return colour, 0, 'disproven'


# Issue #652: a not-observed entry whose reading named no gap, locator or raw/ path gets serve/envelope.py's fallback
# action 'collect the facts <id> reads'; its line says so instead of reading as a collected locator.
ACTION_SOURCES = ('row', 'class_default', 'locator_fallback')
LOCATOR_FALLBACK_WORDS = 'no locator on the row; action from the profile default'
# Issue #3264: the declared profile's sources a server's data directory holds (catalog views such as pg_settings or
# pg_subscription are not among them); serve/envelope.py gives a not-observed entry whose source_not_visible gap names
# one, in place of the locator fallback, DATA_DIR_ACTION with the files it names
DATA_DIR_SOURCES = ('pg_hba.conf', 'pg_ident.conf', 'postgresql.conf', 'postgresql.conf/includes',
                    'postgresql.auto.conf', 'PG_VERSION')
DATA_DIR_ACTION = "pass the server's configuration files with --data-dir"


def action_source(entry):
    """Where a not-established entry's action came from: 'locator_fallback' when a not-observed entry's action is the
    envelope's locator fallback ('collect the facts <id> reads', serve/envelope.py `_locator`); 'row' when a
    not-observed entry's action names a locator the reading itself gave (its gap, premise locator or raw/ path) or,
    issue #3264, the data-directory files its source_not_visible gap names (DATA_DIR_ACTION);
    'class_default' for every other class, whose action is the fixed text of CLASS_ACTIONS / representation_action."""
    e = entry if isinstance(entry, dict) else {}
    if e.get('reason_class') != 'not_observed' or profile_bound(e):      # issue #3222: the bound is fixed text
        return 'class_default'
    if locator_fallback(e):
        return 'locator_fallback'
    return 'row'


def locator_fallback(entry):
    """True when a not-established entry's action is serve/envelope.py's locator fallback: 'collect the facts <id>
    reads', or (#4281, where the profile's words name the row) 'collect the facts <short name> (<id>) reads'."""
    e = entry if isinstance(entry, dict) else {}
    action, ob_id = e.get('action'), e.get('id')
    if not isinstance(action, str) or not isinstance(ob_id, str):
        return False
    return (action == 'collect the facts %s reads' % ob_id
            or (action.startswith('collect the facts ') and action.endswith(' (%s) reads' % ob_id)))


def reason_words(entry, envelope=None):
    """The words of a not-established entry's reason class: "a fact was not collected: <locator>" (from its action
    'collect <locator>'; LOCATOR_FALLBACK_WORDS in the locator's place when the action is the fallback, issue #652),
    "no pinned baseline for major <n>" (from the envelope's version pins), or the class's fixed words."""
    cls = entry.get('reason_class') if isinstance(entry, dict) else None
    if cls == NOT_DECIDED:                       # UNREAD-SENTENCE-1: no cause named
        return NOT_DECIDED_WORDS
    if cls == NOT_BUILT:                                 # STATUS-TRUTH-1: its own words, as NOT_DECIDED's
        return NOT_BUILT_WORDS
    if cls == PART_UNREAD:                               # the claim names the place, or it does not
        return PART_UNREAD_NAMED_WORDS if entry.get('action') else PART_UNREAD_WORDS
    if cls == NOT_FOOTED:                                # STATUS-TRUTH-2: its cause's own words
        return NOT_FOOTED_WORDS.get(entry.get('reason'), NOT_DECIDED_WORDS)
    if cls == REPRESENTATION:                            # LOCK-DISAGREEMENT-READ-1: a pair keyed by its cause's
        words = kernel_cause_pair_words(envelope, entry)     # construct reads the words the list and the comment read
        if words is not None:
            return words
    elif entry_pair_words(envelope, entry) is not None:  # DECLARATION-JUDGE-1: a pair of another class reads its words
        return entry_pair_words(envelope, entry)
    words = REASON_WORDS.get(cls, REASON_WORDS['representation'])
    if cls == 'not_observed':
        if profile_bound(entry):                 # issue #3222: no locator to collect; the bound itself
            return '%s: %s' % (words, entry.get('action'))
        if action_source(entry) == 'locator_fallback':
            return '%s: %s' % (words, LOCATOR_FALLBACK_WORDS)
        action = str(entry.get('action') or '')
        if action.startswith(DATA_DIR_ACTION + ' (not visible: '):      # issue #3264: the files the action names
            return '%s: %s' % (words, action[len(DATA_DIR_ACTION + ' (not visible: '):].rstrip(')'))
        return '%s: %s' % (words, action[len('collect '):] if action.startswith('collect ') else 'unknown')
    if cls == 'not_observable_at_pin':           # the pin the registry carries, or that it names none
        pin = ((envelope or {}).get('bias') or {}).get('collector_pin')
        return '%s %s' % (words, _clip(pin) if isinstance(pin, str) else '(no collector pin is registered for this profile)')
    if cls == 'missing_baseline':
        env = envelope if isinstance(envelope, dict) else {}
        inside = baseline_disagrees(env.get('profile'), env.get('readings'))
        if inside is not None:                   # STEP-WORDS-1: the record disagrees about this release
            return BASELINE_DISAGREE_WORDS % inside
        pins = ((envelope or {}).get('bounds') or {}).get('version_pins') or []
        major = next((p[len('major '):] for p in pins if isinstance(p, str) and p.startswith('major ')), 'unknown')
        return '%s %s' % (words, major)
    return words


def _quote_words(quote):
    """' — quote USD a–b' for a quote of the served shape ({quote_usd: {low, high}}), else ''."""
    q = quote.get('quote_usd') if isinstance(quote, dict) else None
    if not isinstance(q, dict):
        return ''
    return ' — quote USD %s–%s' % (_money(q.get('low'), 2), _money(q.get('high'), 2))


EMPTY_DOMAIN_WORDS = 'empty domain, nothing to check'


# issue #1292: the auth checker's reason when no elevation key is declared; it reads `vacuous`, or `missing_premise`
# when requirements.md claims AUTH-5 (grade.py), and either way there is nothing to elevate
EMPTY_DOMAIN_REASON = 'no elevation key is declared'
EMPTY_DOMAIN_TEXTS = ('not established (vacuous)', 'not established (missing_premise)')


def empty_domain_row(row, profile_id):
    """True for an auth row whose domain is empty (issue #1292): the checker read it `EMPTY_DOMAIN_TEXTS` because no
    elevation key is declared. An empty domain, not an input fault: it carries no owner and no action."""
    r = row if isinstance(row, dict) else {}
    return (profile_id == 'python-auth-declared-model' and r.get('status_text') in EMPTY_DOMAIN_TEXTS
            and str(r.get('reason') or '').startswith(EMPTY_DOMAIN_REASON))


def _vacuous_row(envelope, machine, ob_id):
    """The envelope's empty-domain row (`empty_domain_row`) for machine and obligation, or None."""
    env = envelope if isinstance(envelope, dict) else {}
    return next((r for r in _rows(env) if r.get('machine') == machine and r.get('id') == ob_id
                 and empty_domain_row(r, env.get('profile'))), None)


def _empty_domain(entry, envelope):
    """True for a not-established entry whose row is `_vacuous_row`."""
    return _vacuous_row(envelope, entry.get('machine'), entry.get('id')) is not None


def obligation_name(env, entry):
    """'<id> <short name>' for a not-established entry (issue #7160): the short name from the profile's words
    (`_pr_words` short_name), else the profile's catalogue phrase (`_pr_phrase`), else the id alone (SCOPE-NOTE-ROOM-1: a short name that already ends with '(<id>)', a catalogue row's, is the name alone, the id once)."""
    e, env = (entry if isinstance(entry, dict) else {}), (env if isinstance(env, dict) else {})
    ob_id = e.get('id')
    name = _pr_words(env, ob_id, 'short_name') or _pr_phrase(env, ob_id) if isinstance(ob_id, str) else None
    n = name.strip().rstrip('.') if isinstance(name, str) and name.strip() else None
    return (_clip(n) if n.endswith('(%s)' % ob_id) else '%s %s' % (_clip(ob_id), _clip(n))) if n is not None else _clip(ob_id)


def summary_reason(env, entry):
    """The plain reason sentence of a not-established entry (issue #7160; `_pr_unchecked_words`, `paid` for a quoted
    row so 'nothing for you to do' never sits beside its quote). On HTTP_PROFILE a `needs_intent` row reads
    'this depends on what the system is for': no HTTP requirement can hold in requirements.md. A
    `not_observable_at_pin` or `missing_baseline` row keeps the value `reason_words` names after it, '(<the collector
    pin>)' or '(<the major>)' (MEDIUM-1 on #7180)."""
    e, env = (entry if isinstance(entry, dict) else {}), (env if isinstance(env, dict) else {})
    cls = e.get('reason_class')
    if e.get('premise_work'):
        return 'this reading requires additional evidence at the selected floor'
    if cls == 'missing_method' and e.get('action') == DJANGO_NON_SESSION_ACTION:
        return 'the token requirement has no modelled subject'
    if cls == 'needs_intent' and (env.get('profile') == HTTP_PROFILE or _pg_core_step(env, e.get('id'))):
        return 'this depends on what the system is for'     # OBSERVED-PG-ROAD-2: no requirements.md line decides it
    if cls == PART_UNREAD and e.get('action'):        # STATUS-TRUTH-1: the claim names the place
        return PART_UNREAD_NAMED_WORDS
    if cls == NOT_FOOTED:                             # STATUS-TRUTH-2: its cause's own words
        return reason_words(e, env)
    row = next((r for r in _rows(env) if r.get('machine') == e.get('machine') and r.get('id') == e.get('id')), None)
    words = _pr_unchecked_words(env, cls, paid=bool(_quote_words(e.get('quote'))), row=row)
    inside = baseline_disagrees(env.get('profile'), env.get('readings')) if cls == 'missing_baseline' else None
    if inside is not None:                       # STEP-WORDS-1: the major said once, in the row's own sentence
        return words.replace(BASELINE_DISAGREE_BECAUSE, BASELINE_DISAGREE_WORDS % inside, 1)
    if cls in ('not_observable_at_pin', 'missing_baseline'):
        return '%s (%s)' % (words, reason_words(e, env))
    return words


def _sentence(text):
    """`text` as one sentence: its first letter upper case and one full stop at its end."""
    t = str(text or '').strip().rstrip('.')
    return (t[:1].upper() + t[1:] + '.') if t else ''


def _row_action(entry, envelope):
    """The step of a not-established row (issue #7160): CLASS_ACTIONS for a listed class, else the row's own action. A
    `not_observed`, `missing_premise` or python-auth `representation` row keeps its own; a `representation` row on
    another profile adds its `needs` after 'a faithful input: ' unless the step names it; a `needs_intent` row whose
    `needs` is not the default shows that `needs`."""
    e, env = (entry if isinstance(entry, dict) else {}), (envelope if isinstance(envelope, dict) else {})
    cls, needs = e.get('reason_class'), str(e.get('needs') or '')
    own = _clip(e.get('action')) if e.get('action') else ''
    if e.get('premise_work'):
        return own
    profile = env.get('profile')
    if cls == 'needs_intent':
        if needs and needs != CLASS_NEEDS['needs_intent']:
            return _clip(needs)
        return own if profile == HTTP_PROFILE else CLASS_ACTIONS['needs_intent']
    if cls == 'representation':
        if profile == 'python-auth-declared-model':
            return own or representation_action(profile)
        kernel_step = kernel_representation_step(profile, env.get('readings'))     # NEXT-STEP-MENDS-1 (G2)
        if kernel_step is not None:                 # FINAL-SERIES-1 row 233 (entry-2's ruling 136185): the row's
            return own if own and own != representation_action(profile) else kernel_step   # own step first
        action, head = representation_action(profile), CLASS_NEEDS['representation'] % ''
        rest = needs[len(head):].strip() if needs.startswith(head) else ''
        return '%s: %s' % (action, _clip(rest)) if rest and rest not in action else action
    if cls == 'missing_method' and own == DJANGO_NON_SESSION_ACTION:
        return own
    if cls in CLASS_ACTIONS:
        return CLASS_ACTIONS[cls]
    return own


def not_established_words(entry, envelope=None):
    """The words of a not-established line after its name (issue #7160): '<reason sentence>. <Action>.[ — quote USD
    a–b]' (`summary_reason`, `_row_action`); a locator-fallback `not_observed` row names LOCATOR_FALLBACK_WORDS after
    its reason (issue #652). An empty domain (`_empty_domain`) reads '<EMPTY_DOMAIN_WORDS> — <the row's reason>', with no
    owner and no action."""
    e = entry if isinstance(entry, dict) else {}
    if _empty_domain(e, envelope):
        reason = _vacuous_row(envelope, e.get('machine'), e.get('id')).get('reason')
        return '%s%s' % (EMPTY_DOMAIN_WORDS, ' — %s' % _clip(reason) if reason else '')
    reason = summary_reason(envelope, e)
    if e.get('reason_class') == 'not_observed' and action_source(e) == 'locator_fallback':
        reason = '%s (%s)' % (reason, LOCATOR_FALLBACK_WORDS)
    action = _sentence(_row_action(e, envelope))
    return '%s.%s%s' % (_clip(reason).rstrip('.'), ' ' + action if action else '', _quote_words(e.get('quote')))


def not_established_line(entry, envelope=None):
    """'<id> <short name>: <reason sentence>. <Action>.[ — quote USD a–b]' for one not-established entry (issue #7160;
    plain text, parts bounded; `obligation_name`, `not_established_words`)."""
    e = entry if isinstance(entry, dict) else {}
    return '%s: %s' % (obligation_name(envelope, e), not_established_words(e, envelope))


def not_established_annotation(entry, envelope=None):
    """'<id>: <reason> — <owner>: <needs>[ — quote USD a–b]' for one not-established entry (coordination 2102 A22): the
    strict `::notice` annotation's words, which keep main's form (issue #7160); an entry without `owner` (an earlier
    serve-016 envelope) shows its action."""
    e = entry if isinstance(entry, dict) else {}
    if e.get('reason_class') == NOT_DECIDED or (e.get('reason_class') in KERNEL_CLASSES
                                                and not e.get('needs')):     # STATUS-TRUTH-1: no step to name
        return '%s: %s' % (_clip(e.get('id')), _clip(reason_words(e, envelope)))
    tail = '%s: %s' % (_clip(e['owner']), _clip(e.get('needs'))) if e.get('owner') else _clip(e.get('action'))
    return '%s: %s — %s%s' % (_clip(e.get('id')), _clip(reason_words(e, envelope)), tail, _quote_words(e.get('quote')))


def _refusal_step(entry, envelope):
    """The step of a structural-refusal row (issue #7160, r1 HIGH-1): the last '; '-part of the row's own action when
    it is one of the python-auth steps, else the pointer `_refusal_pointer` picks from its `needs`."""
    e = entry if isinstance(entry, dict) else {}
    head = CLASS_NEEDS['representation'] % ''
    last = str(e.get('action') or '').rsplit('; ', 1)[-1]
    if last in _PYTHON_STEPS:
        return last
    entries = _refusals(str(e.get('needs') or '')[len(head):])
    return _refusal_pointer(entries) if entries else _PYTHON_INPUT_ACTION


def _needs_md(entry, envelope):
    """The Markdown of a representation entry's words after its name when its `needs` carries a structural refusal
    (issue #4731): '<reason sentence>: ', the refusal in plain words (`_refusal_md`), then its step as one sentence
    (`_refusal_step`, issue #7160); None for any other entry, which keeps `not_established_words`. The JSON `needs` is
    unchanged."""
    e = entry if isinstance(entry, dict) else {}
    head, needs = CLASS_NEEDS['representation'] % '', str(e.get('needs') or '')
    if (e.get('reason_class') != 'representation' or not e.get('owner') or not needs.startswith(head)
            or _empty_domain(e, envelope)):
        return None
    md = _refusal_md(envelope if isinstance(envelope, dict) else {}, needs[len(head):])
    if md is None:
        return None
    lead = '%s: ' % _clip(summary_reason(envelope, e))
    step = ' ' + _sentence(_refusal_step(e, envelope))
    return (_esc_line(lead) + md.rstrip('.') + '.' + _esc_line(step)
            + _esc_line(_quote_words(e.get('quote'))))


def not_established_lines(entries, envelope=None):
    """The summary's bullet lines for a not-established list. Issue #458: when more than COLLAPSE_SHARED_ACTIONS
    entries share the words after their id, those words print once, '- These <n> rules could not be checked: <words>',
    with each entry's `obligation_name` on one sub-bullet under it (issue #7161), in the place of the first such entry;
    every other entry keeps its own line.
    The Action's annotation lines and the API's per-row `next_step` are not read from here and stay per row."""
    pairs = [(e, not_established_words(e, envelope)) for e in entries]
    groups = {}
    for e, words in pairs:
        groups.setdefault(words, []).append(e)
    out, shown = [], set()
    for e, words in pairs:
        group = groups[words]
        md = _needs_md(e, envelope)
        if len(group) <= COLLAPSE_SHARED_ACTIONS:
            out.append('- %s' % (_esc_line('%s: ' % obligation_name(envelope, e)) + md if md
                                 else _esc_line(not_established_line(e, envelope))))
        elif words not in shown:
            shown.add(words)
            lead = (NOT_DECIDED_COLLAPSE if isinstance(e, dict) and e.get('reason_class') == NOT_DECIDED
                    else 'These %d rules could not be checked: ') % len(group)
            out.append('- %s' % (_esc_line(lead) + md if md else _esc_line(lead + words)))
            out.append('  - %s' % _esc_line(', '.join(obligation_name(envelope, x) if isinstance(x, dict) else _clip(x)
                                                      for x in group)))
    return out


NOT_OBSERVED_GROUP_ACTION = 'collect the facts each row names'


def undecided_by_cause(entries, profile_id=None, core=False):
    """Issue #1193: the not-established entries grouped by `reason_class`, one {class, rows, action, owner, ids} per
    class, ordered by row count (descending, ties by class name). `action` is the action all the group's entries share,
    for every class (the HTTP profile's needs_intent wording, a single locator, a row's own representation reason);
    when they differ, the class's fixed action: HTTP_INTENT_GROUP_ACTION for the HTTP profile's needs_intent,
    pg_nextsteps.GROUP_STEP for observed PostgreSQL's on the new core's road (`core`; NEXT-STEP-MENDS-1), for
    representation `representation_action(profile_id)` without a row's
    reason, except on python-auth-declared-model, whose fallback is _PYTHON_INPUT_ACTION (its pointer is the
    dynamic-registration wording, which only a row naming that cause carries; REFUTATION-r4 HIGH-1); for every other
    class its CLASS_ACTIONS text, else NOT_OBSERVED_GROUP_ACTION."""
    groups = {}
    for e in entries or ():
        if isinstance(e, dict):
            groups.setdefault(str(e.get('reason_class') or 'representation'), []).append(e)
    out = []
    for cls, group in groups.items():
        first = group[0].get('action')
        if isinstance(first, str) and all(e.get('action') == first for e in group):
            action = first
        elif cls == 'needs_intent' and profile_id == HTTP_PROFILE:       # issue #2381: each row names its own key
            action = HTTP_INTENT_GROUP_ACTION
        elif cls == 'needs_intent' and profile_id == pg_nextsteps.PROFILE and core:
            action = pg_nextsteps.GROUP_STEP
        elif cls == 'representation':
            action = (_PYTHON_INPUT_ACTION if profile_id == 'python-auth-declared-model'
                      else representation_action(profile_id))
        elif cls in (NOT_DECIDED,) + KERNEL_CLASSES:          # no one next step to name (STATUS-TRUTH-1, -2 too)
            action = None
        else:
            action = CLASS_ACTIONS.get(cls, NOT_OBSERVED_GROUP_ACTION)
        owners = {e.get('owner') for e in group}       # issue #3222: a bound of the profile is Symbolia's, not the class's
        owner = next(iter(owners)) if len(owners) == 1 and isinstance(next(iter(owners)), str) else CLASS_OWNERS.get(cls)
        out.append({'class': cls, 'rows': len(group), 'action': action, 'owner': owner,
                    'ids': [e.get('id') for e in group]})
    return sorted(out, key=lambda g: (-g['rows'], g['class']))


def decided_entries(entries, envelope=None):
    """The not-established entries the #1193 groups read: every entry but an empty domain (`_empty_domain`, issue
    #1292), which has no next step to group under."""
    return [e for e in entries or () if not (isinstance(e, dict) and _empty_domain(e, envelope))]


def _group_step(group, entries, profile_id=None):
    """The next step a #1193 group line prints: its `action`, then for a representation group (issue #5033; not on
    python-auth-declared-model, whose action is already built from the row's refusal, issue #4731) the rows' own
    reasons (from each entry's `needs`, 'a faithful input: <reason>') the action does not already carry, distinct,
    '; '-separated and clipped whole (`_clip_entries`). The group's JSON `action` is unchanged."""
    action = str(group['action'])
    if group['class'] != 'representation' or profile_id == 'python-auth-declared-model':
        return action
    head, ids = CLASS_NEEDS['representation'] % '', set(group['ids'])
    reasons = []
    for e in entries:
        needs = e.get('needs') if str(e.get('reason_class') or 'representation') == 'representation' \
            and e.get('id') in ids else None
        reason = needs[len(head):].strip() if isinstance(needs, str) and needs.startswith(head) else ''
        if reason and reason not in reasons and reason not in action:
            reasons.append(reason)
    return '%s: %s' % (action, _clip_entries('; '.join(reasons), REASON_CLIP)) if reasons else action


def undecided_lines(entries, envelope=None):
    """Issue #1193: the summary's group lines, largest first, before the per-row list: '- <n> row(s) not established
    — next step: <action> (<class label>: <reason words>)', so the first names the count and the action that decides it;
    a representation group's next step also names its rows' own reasons (`_group_step`, issue #5033)."""
    env = envelope if isinstance(envelope, dict) else {}
    decided = [e for e in decided_entries(entries, env) if isinstance(e, dict)]
    inside = baseline_disagrees(env.get('profile'), env.get('readings'))       # STEP-WORDS-1: one major a check
    return ['- %s' % _esc_line('%d %s not established — next step: %s (%s: %s)' % (
        g['rows'], 'row' if g['rows'] == 1 else 'rows', _clip(_group_step(g, decided, env.get('profile'))),
        label(g['class']),
        BASELINE_DISAGREE_WORDS % inside if g['class'] == 'missing_baseline' and inside is not None
        else REASON_WORDS.get(g['class'], REASON_WORDS['representation'])))
        for g in undecided_by_cause(decided, env.get('profile'), _kernel_road(env))]


def _coverage_words(env):
    parts = []
    sc = _scope(env)
    if sc is not None:
        line = '%d of %d %s %s' % (len(sc['observed']), len(sc['expected']), _clip(sc.get('label') or 'units'),
                                   _clip(sc.get('verb') or 'observed'))
        if any(isinstance(r, dict) and r.get('reason') == 'removed from the accepted scope' for r in sc['refused']):
            line += ' (accepted scope reduced)'
        parts.append(line)
    m = _machines(env)
    if m is not None:
        # serve-077 (3817 point 2): a machine a scope limit names is out of scope, not refused, and not in the total;
        # r3 (M1): the one phrase `machines_line` prints
        parts.append(_machines_words(env, m))
    return '; '.join(parts)


def _bounds_words(env):
    b = env.get('bounds') if isinstance(env.get('bounds'), dict) else {}
    pins = [_clip(p) for p in b.get('version_pins') or () if isinstance(p, str)]
    n = b.get('declared_premises')
    n = n if type(n) is int else 0
    # 2073 N3: an observed profile that declares nothing says so in words, never "0"
    premises = 'none (observed profile)' if n == 0 and b.get('observed') is True else str(n)
    readings = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    if not pins and b.get('observed') is True and isinstance(readings.get('kernel_run'), dict):
        # SMALL-TRUTHS-1 item 7: the pins are read from `readings.inputs` (serve/envelope.py version_pins), which the
        # new core's observed road never writes; it holds the server's major nowhere it serves, so the clause is left
        # out there rather than printed as "none"
        return 'declared premises: %s' % premises
    return 'declared premises: %s; version pins: %s' % (premises, ', '.join(pins) or 'none')


def _prove_words(env):
    b = env.get('bias') if isinstance(env.get('bias'), dict) else {}
    total, unproven = b.get('prove_total'), b.get('prove_unproven')
    if type(total) is not int or total <= 0:
        return None
    return 'prove-class obligations: %d (unproven: %d)' % (total, unproven if type(unproven) is int else total)


def row_objects(envelope, row):
    """[(object, [roles])] of an observed-profile M6 row's obligation `cases` in `readings` whose status is the row's
    own, one entry per object in the order first read, its login roles in the order read (issue #2176: derive_observed.py
    reads one case per (definer function, login), case id '<function>:<login>', and only when no function is a definer
    one V2-03 case per login, case id 'invoker:<login>', which names no object); [] for another profile or machine
    (their case ids have other shapes), when every case id of the obligation is 'invoker:<login>' (so a database whose
    only definer is named 'invoker' reads no names, never a wrong one) and when the reading carries no such cases.
    Never raises."""
    try:
        profile = envelope.get('profile')
        if (profile.get('id') if isinstance(profile, dict) else profile) != 'postgresql-observed-baseline' or \
                row.get('machine') != 'M6':
            return []
        rd = (envelope.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = obs.get(row.get('id')) if isinstance(obs, dict) else next(
            (o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None) if isinstance(obs, list) \
            else None
        cases = ob.get('cases') if isinstance(ob, dict) else None
        cases = cases if isinstance(cases, list) else []
        ids = [c.get('case_id') for c in cases if isinstance(c, dict) and isinstance(c.get('case_id'), str)]
        if all(i.startswith('invoker:') for i in ids):
            return []
        objects = {}
        for case in cases:
            if not isinstance(case, dict) or case.get('status') != row.get('status'):
                continue
            case_id = case.get('case_id')
            if not isinstance(case_id, str) or ':' not in case_id:
                continue
            name, role = case_id.rsplit(':', 1)
            roles = objects.setdefault(name, [])
            if role not in roles:
                roles.append(role)
        return list(objects.items())
    except (AttributeError, TypeError):
        return []


def top_objects(objects):
    """Issue #3221: `objects` ([(object, [roles])]) with the objects read by the most roles first, ties in the order
    read."""
    return sorted(objects, key=lambda o: -len(o[1]))


def objects_text(envelope, row):
    """'15 objects: fn_a (roles app, report), fn_b (role app), ... and 10 more' for the row's objects (`row_objects`,
    most roles first (`top_objects`, issue #3221), at most MAX_WITNESSES named, each name and role bounded); None when
    the reading carries no such cases."""
    objects = top_objects(row_objects(envelope, row))
    if not objects:
        return None
    named = ['%s (%s %s)' % (_clip(name), 'role' if len(roles) == 1 else 'roles', ', '.join(_clip(r) for r in roles))
             for name, roles in objects[:MAX_WITNESSES]]
    more = len(objects) - MAX_WITNESSES
    return '%d %s: %s%s' % (len(objects), 'object' if len(objects) == 1 else 'objects', ', '.join(named),
                            ' and %d more' % more if more > 0 else '')


def _kernel_road(env):
    """True for an envelope the new core's road made: its readings carry `kernel_run`."""
    readings = env.get('readings') if isinstance(env, dict) else None
    return isinstance(readings, dict) and isinstance(readings.get('kernel_run'), dict)


def reason_code(readings, row):
    """STEP-WORDS-1: the kernel's reason code a row's `reason` holds on the new core's road (`readings` carry
    `kernel_run`), else None. The row's reason is the code when it is the code the road wrote for the obligation: its
    readings entry's `reason` ({id, status, reason, ...}, the claim's own reason as the road copied it); where the entry
    is the row itself (Express and Next.js copy the whole row, `status_text` with it, and the row may carry a sentence
    of its own) only the row's `reason_code` names the code. A code is a key into the tree's tables and stays in the
    served JSON's data; no reader prints it where a reason, a need or a step is read."""
    if not (isinstance(readings, dict) and isinstance(readings.get('kernel_run'), dict) and isinstance(row, dict)):
        return None
    reason = row.get('reason')
    if not isinstance(reason, str) or not reason:
        return None
    entry = _pr_reading_ob({'readings': readings}, row) or {}
    code = row.get('reason_code') if 'reason_code' in row or 'status_text' in entry else entry.get('reason')
    return reason if reason == code else None


def _witness_parts(env, row):
    """'<object>, <access path>, <locator>' from the row's first witness in `readings` (each part present only when the
    witness names it), else the row's reason or status text. Plain text, bounded. WITNESSES-1: on the new core's road a
    row whose own reason is a sentence of its own (not the witness words) keeps it."""
    words = witness_words(env, row)
    own = row.get('reason')
    if words is not None and own and own != words and _kernel_road(env):
        return _clip(own)
    if words is not None:
        return words
    return _clip(row.get('reason') or row.get('status_text') or row.get('status'))


def _first_witness(env, row):
    """The row's first witness in `readings` (its obligation's `witnesses[0]`, else its `witness`) and the
    obligation's sibling `locator` (the M5 explorer writes one beside the witness, issue #833); (None, None) when the
    reading carries none."""
    try:
        rd = (env.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = obs.get(row.get('id')) if isinstance(obs, dict) else next(
            (o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None) if isinstance(obs, list) \
            else None
        if isinstance(ob, dict):
            ws = ob.get('witnesses')
            return (ws[0] if isinstance(ws, list) and ws else ob.get('witness')), ob.get('locator')
    except (AttributeError, TypeError):
        pass
    return None, None


def witness_words(env, row):
    """The row's first witness in `readings` in the first line's words: '<object>, <access path>, <locator>' (each
    part present only when the witness names it, read by `_witness_fields`, the projection the meaning line reads),
    'declared <names>, actual <names>' for the M7 SU-1 pair, a key-named application or capability. Plain text,
    bounded; None when the reading carries no witness or the witness gives no words. The envelope's row `reason`
    takes these words when the checker wrote none (issue #492)."""
    w, _ = _first_witness(env, row)
    if isinstance(w, dict):
        pair = _declared_actual_words(w)
        if pair is not None:                             # issue #365: M7 SU-1's {declared, actual} witness
            return pair
    parts = [part for part in _witness_fields(env, row) if part is not None]
    if isinstance(w, dict):
        # issue #365: the M7 witness keys a bare name would not explain; each is named with its key
        for key in ('application', 'capability'):
            if _scalar(w.get(key)):
                parts.append('%s %s' % (key, _clip(w.get(key))))
    elif _scalar(w):
        parts.append(_clip(w))
    return ', '.join(parts) if parts else None


def _declared_actual_words(w):
    """'declared <names>, actual <names>' for a witness carrying both `declared` and `actual` lists (the M7 SU-1
    shape, explorer.py: administrators declared against the superusers seen), an empty side reading 'none'; None
    when the witness is of another shape (issue #365)."""
    declared, actual = w.get('declared'), w.get('actual')
    if not isinstance(declared, list) or not isinstance(actual, list):
        return None
    def names(values):
        return _clip(', '.join(str(v) for v in values if _scalar(v)) or 'none')
    return 'declared %s, actual %s' % (names(declared), names(actual))


def _red_words(env, finding):
    kind, ob_id, row = finding
    if kind == 'disproven' and row is not None:
        k = len(disproven_rows(env))                 # issue #1038: the count, then the first in reading order
        clause = basis_clause(row)
        grade = label(row['status']) if row.get('status') in ASSUMED_DISPROVEN else 'disproven'
        return '%s: %s%s%s — %s' % (grade, '%d, first ' % k if k > 1 else '',
                                           _clip(ob_id if ob_id is not None else row.get('machine')),
                                           BASIS_JOIN + clause if clause else '', _witness_parts(env, row))
    if kind == 'chosen':                             # REFUTATION-028 F2: never "disproven"
        return 'stopped by your choice: %s — %s' % (_clip(shown_status(row)),
                                                     _clip(ob_id if ob_id is not None else (row or {}).get('machine')))
    lead = 'not proven: ' if kind == 'not_proven' else 'unresolved by your choice (strict): '
    if kind == 'strict':                             # serve-027: the count, then the first in reading order
        k = len([f for f in red_findings(env) if f[0] == 'strict'])
        if k > 1:
            lead += '%d, first ' % k
    entry = next((e for e in env.get('not_established') or () if isinstance(e, dict) and e.get('id') == ob_id), None)
    unread = (row is None or row.get('machine') not in _read_set(env)
              or (entry is not None and entry.get('reason_class') == 'not_observed'))
    if kind == 'not_proven' and unread:              # 2073 N5: its inputs could not be read
        return 'not proven: %s — input not observed' % _clip(ob_id)
    if entry is None and isinstance(row, dict):      # a verdict that is not holds (vacuous, deviates): its status
        return '%s%s — reads %s' % (lead, _clip(ob_id), _clip(label(row.get('status'))))
    if entry is None:                                # no reading at all: the locator fallback (issue #652: named as such)
        entry = {'id': _clip(ob_id), 'reason_class': 'not_observed', 'action': 'collect the facts %s reads' % _clip(ob_id)}
    return '%s%s — %s; %s' % (lead, _clip(ob_id), _clip(reason_words(entry, env)), _clip(entry.get('action')))


def disproven_rows(envelope):
    """issue #1038: one {id, machine, status, witness, platform_owned, requirement} per 'disproven' finding of `red_findings`, in
    its order (the customer's own before platform-owned), `witness` the first line's witness words (None when the
    reading carries none). The summary lists them so one read names every disproof the headline counts;
    REFUTATION-PR1070-001 F1: `platform_owned` (`platform_owned`) marks the ones that are someone else's to fix; F2:
    `requirement` names the requirements.md row a disproof comes from when no obligation of it is already listed (its
    `id` is then the requirement's), else None."""
    env = envelope if isinstance(envelope, dict) else {}
    return [{'id': ob_id, 'machine': row.get('machine'), 'status': row.get('status'),
             'witness': witness_words(env, row), 'platform_owned': platform_owned(env, row),
             'requirement': row.get('requirement')}
            for kind, ob_id, row in red_findings(env) if kind == 'disproven' and isinstance(row, dict)]


def _could_not_look_words(env):
    """'<reason>; <action>' for a yellow line: the input gate is representation; no machine read is not_observed when
    every refusal says so (the locator from the first raw/ path it names), else representation."""
    sc = _scope(env)
    if decided_no_rule(env):
        return NO_RULE_DECIDED_WORDS
    if env.get('a0') is None and sc is not None and not sc['observed']:
        what = 'the selected %s' % _clip(sc.get('label') or 'units')
        return '%s: %s; collect %s' % (REASON_WORDS['not_observed'], what, what)
    m = _machines(env) or {'refused': []}
    reasons = [str(r.get('reason') or '') for r in m['refused'] if isinstance(r, dict)]
    if env.get('a0') is None and reasons and all(r.startswith('not observed') for r in reasons):
        loc = re.search(r'raw/[A-Za-z0-9_./#\[\]=-]{1,200}', reasons[0])
        what = loc.group(0) if loc else 'the facts the machines read'
        return '%s: %s; collect %s' % (REASON_WORDS['not_observed'], what, what)
    # issue #794: a no-collector profile's line carries the first representation row's own reason (its locator)
    if env.get('profile') == 'python-auth-declared-model':
        # issue #3980: a run that decided nothing is yellow; its line names what left it undecided -- a row's own
        # refusal before a vacuous row ('not established (vacuous)'), then a missing method's reason
        rows = _rows(env)
        refusal = next((r for r in rows if r.get('status') in ('representation', 'not_evaluated')
                        and not str(r.get('status_text') or '').endswith('(vacuous)')), None) \
            or next((r for r in rows if r.get('status') == 'missing_method' and r.get('reason')), None) \
            or next((r for r in rows if r.get('status') in ('representation', 'not_evaluated')),
                    {'reason': env.get('a0') or next(iter(reasons), '')})
        action = representation_action(env['profile'], refusal, (env.get('input') or {}).get('files', ()))
        return '%s; %s' % (REASON_WORDS['representation'], action)
    # COLLECTED-REPRESENTATION-YELLOW-1 (RULINGS-17 item 8): a reason that is the kernel's code (`reason_code`, the new
    # core's road) is no part of a sentence and is not appended; on the earlier road no reason is a code
    reason = next((r.get('reason') for r in _rows(env) if r.get('status') == 'representation' and r.get('reason')
                   and reason_code(env.get('readings'), r) is None), None)
    return '%s; %s' % (REASON_WORDS['representation'], representation_action(env.get('profile'), reason))


def _yellow_action(env):
    """The action of the yellow line, the part after its reason."""
    return _could_not_look_words(env).split('; ', 1)[1]


def _yes(v):
    return 'yes' if v is True else 'no'


def completion_line(envelope, now=None):
    """Coordination 2102 A25: 'Usable readings: c of n. Coverage complete: yes|no. Job stops: no (exit 0 by your
    fail-on)|no (exit 0: platform-owned)|yes (exit <n>).' (REFUTATION-028-R2, R2-10 c; serve-077 r3 M2), with
    'Collected at <time>, <s> s before this summary.' when the sidecar named a collection time (`now`, seconds since
    the epoch, defaults to the clock); None for an envelope without `completion`."""
    c = envelope.get('completion') if isinstance(envelope, dict) else None
    if not isinstance(c, dict):
        return None
    u = c.get('usable_readings') if isinstance(c.get('usable_readings'), dict) else {}
    code = (envelope.get('policy') or {}).get('exit') if isinstance(envelope.get('policy'), dict) else None
    # R2-10 (c): whether the job stops, in closed words, never "passes" beside a red line; serve-077 r3 (M2): a
    # platform-owned exit 0 is the policy's exclusion, not the customer's fail-on
    pol = envelope.get('policy') if isinstance(envelope.get('policy'), dict) else {}
    if code == 0 and pol.get('reason') == PLATFORM_OWNED:
        stops = 'no (exit 0: platform-owned)'
    else:
        stops = 'no (exit 0 by your fail-on)' if code == 0 else 'yes (exit %s)' % (code if type(code) is int else '?')
    text = 'Usable readings: %s of %s. Coverage complete: %s. Job stops: %s.' % (
        u.get('count') if type(u.get('count')) is int else '?', u.get('of') if type(u.get('of')) is int else '?',
        _yes(c.get('coverage_complete')), stops)
    at = (c.get('snapshot') or {}).get('collected_at') if isinstance(c.get('snapshot'), dict) else None
    if isinstance(at, str):
        import datetime
        import time
        try:
            t = datetime.datetime.fromisoformat(at.replace('Z', '+00:00')).timestamp()
            fresh = ', %d s before this summary' % max(0, int((time.time() if now is None else now) - t))
        except ValueError:
            fresh = ''
        text += ' Collected at %s%s.' % (_clip(at), fresh)
    loaded = (c.get('snapshot') or {}).get('loaded_state') if isinstance(c.get('snapshot'), dict) else None
    if isinstance(loaded, str) and loaded:          # A25 (REFUTATION-028 F6): the loaded-state identity, as collected
        text += ' Loaded state: %s.' % _clip(label(loaded))
    return text


def _obligation_rows(env):
    return [r for r in _rows(env) if r.get('id') is not None]


# serve-071 (3786): a row without an `id` is a refused machine's own line, not an obligation reading. One definition,
# shipped with the Action tree; `serve.envelope` imports it.
MACHINE_REFUSAL_KIND = 'machine_refusal'
NEEDS_UNTABLED = 'what admits it is not tabled yet (the reason is kept as written)'


def is_machine_refusal(row):
    """True for a row without an obligation `id` (or one already marked `kind: machine_refusal`)."""
    return isinstance(row, dict) and (row.get('id') is None or row.get('kind') == MACHINE_REFUSAL_KIND)


def machine_refusal_rows(env):
    return [r for r in _rows(env) if is_machine_refusal(r)]


# issue #6423 (first-verdict fix 2): a vacuous row (nothing to check) leaves the row listing of every surface and is
# said once, on this one footer line: the row count ('1 row', 'n rows'), then the ids in the verdict's row order. The
# envelope's counts are unchanged; the status-count table still counts them.
VACUOUS_FOOTER = '{rows} had nothing to check: {ids}'


def vacuous_rows(envelope):
    """The rows whose status is vacuous, in the order of `rows`: obligation rows only, and never one the checker kept
    on a refused machine (`kept_on_refused`: it reads as not observed)."""
    env = envelope if isinstance(envelope, dict) else {}
    return [r for r in _rows(env) if r.get('status') == 'vacuous' and not is_machine_refusal(r)
            and not kept_on_refused(env, r)]


def vacuous_footer(envelope, escape=True):
    """VACUOUS_FOOTER for the envelope's `vacuous_rows`, each id escaped with `esc` (plain text when `escape` is
    False, for a page that sets text, never markup); None when there is none."""
    rows = vacuous_rows(envelope)
    if not rows:
        return None
    ids = [esc(r.get('id')) if escape else _clip(r.get('id')) for r in rows]
    return VACUOUS_FOOTER.format(rows=_plural(len(rows), 'row', 'rows'), ids=', '.join(ids))


def refused_machine_entries(env):
    """The refused machines as {machine, status, ...}: the entries of `machines.refused` when the block names any
    (issue #793: the observed profile reports refusals through its readings and writes no refusal row), else the
    machine-refusal rows of an envelope without a machines block (one built before refutation-007)."""
    m = _machines(env) if isinstance(env, dict) else None
    refused = [r for r in m['refused'] if isinstance(r, dict)] if m is not None else []
    return refused or machine_refusal_rows(env if isinstance(env, dict) else {})


def _refused_counts(entries):
    by = {}
    for r in entries:
        by[r.get('status')] = by.get(r.get('status'), 0) + 1
    return {'count': sum(by.values()), 'by_status': by}


def recounted_machines_refused(env):
    """Issue #411: {count, by_status} over `machines.refused` when it names a machine and each of its entries carries
    a string `status`, as the envelope writer has derived the block since issue #793 (a verdict stored before #793
    counted its refusal rows only and says 0 beside a list of three); None otherwise, so an entry stored without a
    status (before issue #172) never becomes a None key (REFUTATION-r4 HIGH-1)."""
    m = _machines(env) if isinstance(env, dict) else None
    refused = [r for r in m['refused'] if isinstance(r, dict)] if m is not None else []
    if refused and all(isinstance(r.get('status'), str) for r in refused):
        return _refused_counts(refused)
    return None


def machines_refused_block(env):
    """The envelope's `machines_refused` {count, by_status}, or the same derived from `refused_machine_entries` for
    an older stored envelope (one built before serve-071); `recounted_machines_refused` when that is not None."""
    recount = recounted_machines_refused(env)
    if recount is not None:
        return recount
    mr = env.get('machines_refused') if isinstance(env, dict) else None
    if isinstance(mr, dict) and type(mr.get('count')) is int and isinstance(mr.get('by_status'), dict):
        return mr
    return _refused_counts(refused_machine_entries(env))


def machines_refused_line(envelope):
    """'Machines refused: n (<status> k, ...). A refused machine is not an obligation reading and is not in the table
    above.', or None when no machine was refused. Under a scope limit `n` is net of the limited machines, as the
    first line's 'n refused' is (serve-077); `machines_refused.count` in the envelope stays gross."""
    mr = machines_refused_block(envelope)
    limited = scope_limited_machines(envelope)
    if limited:                                       # serve-077: an out-of-scope machine is said once, as a scope row
        mr = _refused_counts([r for r in refused_machine_entries(envelope) if r.get('machine') not in limited])
    if not mr['count']:
        return None
    by = ', '.join('%s %d' % (esc(label(s)), int(n)) for s, n in sorted(mr['by_status'].items(),
                                                                       key=lambda kv: (-int(kv[1]), str(kv[0]))))
    return ('Machines refused: %d (%s). A refused machine is not an obligation reading and is not in the table above.'
            % (int(mr['count']), by))


def needs_words(row):
    """'<status>; needs <kind> <key>: <action>' for a machine-refusal row with tabled `needs`, '<status>; needs <kind>:
    <action>' when the entry is tabled with no field (`key` null: issue #3261, the action starts 'no field: ' and says
    why; refs #4719 n1), or '<status>; <NEEDS_UNTABLED>' when `needs` is null."""
    n = row.get('needs') if isinstance(row, dict) else None
    status = esc(label(row.get('status'))) if isinstance(row, dict) else ''
    if isinstance(n, dict) and n.get('kind') and n.get('action'):
        key = (' ' + esc(n['key'])) if n.get('key') else ''
        return '%s; needs %s%s: %s' % (status, esc(n['kind']), key, esc(n['action']))
    return '%s; %s' % (status, NEEDS_UNTABLED)


def confirm_leaves(envelope):
    """issue #651: the JSON pointers a declared-model envelope's `declaration.confirm_leaves` names (strings only);
    [] for an envelope without the block."""
    env = envelope if isinstance(envelope, dict) else {}
    block = env.get('declaration')
    leaves = block.get('confirm_leaves') if isinstance(block, dict) else None
    return [p for p in leaves if isinstance(p, str)] if isinstance(leaves, list) else []


def provisional_words(envelope):
    """'provisional: N field(s) to confirm' while the declaration has confirm leaves, else None (PRE-PIN-WORDS-1: the
    customer's word, fields, as FIRST-RUN-PREMISE-1's "N field(s) to confirm" says it on the other profiles)."""
    n = len(confirm_leaves(envelope))
    return 'provisional: %d field(s) to confirm' % n if n else None     # one documented phrase, N = 1 too


def verdict_line(envelope):
    """serve-016: the one first line (module docstring), plain text with every part bounded; None for an envelope
    without `colour` (an older server). One denominator per line (REFUTATION-028 F7): N counts every obligation reading;
    established counts the holds on machines that were read. issue #651: a declared-model verdict read on a declaration
    with confirm leaves ends '; provisional: N field(s) to confirm'."""
    env = envelope if isinstance(envelope, dict) else {}
    c = env.get('colour')
    if c not in COLOURS:
        return None
    bases = {'holds': {}}
    unread = {'holds': 0}
    for q in requirement_rows(env) or ():
        state = q.get('state')
        # rule 1 (SERIES 2 mend 2): the basis said after "N hold" is a plain holds's; a row that holds on an assumed
        # grade (`assumed_grades`) adds none, not even "with rows not read"
        if not (isinstance(state, str) and state in bases) or assumed_grades(q):
            continue
        if _basis_unread(q):
            unread[state] += 1
            continue
        row = next((m for m in _basis_accounting_rows(env, q) if _basis_labelled(m)), None)
        if row is not None:
            bases[state][_basis_shown(row)] = bases[state].get(_basis_shown(row), 0) + 1
    basis_counts = {}
    for state, by in bases.items():
        said = [BASIS_COUNT % (n, b) for b, n in sorted(by.items())] + (
            [BASIS_UNREAD % unread[state]] if unread[state] else [])
        basis_counts[state] = ' (%s)' % BASIS_JOIN.join(said) if said else ''
    req = requirements_words(env, basis_counts['holds'])       # serve-019: after the not-established count
    if c == 'yellow':
        line = 'yellow: %s%s' % (('' if decided_no_rule(env) else 'could not look: ') + _could_not_look_words(env),
                                 '; %s' % req if req else '')
        return _provisional_line(line, env)
    parts = [p for p in (_coverage_words(env), _bounds_words(env), _prove_words(env), _strict_words(env)) if p]
    read = _read_set(env)
    obligations = _obligation_rows(env)
    deviations = len([r for r in obligations if r.get('status') == 'deviates' and r.get('machine') in read
                      and not turned(r)])
    if c == 'red':
        if deviations:                                # 2073 N2: deviations are their own count
            parts.append('deviations: %d' % deviations)
        lead = lead_finding(env)
        words = _red_words(env, lead) if lead else 'disproven'
        pol = env.get('policy') if isinstance(env.get('policy'), dict) else {}
        if pol.get('exit') == 0 and pol.get('reason') == PLATFORM_OWNED:     # serve-077: someone else's disproof
            words += ' (exit 0: platform-owned)'
        elif pol.get('exit') == 0:                    # REFUTATION-028 F1, Q3: red, and the exit the customer chose
            words += ' (exit 0 by your fail-on: %s)' % (_clip(','.join(pol.get('fail_on') or ())) or 'never')
        elif pol.get('exit') == 1:                    # R2-2: the finding that set exit 1, when the line leads with another
            binding = binding_findings(env)
            if binding and lead is not None and lead not in binding:
                kind, b_id, b_row = binding[0]
                if binding_reason(env, binding[0]) == 'not_proven':
                    kind = 'not_proven'
                b_id = _clip(b_id if b_id is not None else (b_row or {}).get('machine'))
                what = {'not_proven': 'not proven', 'strict': 'unresolved (strict)'}.get(
                    kind, _clip(label((b_row or {}).get('status'))))
                if kind == 'not_proven':                  # the bias binds it, not fail-on (DD-076 rail 1)
                    words += ' (exit 1: not proven — %s)' % b_id
                else:
                    words += ' (exit 1 by your fail-on: %s — %s)' % (what, b_id)
        if req:
            parts.append(req)
        parts.append(words)
        return _provisional_line('%s: %s' % (c, '; '.join(parts)), env)
    held = len([r for r in obligations if r.get('status') == 'holds' and r.get('machine') in read])
    entries = [e for e in env.get('not_established') or () if isinstance(e, dict)]
    # serve-064 (dogfood fb-20261009-b841067fe3d852c9): every reading class on the machines read is named, so the parts
    # add up to N; a vacuous reading was counted nowhere ("established: 4 of 12; not established: 3" hid five)
    counted = {e.get('id') for e in entries}
    managed = provider_managed_keys(env)               # supabase-profile-001: counted apart, never as not established
    counted |= {i for _, i in managed}
    others = {}
    for r in obligations:
        st = r.get('status')
        if r.get('machine') in read and st and st not in ('holds', 'deviates') and r.get('id') not in counted:
            others[label(st)] = others.get(label(st), 0) + 1
    # R5-3: an entry strict added for an obligation with no reading counts in N too, so the parts add up
    with_rows = {r.get('id') for r in obligations}
    obligations = obligations + [{'id': e.get('id')} for e in entries if e.get('id') not in with_rows]
    if held:                      # coordination 2098 A21: no holds reads in words, never as a count of success
        parts += ['nothing disproven', 'established: %d of %d' % (held, len(obligations))]
    elif any(r.get('status') in ASSUMED_HOLDS and r.get('machine') in read and not turned(r)
             for r in obligations):
        parts.append('nothing disproven')
    else:
        parts.append('nothing could be established (0 of %d obligations hold)' % len(obligations))
    if deviations:
        parts.append('deviations: %d' % deviations)
    parts += ['%s: %d' % (word, n) for word, n in sorted(others.items())]
    if managed:
        parts.append('%s: %d' % (PROVIDER_MANAGED_WORDS, len(managed)))
    top = top_entry([e for e in entries if e.get('reason_class') != NOT_DECIDED], env)
    if top is not None and collection_unread(env):   # issue #1208: the gaps below come from the absent collection
        parts.append(NO_COLLECTION_WORDS)
    tail = 'not established: %d' % len(entries)
    if top is not None:                               # 2129 W2, W3: the count becomes a path
        tail += ' — top action: %s%s' % (_clip(top.get('action')), _quote_words(top.get('quote')))
    parts.append(tail)
    if req:
        parts.append(req)
    return _provisional_line('%s: %s' % (c, '; '.join(parts)), env)


def _provisional_line(line, env):
    words = provisional_words(env)
    return line if words is None else '%s; %s' % (line, words)


def lead_finding(envelope):
    """The finding the red first line names: the first of `red_findings`, or, when nothing could be read (a
    prove-class obligation keeps the colour red, DD-073 Addendum 1), the first prove-class one."""
    found = red_findings(envelope)
    if found and could_not_look(envelope):
        return next((f for f in found if f[0] == 'not_proven'), found[0])
    return found[0] if found else None


NO_COLLECTION_WORDS = "no machine's collection was read"


def _refused_for_representation(r):
    """Issue #1208 (REFUTATION-r2 F1): a refused entry's stored `status` decides (serve/envelope.py refusal_status
    gives a `malformed_output:` reason the status representation, and a profile's own refusal row sets it whatever
    its reason says); only an entry stored without `status` (before serve-071) falls back to its reason prefix."""
    if not isinstance(r, dict):
        return False
    if 'status' in r:
        return r.get('status') == 'representation'
    return str(r.get('reason') or '').startswith('representation')


def collection_unread(envelope):
    """Issue #1208: True when no reading was usable (`completion.usable_readings.count` 0) and every refused machine
    (a scope-limited one aside) was refused for representation, so the other gaps exist only because the collection
    is absent; False when no machine was refused or any refusal is of another status."""
    env = envelope if isinstance(envelope, dict) else {}
    c = env.get('completion') if isinstance(env.get('completion'), dict) else {}
    u = c.get('usable_readings') if isinstance(c.get('usable_readings'), dict) else {}
    m = _machines(env)
    if type(u.get('count')) is not int or u.get('count') != 0 or m is None:
        return False
    limited = scope_limited_machines(env)
    refused = [r for r in m['refused'] if not (isinstance(r, dict) and r.get('machine') in limited)]
    return bool(refused) and all(_refused_for_representation(r) for r in refused)


def top_entry(entries, envelope=None):
    """2129 W2/W3: the not-established entry whose action stands for the most frequent reason class (the first seen on
    a tie), leaving out the representation fallback when any other class is present; None when there is none.
    Issue #1208: when `envelope` says no machine's collection was read (`collection_unread`), the first representation
    entry is the top action whatever the other classes count, since they exist only because the collection is absent;
    when no entry is of that class (the refused machines wrote no rows), an entry without an id carrying the profile's
    representation action (REFUTATION-r2 F2). Issue #3222: the choice is made among the entries that ask something of
    someone (`_asks_nothing`); only when none does, among the bounds of the profile (`profile_bound`, whose action
    says there is nothing to do), and only when there is no bound either, among them all."""
    entries = [e for e in entries if isinstance(e, dict) and isinstance(e.get('action'), str) and e.get('action')]
    if not entries:
        return None
    if collection_unread(envelope):
        return next((e for e in entries if e.get('reason_class') == 'representation'),
                    {'reason_class': 'representation', 'action': representation_action(envelope.get('profile'))})
    entries = ([e for e in entries if not _asks_nothing(e)]
               or [e for e in entries if profile_bound(e)] or entries)
    counts, first = {}, []
    for e in entries:
        cls = e.get('reason_class')
        if cls not in counts:
            first.append(cls)
        counts[cls] = counts.get(cls, 0) + 1
    pool = [k for k in first if k != 'representation'] or first
    top = max(pool, key=lambda k: (counts[k], -first.index(k)))
    return next(e for e in entries if e.get('reason_class') == top)


TOP_ACTION_RULE = ('the action of the first entry of the most frequent reason class (the first seen on a tie), leaving '
                   'out representation when any other class is present, unless no usable reading was made and every '
                   'refused machine was refused for representation; entries that ask nothing (a bound of the profile, '
                   'or no requirement to state) count only when no other entry is left, the bounds first')


def top_action(entries, envelope=None):
    """Issue #652: the first line's top action as a checkable object, {text, reason_class, action_source,
    from_entries, rule}: `from_entries` lists the ids of the action-bearing entries of the chosen class, the ones the
    rule counted; `text` is `top_entry`'s action, unclipped (the line clips it to CAP). None when there is no
    action-bearing entry. The caller emits it only where the line prints one (a green verdict; verdict_line); pass the
    `envelope` so the choice is the line's (issue #1208, `collection_unread`)."""
    top = top_entry(entries, envelope)
    if top is None:
        return None
    counted = [e for e in entries if isinstance(e, dict) and isinstance(e.get('action'), str) and e.get('action')
               and e.get('reason_class') == top.get('reason_class') and profile_bound(e) == profile_bound(top)]
    return {'text': top['action'], 'reason_class': top.get('reason_class'), 'action_source': action_source(top),
            'from_entries': [e.get('id') for e in counted], 'rule': TOP_ACTION_RULE}


# ---------- serve-019: the requirements rows (serve/requirements_adapter.py; DD-071's three states) ----------
REQUIREMENT_STATES = ('holds', 'not_established', 'disproven')
UNREAD_CLASSES = ('not_understood', 'duplicate_id')       # the parser's own classes: a line it could not read


def requirement_rows(envelope):
    """The envelope's `requirements` rows (objects only), or None for an envelope that carries none (no text was
    sent, or an earlier server)."""
    rows = envelope.get('requirements') if isinstance(envelope, dict) else None
    if not isinstance(rows, list):
        return None
    return [r for r in rows if isinstance(r, dict)]


def requirement_counts(envelope):
    """{holds, not_established, disproven, not_proven} of the rows, or None (`requirement_rows`). not_proven is the
    overlapping subset of not_established whose display state reads not proven. S2-1: each grade of ASSUMED_HOLDS a
    holding row carries (`assumed_grades`) is the overlapping subset of holds whose rows carry it, present only when
    one does."""
    rows = requirement_rows(envelope)
    if rows is None:
        return None
    out = {s: len([r for r in rows if r.get('state') == s]) for s in REQUIREMENT_STATES}
    out['not_proven'] = len([r for r in rows if r.get('display_state') == 'not_proven'])
    for grade in ASSUMED_HOLDS:
        n = len([r for r in rows if r.get('state') == 'holds' and grade in assumed_grades(r)])
        if n:
            out[grade] = n
    return out


def requirements_words(envelope, held=''):
    """'requirements: h hold[, k <grades>], n not established[, d disproven]' for the first line, or None
    (`requirement_rows`). S2-1: h counts the rows that plainly hold; a row that holds on an assumed grade is counted
    once under its grades in the tree's words (`_held_on_assumed`, `grades_words`), never as a hold."""
    c = requirement_counts(envelope)
    if c is None:
        return None
    rows = requirement_rows(envelope)
    plain = len([r for r in rows if r.get('state') == 'holds' and not assumed_grades(r)])
    words = 'requirements: %d hold%s' % (plain, held) + ''.join(
        ', %d %s' % (len(held), grades_words(grades)) for grades, held in _held_on_assumed(rows))
    words += ', %d not established' % c['not_established']
    return words + (', %d disproven' % c['disproven'] if c['disproven'] else '')


def _requirement_label(row):
    if row.get('display_state') == 'not_proven' and row.get('state') == 'not_established':
        return 'not proven'
    return label(row.get('state') if row.get('state') in REQUIREMENT_STATES else 'not_established')


SENTENCE_CAP = 160                                # DD-070 item 1: the quoted sentence on the requirement line
# REFUTATION-034 F6 and R2 N3; coordination 2365/2379 (the declared-model lane's display decision): a format character
# (Unicode category Cf: bidi embeddings, overrides and isolates, zero-width marks, the BOM, the soft hyphen, the astral
# TAG characters) or a line or paragraph separator (Zl, Zp) can reorder, hide or split what a summary or an annotation
# shows. The sentence's exact code points are its identity (the JSON and the quote keep them); a human line shows each
# one as one ASCII space, one for one, so the 160-character bound holds.
_FORMAT_CATEGORIES = ('Cf', 'Zl', 'Zp')


def format_space(text):
    """`text` with every character of category Cf, Zl or Zp replaced by one ASCII space; nothing else changes."""
    t = '' if text is None else str(text)
    if t.isascii():
        return t
    return ''.join(' ' if unicodedata.category(c) in _FORMAT_CATEGORIES else c for c in t)


CONTRACT_WORDS = "the checker's PROFILE.json failed verification; nothing to do on your side — Symbolia repairs it"
# REFUTATION-034-R2 N6: the quote route's reason when a profile's metadata fails verification (its action agrees)
METADATA_ROUTE_WORDS = ("the checker's PROFILE.json failed verification; Symbolia repairs the profile; nothing to do on "
                        "your side")
_LOCATOR_KEYS = ('evidence_locator', 'locator', 'domain_locator')


def requirement_locator(row):
    """The first locator a requirement row's evidence (then its details) carries, bounded; None when it carries none.
    Never invented: a row without one prints none."""
    r = row if isinstance(row, dict) else {}
    for item in list(r.get('evidence') or ()) + list(r.get('details') or ()):
        if isinstance(item, dict):
            for key in _LOCATOR_KEYS:
                if _scalar(item.get(key)) and str(item[key]).strip():
                    return _clip(item[key])
    return None


def empty_domain_requirement(row, envelope):
    """The vacuous auth row (`_vacuous_row`) of a not-established requirement every matched obligation of which is one,
    or None: such a requirement reads as an empty domain whatever reason class its JSON row carries (issue #1292)."""
    matched = row.get('matched_obligations') if row.get('state') == 'not_established' else None
    if not isinstance(matched, list) or not matched:
        return None
    found = [_vacuous_row(envelope, m.get('machine'), m.get('id')) if isinstance(m, dict) else None for m in matched]
    return found[0] if all(found) else None


# issue #1292: a requirement line says its state once where its reason class only repeats it (requirement_line) on
# every answer the new core gave (_kernel_road; SENTENCE-TABLES-1 ruling B4, SAY-ONCE-ROAD), and on an earlier
# engine's answer only of this profile, as the line read before the new core
SAID_ONCE_PROFILE = 'python-auth-declared-model'


# Keep the compiler's MAX_READINGS=8 bound without importing its API-side dependencies into the Action renderer.
MAX_CHECKED_AS = 8


def _read_as_words(row, env, read_as):
    """Issue #4637: each statement of `read_as` in the profile's plain words (the envelope's `obligation_words`
    plain_checked for the obligation of the row's `compiled.children` at the same place), the statement as read where
    the envelope carries none: a canonical statement is the matcher's text (the observed PostgreSQL checker's
    `statement_ob`, with its unfilled {db} and internal ids), not the customer's."""
    compiled = row.get('compiled')
    kids = compiled.get('children') if isinstance(compiled, dict) else None
    if not isinstance(env, dict) or not isinstance(kids, list) or len(kids) != len(read_as):
        return read_as
    return [(_pr_words(env, k.get('obligation'), 'plain_checked') if isinstance(k, dict) else None) or s
            for k, s in zip(kids, read_as)]


def _checked_as_parts(row, env=None):
    """The accepted mapping's first eight statements (in the profile's words when `env` carries them,
    `_read_as_words`) and overflow count, or its unmapped reason; empty otherwise."""
    read_as = row.get('read_as')
    if isinstance(read_as, list) and read_as and all(isinstance(s, str) and s.strip() for s in read_as):
        read_as = _read_as_words(row, env, read_as)
        return read_as[:MAX_CHECKED_AS], max(0, len(read_as) - MAX_CHECKED_AS), None
    why = row.get('could_not_read')
    return ([], 0, why) if isinstance(why, str) and why.strip() else ([], 0, None)


def _checked_as(row, env=None):
    """The visible mapping, each part bounded and at most eight statements; overflow is named, never silently lost."""
    statements, more, why = _checked_as_parts(row, env)
    if statements:
        named = '; '.join('"%s"' % _clip(s) for s in statements)
        said = NOT_DECIDED_MAPPED if row.get('reason_class') == NOT_DECIDED else ' — checked as: '
        return '%s%s%s' % (said, named, '; %d more' % more if more else '')
    return ' — checked as: no rule; %s' % _clip(why) if why is not None else ''


def requirement_line(row, envelope=None):
    """'<id> — "<sentence>" — <state> — <reason class>[ — <locator>] — <action>[ — quote USD a–b]' for one requirement
    row (DD-070 item 1): the sentence as written, bounded to SENTENCE_CAP characters with …, the locator when the row's
    evidence carries one. A holds or disproven line whose reason class reads the same as its state says it once on an
    answer the new core gave, of every profile (#1292; SENTENCE-TABLES-1 ruling B4 keyed on `_kernel_road`,
    SAY-ONCE-ROAD), and on an earlier engine's answer of SAID_ONCE_PROFILE alone; a line whose row carries the
    core's assumed grade (`assumed_grades`) names it ("holds on assumed code"; both, joined by GRADE_JOIN, on a row
    that carries two), with or without `envelope`, never a plain holds; an empty-domain requirement
    (`empty_domain_requirement`) reads
    '<state> — empty domain, nothing to check — <the row's reason>', with no action. Plain text, every part bounded;
    the summary, the annotations and the Action's log read the same words. A row read in the customer's own words says
    what it was checked as after the sentence (`_checked_as`). The JSON row is never changed."""
    r = row if isinstance(row, dict) else {}
    sentence = _CONTROL.sub(' ', '' if r.get('sentence') is None else str(r.get('sentence')))
    if len(sentence) > SENTENCE_CAP:
        sentence = sentence[:SENTENCE_CAP - 1] + '…'
    checked = _checked_as(r, envelope)
    vacuous = empty_domain_requirement(r, envelope) if isinstance(envelope, dict) else None
    if vacuous is not None:
        reason = vacuous.get('reason')
        return format_space('%s — "%s"%s — %s — empty domain, nothing to check%s' % (
            _clip(r.get('id')), sentence, checked, _requirement_label(r), ' — %s' % _clip(reason) if reason else ''))
    locator = requirement_locator(r)
    # REFUTATION-034 F7: a failed producer verification is Symbolia's to repair, said so in the customer's words
    action = CONTRACT_WORDS if r.get('reason_class') == 'checker_contract' else _clip(r.get('establishing_action'))
    state, reason = _requirement_label(r), _clip(label(r.get('reason_class')))
    loc, quote = ' — %s' % locator if locator else '', _quote_words(r.get('formalisation_quote'))
    said_once = reason == state and (_kernel_road(envelope) or (
        isinstance(envelope, dict) and envelope.get('profile') == SAID_ONCE_PROFILE))
    # SAY-ONCE-ROAD, S2-1 (KEY-RAILS node 3: the assumed grade is never shown as a plain holds): a line whose row
    # carries the core's assumed grade of its state (`assumed_grades`) names every one in the tree's own words
    # (`label`, as the row lists and the summary's "Named assumptions" lines print it), and trails no plain state
    graded = [g for g in assumed_grades(r) if g.startswith(str(r.get('state')))]
    shown = grades_words(graded) if graded else state
    unread = _refused_offer_unread(r, envelope)
    if unread:      # #6238: a formalisation cannot establish a line on a machine the reader refused
        action, quote = 'Assure could not read %s; request coverage at %s' % (
            _pr_unread_parts(unread), COVERAGE_ROUTE), ''
    # each said-once template names its state, so tools/ci/phrase_pins.py --explain-line resolves it here (#1397)
    if graded and reason == state:
        return format_space('%s — "%s"%s — %s%s — %s%s' % (_clip(r.get('id')), sentence, checked, shown, loc, action, quote))
    if said_once and state == 'holds':
        return format_space('%s — "%s"%s — holds%s — %s%s' % (_clip(r.get('id')), sentence, checked, loc, action, quote))
    if said_once and state == 'disproven':
        return format_space('%s — "%s"%s — disproven%s — %s%s' % (_clip(r.get('id')), sentence, checked, loc, action, quote))
    if r.get('reason_class') == NOT_DECIDED:     # UNREAD-SENTENCE-1: no cause, no action
        return format_space('%s — "%s"%s — %s — not decided%s' % (_clip(r.get('id')), sentence, checked, state, loc))
    line = '%s — "%s"%s — %s — %s%s — %s%s' % (
        _clip(r.get('id')), sentence, checked, shown, reason, loc, action, quote)
    return format_space(line)


def _refused_offer_unread(row, envelope):
    """#6238: the unread lines (`_pr_unread`) a `machines.refused` reason of a coverage kind (COVERAGE_REFUSAL_KINDS)
    names, for a not-established missing_method row whose formalisation quote cannot run; [] for any other row."""
    q = row.get('formalisation_quote')
    if not (isinstance(envelope, dict) and row.get('state') == 'not_established'
            and row.get('reason_class') == 'missing_method'
            and isinstance(q, dict) and q.get('execution_available') is False):
        return []
    return _pr_unread(envelope, COVERAGE_REFUSAL_KINDS)


def _requirement_findings(env, found):
    """serve-019: the requirement rows as findings of `red_findings` (the one decision): a disproven row as
    'disproven' with its matched obligation's machine and id (so its witness is the reading's own), a row that reads
    not proven as 'not_proven'. A row whose matched obligations are already named is left out: an obligation is listed
    once."""
    named = {i for _, i, _ in found if i is not None}
    out = []
    for r in requirement_rows(env) or ():
        kind = ('disproven' if r.get('state') == 'disproven' else
                'not_proven' if r.get('display_state') == 'not_proven' and r.get('state') == 'not_established' else None)
        if kind is None:
            continue
        matched = [m for m in r.get('matched_obligations') or () if isinstance(m, dict)]
        if any(m.get('id') in named for m in matched):
            continue
        first = matched[0] if matched else {}
        out.append((kind, r.get('id'), {'machine': first.get('machine'), 'id': first.get('id'),
                                        'status': 'fails' if kind == 'disproven' else 'not_proven',
                                        'status_text': r.get('reason_class'), 'reason': r.get('reason'),
                                        'requirement': r.get('id')}))
    return out


# ---------- DD-073 Addendum 2 (heading 2133): the plain-language layer, closed templates, no model ----------
# The subject and the family each profile's meaning sentence names, by the profile id's first word.
PROFILE_WORDS = {'postgresql': ('database configuration', 'PostgreSQL'), 'http': ('HTTP responses', 'HTTP')}
DEFAULT_PROFILE_WORDS = ('system', 'software')
# issue #1292: the green head that says what the auth profile read, in the place of the generic "safe <family> setups"
# (head when AUTH-1 and AUTH-2 both hold, head otherwise), each naming the subject `auth_subject` gives (issue #5280)
GREEN_HEADS = {'python-auth-declared-model': ('Every route in your %s is guarded as your declaration says.',
                                              'Nothing read in the routes of your %s contradicts your declaration.')}
# issue #5280: what the auth profile's sentences call the customer's code, by the `stack` the reading carries; any other
# or absent stack is "app", never a framework the reading did not read
AUTH_SUBJECTS = {'python/flask': 'Flask app', 'python/fastapi': 'FastAPI app', 'python/django': 'Django app',
                 'python/stdlib-http': 'HTTP service'}
AUTH_SUBJECT_DEFAULT = 'app'


def reading_stack(readings):
    """The `stack` a verdict's readings carry ({machine: reading}, the first reading naming a string one), or None."""
    for r in (readings or {}).values() if isinstance(readings, dict) else ():
        if isinstance(r, dict) and isinstance(r.get('stack'), str):
            return r['stack']
    return None


def verdict_stack(env):
    """Issue #5280: the stack a verdict was read as: its envelope's `stack` (serve/envelope.py `build`, beside the
    readings), else the `stack` its readings carry (a verdict stored before the field), else None."""
    stack = env.get('stack') if isinstance(env, dict) else None
    return stack if isinstance(stack, str) else reading_stack(env.get('readings') if isinstance(env, dict) else None)


def auth_subject(stack):
    """Issue #5280: "Flask app", "FastAPI app", "Django app" or "HTTP service" for a served stack, else "app"."""
    return AUTH_SUBJECTS.get(stack, AUTH_SUBJECT_DEFAULT) if isinstance(stack, str) else AUTH_SUBJECT_DEFAULT
# STEP-WORDS-1 (the lead's ruling): on the new core's road observed PostgreSQL answers missing_baseline for a release
# outside the pinned record's majors, or for a release INSIDE one where the record's letters disagree (OpenPremise
# kernel/profiles/pg-observed/baseline/RULES.json at c9dabdae and 74dcaf17: every rule reads releases 140000 to below
# 190000; kernel/cases/CHECK-CASES.md, cve-letters-140008, -150003, -140001). The observed major
# (`readings.inputs.major`) tells them apart; with none the words are as before. Listed in the unit's DESIGN.md with
# their neighbours: "no pinned baseline for major %s", "a pinned baseline for major %s", and the because below.
OBSERVED_PINNED_MAJORS = (14, 15, 16, 17, 18)
BASELINE_DISAGREE_WORDS = 'the pinned baselines do not agree about this release of major %s'
BASELINE_DISAGREE_NEEDS = 'pinned baselines that agree about this release of major %s'
BASELINE_DISAGREE_BECAUSE = 'the pinned baselines do not agree about this release'
BASELINE_DISAGREE_UNCHECKED = BASELINE_DISAGREE_BECAUSE + '; nothing for you to do'


def baseline_disagrees(profile_id, readings):
    """STEP-WORDS-1: the observed major, where a missing_baseline row of the new core's road on observed PostgreSQL is
    the pinned record disagreeing about the release (the major is inside OBSERVED_PINNED_MAJORS), else None."""
    if profile_id != 'postgresql-observed-baseline' or not (
            isinstance(readings, dict) and isinstance(readings.get('kernel_run'), dict)):
        return None
    inputs = readings.get('inputs') if isinstance(readings.get('inputs'), dict) else {}
    major = inputs.get('major')
    return major if type(major) is int and major in OBSERVED_PINNED_MAJORS else None


# Why a check could not be completed, for "mostly because ...", one per closed reason class.
CLASS_BECAUSE = {'needs_intent': 'they depend on what the system is for, which has not been stated',
                 'not_observed': 'some facts were not collected',
                 'missing_baseline': 'the baselines for this major version are not pinned yet',
                 'missing_method': 'Assure has no method yet for some of these shapes',
                 'representation': 'some input could not be represented',
                 NOT_BUILT: 'Assure does not decide some of these rules yet',                    # STATUS-TRUTH-1
                 PART_UNREAD: 'part of the input they read was not read'}                        # STATUS-TRUTH-1
CLASS_BECAUSE[NOT_FOOTED] = CLASS_BECAUSE[NOT_BUILT]       # STATUS-TRUTH-2: true of a turned rule too, and no new words


def _profile_words(env):
    pid = env.get('profile') if isinstance(env.get('profile'), str) else ''
    return PROFILE_WORDS.get(pid.split('-', 1)[0], DEFAULT_PROFILE_WORDS)


def _sentence(text):
    t = _clip(text).strip().rstrip('.')
    return (t[:1].upper() + t[1:] + '.') if t else ''


def consequence(env, ob_id):
    """The obligation's consequence sentence from the profile (`consequences`, carried from the checker's PROFILE.json),
    or "Consequence not yet stated for <id>." — never invented. STEP-WORDS-1 (the lead's ruling): on the new core's
    road (`_kernel_road`) a rule whose row states none gives '' and its callers print nothing there."""
    c = env.get('consequences') if isinstance(env.get('consequences'), dict) else {}
    text = c.get(ob_id) if isinstance(c.get(ob_id), str) and c.get(ob_id).strip() else None
    if text:
        return _sentence(text)
    return '' if _kernel_road(env) else 'Consequence not yet stated for %s.' % _clip(ob_id)


def _led(first, rest):
    """'<first> <rest>', or `rest` alone where `first` (a consequence) is '' (STEP-WORDS-1)."""
    return '%s %s' % (first, rest) if first else rest


def meaning_line(envelope):
    """`_meaning_line`, then (serve-019) for an envelope that carries requirement rows: "<u> of <N> requirements in
    requirements.md could be read." (u leaves out the lines the parser could not read)."""
    line = _meaning_line(envelope)
    rows = requirement_rows(envelope)
    if line is None or rows is None:
        return line
    read = len([r for r in rows if r.get('reason_class') not in UNREAD_CLASSES])
    return '%s %d of %d requirements in requirements.md could be read.' % (line, read, len(rows))


def _meaning_line(envelope):
    """DD-073 Addendum 2 (a): one sentence (or two) under the first line saying what it means, from a closed template
    per colour; None for an envelope without `colour`.
    - green: "Nothing in your <subject> contradicts what is known about safe <family> setups. <n> of <N> checks could
      not be completed, mostly because <the top reason class in words, or the bound's when the top entry is a bound
      of the profile, issue #4329>. That is a gap in what we could see; your
      <subject> is unchanged by it." ("All <N> checks could be completed." when n is 0);
    - red: the first finding's consequence, then for a disproof "The finding is at <locator> (<object>, <access
      path>)." when its witness names a locator, else "The reading <id> fails; the record carries no witness to point
      at."; on the new core's road a witness with names and no place reads "The finding is about <object>, <access
      path>." and one that holds only the kernel's fact "The reading <id> fails; the evidence is in the record."
      (WITNESSES-1); for the other kinds what was chosen or not proven;
    - yellow: "We could not read the collected files (the submitted input for Python), so nothing below is a finding
      about your <subject>. <Action>."."""
    env = envelope if isinstance(envelope, dict) else {}
    c = env.get('colour')
    if c not in COLOURS:
        return None
    subject, family = _profile_words(env)
    if c == 'yellow':
        what = 'submitted input' if env.get('profile') == 'python-auth-declared-model' else 'collected files'
        if decided_no_rule(env):
            return NO_RULE_DECIDED_MEANING % (what, subject, _sentence(_yellow_action(env)))
        return ('We could not read the %s, so nothing below is a finding about your %s. %s'
                % (what, subject, _sentence(_yellow_action(env))))
    if c == 'green' and all_vacuous(env):               # reading B: nothing fell in the scope of a rule
        return ALL_VACUOUS_MEANING % subject
    if c == 'green':
        entries = [e for e in env.get('not_established') or () if isinstance(e, dict)]
        obligations = _obligation_rows(env)
        with_rows = {r.get('id') for r in obligations}
        # issue #3372 (as R5-3 on the first line): an entry with no row of its own counts in N too
        n_all = len(obligations) + len([e for e in entries if e.get('id') not in with_rows])
        head = 'Nothing in your %s contradicts what is known about safe %s setups.' % (subject, family)
        if env.get('profile') in GREEN_HEADS:
            guarded, other = GREEN_HEADS[env['profile']]
            subject = auth_subject(verdict_stack(env))                       # issue #5280: the stack read
            held = {r.get('id') for r in _rows(env) if r.get('status') == 'holds'}
            head = (guarded if {'AUTH-1', 'AUTH-2'} <= held else other) % subject
        undecided = [e for e in entries if e.get('reason_class') == NOT_DECIDED]
        others = [e for e in entries if e.get('reason_class') != NOT_DECIDED]
        top = top_entry(others, env)
        verb = 'are' if subject.endswith('s') else 'is'          # "your HTTP responses are unchanged by it"
        if undecided:
            # The rules the check did not decide name no cause and nothing about the configuration; the other rows are
            # counted and left to their own lines below.
            head = NOT_DECIDED_OPENING % subject
            if not others:
                return '%s %d of %d checks could not be completed. Assure did not reach a decision on them.' % (
                    head, len(entries), n_all)
            return ('%s %d of %d checks could not be completed. Assure did not reach a decision on %d of them. '
                    % (head, len(entries), n_all, len(undecided)) + NOT_DECIDED_OTHERS % len(others))
        # STATUS-TRUTH-1: the two classes name no step, so top_entry passes them over; where one of them is the most
        # frequent class of the rows not completed, it is the because, and the rows are never counted as completed
        counted = {}
        for e in others:
            counted[e.get('reason_class')] = counted.get(e.get('reason_class'), 0) + 1
        most = max(counted, key=lambda k: (counted[k], -list(counted).index(k))) if counted else None
        if not entries or (top is None and most not in KERNEL_CLASSES):
            return '%s All %d checks could be completed.' % (head, n_all)
        because = (CLASS_BECAUSE[most] if most in KERNEL_CLASSES
                   else HTTP_TLS_BOUND_BECAUSE if profile_bound(top)    # issue #4329: a bound, not a fact to collect
                   else BASELINE_DISAGREE_BECAUSE if top.get('reason_class') == 'missing_baseline'
                   and baseline_disagrees(env.get('profile'), env.get('readings')) is not None      # STEP-WORDS-1
                   else CLASS_BECAUSE.get(top.get('reason_class'), CLASS_BECAUSE['representation']))
        # heading 2203 (the Director's "state the positive" rule): no "x, not y" tail
        return ('%s %d of %d checks could not be completed, mostly because %s. That is a gap in what we could see; your '
                '%s %s unchanged by it.' % (head, len(entries), n_all, because, subject, verb))
    lead = lead_finding(env)
    if lead is None:
        return None
    kind, ob_id, row = lead
    ob_id = ob_id if ob_id is not None else (row or {}).get('machine')
    first = consequence(env, ob_id)
    if kind == 'disproven' and row is not None:
        obj, path, locator = _witness_fields(env, row)
        where = ', '.join(x for x in (obj, path) if x is not None)
        if locator is not None:                       # the coordinator's closed words, before the freeze
            return _led(first, 'The finding is at %s%s.' % (locator.rstrip('.'), ' (%s)' % where if where else ''))
        if where and _kernel_road(env):               # WITNESSES-1: names, no place
            return _led(first, 'The finding is about %s.' % where)
        if _kernel_road(env) and _holds_fact(env, row):   # WITNESSES-1: the kernel's fact alone
            return _led(first, 'The reading %s %s; the evidence is in the record.' % (
                _clip(ob_id), _clip(label(row.get('status')))))
        return _led(first, 'The reading %s %s; the record carries no witness to point at.' % (
            _clip(ob_id), _clip(label(row.get('status')))))
    if kind == 'not_proven':
        return _led(first, '%s is a prove-class obligation, and it was not proven.' % _clip(ob_id))
    if kind == 'strict':
        return _led(first, '%s is marked security, it is not resolved, and you chose strict.' % _clip(ob_id))
    return _led(first, '%s reads %s, a status you chose to stop on.'          # R2-2: never asserts nothing is disproven
                % (_clip(ob_id), _clip(shown_status(row))))


def _holds_fact(env, row):
    """True where the row's first witness in `readings` carries the kernel's deciding fact (`fact`, WITNESSES-1)."""
    w, _ = _first_witness(env, row)
    return isinstance(w, dict) and isinstance(w.get('fact'), dict)


def _witness_fields(env, row):
    """(object, access path, locator) of the row's first witness in `readings`, each bounded or None; all None when
    the reading carries no witness object. On the declared profile's M5 a verified declared_actionability projection
    gives all three; otherwise the witness's own keys, descending into a nested `transition` and the obligation's
    sibling `locator` {access_path, catalog_field, input_pointer} (the M5 explorer's shape, issue #833)."""
    try:
        rd = (env.get('readings') or {}).get(row.get('machine'))
        profile = env.get('profile')
        profile_id = profile.get('id') if isinstance(profile, dict) else profile
        if profile_id == 'postgresql-declared-model' and row.get('machine') == 'M5' and isinstance(rd, dict):
            projection = rd.get('actionability')
            if isinstance(projection, dict) and projection.get('schema') == 'assure.declared-m5.actionability/v1':
                projected = projection.get(row.get('id'))
                if isinstance(projected, dict) and projected.get('verified') is True:
                    fields = (projected.get('object'), projected.get('access_path'), projected.get('evidence_locator'))
                    if all(_scalar(value) for value in fields):
                        return tuple(_clip(value) for value in fields)
    except (AttributeError, TypeError):
        pass
    w, sibling = _first_witness(env, row)
    if not isinstance(w, dict):
        return None, None, None
    flow = w.get('flow') if isinstance(w.get('flow'), dict) else {}
    records = w.get('records') if isinstance(w.get('records'), list) else []
    transition = w.get('transition') if isinstance(w.get('transition'), dict) else {}
    locator = sibling if isinstance(sibling, dict) else {}
    out = []
    for options in ((w.get('object'), w.get('role'), w.get('owner'), flow.get('user'), flow.get('role')),
                    (w.get('path'), transition.get('path'), locator.get('access_path'), w.get('command'),
                     transition.get('command'), w.get('rule_id'), flow.get('transport'), flow.get('name')),
                    (w.get('locator'), _locator_words(locator), sibling if not locator else None,
                     records[0] if records else None)):
        v = next((x for x in options if _scalar(x)), None)
        out.append(_clip(v) if v is not None else None)
    return tuple(out)


def _locator_words(locator):
    """'<catalog_field> <input_pointer>' for the M5 explorer's locator object, whichever of the two it names; None
    when it names neither (issue #833)."""
    words = [locator.get(key) for key in ('catalog_field', 'input_pointer') if _scalar(locator.get(key))]
    return ' '.join(str(word) for word in words) if words else None


def why_lines(envelope):
    """DD-073 Addendum 2 (b): one line per disproven or deviating obligation (the envelope's `why`): "<id>: <its
    statement> <its consequence>", the statement from the reading (or the profile) and the consequence from the profile,
    "Consequence not yet stated for <id>." where it gives none. Plain text, bounded."""
    env = envelope if isinstance(envelope, dict) else {}
    out = []
    for w in env.get('why') or ():
        if not isinstance(w, dict):
            continue
        statement = _sentence(w.get('statement')) if isinstance(w.get('statement'), str) else ''
        said = consequence(env, w.get('id'))
        if not said:                              # STEP-WORDS-1: on the road, no consequence: the statement alone
            if statement:
                out.append('%s: %s' % (_clip(w.get('id')), statement))
            continue
        out.append(('%s: %s %s' % (_clip(w.get('id')), statement, said)).replace('  ', ' '))
    return out


def _strict_words(env):
    """2073 N6: 'strict: no obligations marked' when the strict preset is set and the profile marks no obligation;
    otherwise 'strict: n of m security obligations observable at this pin', where m counts the intent-free security
    obligations and n those of them the collector pin can observe (serve-026)."""
    pol = env.get('policy') if isinstance(env.get('policy'), dict) else {}
    b = env.get('bias') if isinstance(env.get('bias'), dict) else {}
    if STRICT in (pol.get('fail_on') or ()) and not b.get('security'):
        return 'strict: no obligations marked'
    if STRICT in (pol.get('fail_on') or ()):           # the security obligations the collector pin can observe
        # serve-026: of the intent-free ones; an intent-bound obligation is unobservable by any collector, not this pin
        sec = [i for i in b.get('security') or () if i not in set(b.get('intent_bound') or ())]
        seen = [i for i in sec if i not in set(b.get('unobservable') or ())]
        return 'strict: %d of %d security obligations observable at this pin' % (len(seen), len(sec))
    return None


def _outcome_words(env):
    if gate_stopped(env):
        return 'No reading: input integrity'
    if env.get('outcome') != 'verdict':
        return 'No verdicts'
    return 'Readings'


def _sql_line(statement):
    """One line of SQL for a fenced block: control characters and newlines become spaces; a fence inside is broken;
    bounded."""
    text = _CONTROL.sub(' ', ' '.join(str(statement).splitlines()))
    text = text.replace('```', '` ` `')
    return text if len(text) <= CAP * 2 else text[:CAP * 2 - 1] + '…'


def _grouped(entries):
    """3908 (1): one entry per (object, fix statement), in first-seen order, naming every machine and obligation that
    carries it ("M6 SD-1-OB, SD-3-OB; M7 SD-1-OB"). The checker attaches the same finding to each obligation an
    object fails (3817); the reader sees the object once."""
    order, refs = [], {}
    for r, f in entries:
        fix = f.get('fix') if isinstance(f.get('fix'), dict) else {}
        key = (f.get('object'), fix.get('statement') if isinstance(fix.get('statement'), str) else None)
        if key not in refs:
            order.append((key, f))
            refs[key] = {}
        ids = refs[key].setdefault(r.get('machine'), [])
        if r.get('id') not in ids:
            ids.append(r.get('id'))
    return [('; '.join('%s %s' % (esc(m), ', '.join(esc(i) for i in ids)) for m, ids in refs[key].items()), f)
            for key, f in order]


def disclosure_lines(f):
    """3946 (as revised in 3971, absent-safe): the finding's `disclosures` ([{text, witnesses}], the checker's own
    sentences, never derived here), one line each: '<text> (<witnesses> of <witness_count> paths)', or the bare text
    when `witnesses` equals `witness_count`. [] when the finding carries no well-formed entry."""
    entries = f.get('disclosures') if isinstance(f, dict) and isinstance(f.get('disclosures'), list) else ()
    count = f.get('witness_count') if isinstance(f, dict) else None
    out = []
    for e in entries:
        if not isinstance(e, dict) or not isinstance(e.get('text'), str) or not e['text']:
            continue
        n = e.get('witnesses')
        text = _clip(e['text'])
        if type(n) is int and type(count) is int and n != count:
            text += ' (%d of %d paths)' % (n, count)
        out.append(text)
    return out


def _fix_lines(f, lead=None):
    fix = f.get('fix') if isinstance(f.get('fix'), dict) else {}
    out = []
    if isinstance(fix.get('statement'), str) and fix['statement']:
        out += [''] + (['  %s' % lead] if lead else []) + ['```sql', _sql_line(fix['statement']), '```', '']
    if isinstance(fix.get('then'), str) and fix['then']:
        out += ['  %s' % esc(fix['then']), '']
    told = disclosure_lines(f)                        # 3946/3971: each disclosure under the fix line
    if told:
        out += ['  %s' % esc(t) for t in told] + ['']
    return out


def _section(out, title, entries, line, suffix=''):
    if not entries:
        return
    out += ['%s: %d%s' % (title, len(entries), suffix), '']
    for refs, f in entries[:MAX_ANNOTATIONS]:
        out += line(refs, f)
    if len(entries) > MAX_ANNOTATIONS:
        out.append('- and %d more' % (len(entries) - MAX_ANNOTATIONS))
    while out and out[-1] == '':
        out.pop()
    out.append('')


def findings_lines(envelope):
    """serve-077 (3817 point 4; 3908): the first screen's findings, from the readings' `findings` on read machines
    (never derived here). Each object is listed once with every machine and obligation that carries it, and counts
    are distinct objects (3908 (1)). The customer's own first: each app finding with its `fix.statement` as a
    one-line ```sql block, then its `then` sentence. A fix of kind `sql_if_intended` (3836) sits on a reading that is
    not a verdict: it goes under "To review", led by "If this is what you intend:", and never under "Your findings"
    (3908 (2)). Unknown next with its `fix_note`; platform and extension under one secondary heading with their
    counts, each with its `fix_note` (who maintains it). [] when no reading carries findings."""
    env = envelope if isinstance(envelope, dict) else {}
    groups = {c: [] for c in OWNER_CLASSES}
    review = []
    for r, found in _findings_rows(env):
        for f in found:
            fix = f.get('fix') if isinstance(f.get('fix'), dict) else {}
            if f['owner_class'] == 'app' and fix.get('kind') == 'sql_if_intended':
                review.append((r, f))
            else:
                groups[f['owner_class']].append((r, f))
    if not any(groups.values()) and not review:
        return []
    out = []

    def note(f):
        n = f.get('fix_note') if isinstance(f.get('fix_note'), str) else ''
        return ' — %s' % esc(n) if n else ''
    _section(out, '### Your findings', _grouped(groups['app']),
             lambda refs, f: ['- %s: %s' % (refs, esc(f.get('object')))] + _fix_lines(f))
    _section(out, '### To review', _grouped(review),
             lambda refs, f: ['- %s: %s' % (refs, esc(f.get('object')))] + _fix_lines(f, 'If this is what you intend:'))
    _section(out, '### Not resolved to one function', _grouped(groups['unknown']),
             lambda refs, f: ['- %s: %s%s' % (refs, esc(f.get('object')), note(f))])
    platform, extension = _grouped(groups['platform']), _grouped(groups['extension'])
    _section(out, "#### Platform-owned, someone else's to fix", platform + extension,
             lambda refs, f: ['- %s: %s (%s)%s' % (refs, esc(f.get('object')), esc(f.get('owner_class')), note(f))],
             ' (platform %d, extension %d)' % (len(platform), len(extension)))
    return out


def _headline(env):
    line = first_line(env)
    words = _outcome_words(env)
    return words if line is None else '%s. %s' % (line, words)


# Launch 2026-10-12: the only link a summary prints, the server's Premium upgrade line (serve/api.py `upgrade_for`):
# a Stripe Payment Link on buy.stripe.com, with a query of plain characters, as a Markdown autolink. Anything else in
# `upgrade` is not printed (ACTION-07 holds for every other link-shaped text).
_UPGRADE_URL = re.compile(r'https://buy\.stripe\.com/[A-Za-z0-9_./-]+(\?[A-Za-z0-9_.~%=&-]*)?')


def upgrade_markdown(envelope):
    """The job summary's first line and a blank line when the answer carries `upgrade` {"url", "line"}, which a server
    with a Premium payment link adds for a free account (serve/api.py `upgrade_for`, with `notice` when its once-only
    balance is spent) or for a gifted Premium or Pro plan in its last 30 days (`gift_upgrade_for`: `notice` "Your gifted
    <plan> plan ends on <until>." and `line` "To keep it, upgrade at <url>"): `notice` when it is one plain sentence,
    then the line's words, escaped, then its url as `<url>`. '' when `upgrade` is absent or malformed: a url that is not
    a buy.stripe.com link, or a line that does not end in its url."""
    up = envelope.get('upgrade') if isinstance(envelope, dict) else None
    if not isinstance(up, dict):
        return ''
    url, line = up.get('url'), up.get('line')
    if not (isinstance(url, str) and isinstance(line, str) and _UPGRADE_URL.fullmatch(url)
            and line.endswith(' ' + url)):
        return ''
    words = line[:-len(url)].rstrip()
    if not words or _CONTROL.search(words) or len(words) > CAP:
        return ''
    # issue #2306 item 4: a spent free balance is said once, at the start of the same line; a notice that is not one
    # plain sentence (a link, a control character, too long) is left out and the pay line prints as before
    notice = up.get('notice')
    if isinstance(notice, str) and notice and not _CONTROL.search(notice) and len(notice) <= CAP \
            and '://' not in notice and not _UPGRADE_URL.search(notice):
        words = notice.strip() + ' ' + words
    return '%s <%s>\n\n' % (_esc_line(words), url)


# Issue #4580 (launch, readable report; the Director, 18 Oct 2026: "the auto-gen reports in beta testing today without
# the readability or conversion mechanisms"): the job summary opens with one plain sentence of what happened and the
# steps in customer words, then the comment's own sections (`_pr_sections`); the full reading an agent reads (colour,
# statuses, reason codes, obligation ids, exit) follows in one fold, unchanged apart from its heading line. Fixed
# templates over the envelope's own words, never model text.
SUMMARY_STEPS_HEAD = 'What to do next'
SUMMARY_FOLD = ('<details><summary>Details for agents: every reading with its status, reason and obligation id, and '
                'the exit</summary>')
SUMMARY_STEP_UNREAD = ('Look at the line named above: Assure does not read it yet. Rewrite it in a form Assure reads, '
                       'or tell Symbolia it needs reading, then run Assure again.')
SUMMARY_STEP_NO_READING = 'Read the details below for what stopped the check, fix it, then run Assure again.'
# note 5 (chief 5629): a reader gap is Assure's, so the step asks no fix of the customer's code; only an input fault
# (the input integrity gate, `a0`) asks for the fix above
SUMMARY_STEP_READER_GAP = 'Nothing in your code needs to change: Assure does not read the line named above yet.'
SUMMARY_STEP_NOT_DECIDED = ('Read the details below for what stopped the check. Where they name a line Assure does not '
                            'read yet, nothing in your code needs to change.')
SUMMARY_STEP_BROKEN = 'Fix each broken rule below: each one names the line and the fix, then run Assure again.'
SUMMARY_STEP_FINDINGS = 'Look at each finding below and decide whether this change meant it.'
SUMMARY_STEP_UNCHECKED = 'Read "Not checked yet" below: each rule there says why Assure could not decide it yet.'
# UNREAD-SENTENCE-1: the rules of the NOT_DECIDED class stand under their own heading, with their own step
NOT_DECIDED_HEADING = 'Not decided'
SUMMARY_STEP_UNDECIDED = ('Read "Not decided" below: each rule there was not decided; nothing there says it is kept or '
                          'broken.')
# PRE-PIN-WORDS-1: an answer holds and Assure decides; printed only when no broken rule, finding or listed undecided rule
# stands (a quiet undecided rule may), so it names the rules Assure decided
SUMMARY_STEP_NONE = 'Nothing to do: every rule Assure decided holds.'
# Where the policy stops the job on a finding that is not a broken rule (`pr_reading`'s `stops`: the findings that bind
# the exit, `binding_reason`), the summary says so first and names each kind, in this order, for a count of one and of
# more; findings that do not bind (`loose`) are counted apart. Nothing else moves: where nothing but broken rules binds
# the exit, the sentences and steps above stand.
SUMMARY_STOP_KINDS = (('deviates', '1 recommendation not followed', '%d recommendations not followed'),
                      ('not_proven', '1 rule it asks to be proved that is not proved',
                       '%d rules it asks to be proved that are not proved'),
                      ('strict', '1 security rule left unresolved under the strict preset',
                       '%d security rules left unresolved under the strict preset'),
                      ('chosen', '1 finding of a status it names', '%d findings of a status it names'))
SUMMARY_STOPS = 'Your policy stops this change for: %s. No rule Assure decided is broken by it.'
SUMMARY_STOPS_BROKEN = 'This change breaks %s. Your policy also stops it for: %s.'
SUMMARY_LOOSE = ('1 other finding below needs a look.', '%d other findings below need a look.')
SUMMARY_STEP_STOPS = ('Each thing that stops the job is listed below with its reason. Mend it, or take it to whoever '
                      'sets your policy if this change means to leave it.')
SUMMARY_STEP_LOOSE = 'Look at each other finding below and decide whether this change meant it.'


def summary_headline(envelope, reading=None):
    """The job summary's one plain sentence of what happened (issue #4580), from the comment's reading (`pr_reading`):
    the lines Assure could not read, no reading, what the policy stops the change for beside any broken rules (each
    kind of `stops` named, then the findings that do not bind), the broken rules, the other findings, or none broken."""
    rd = reading if reading is not None else pr_reading(envelope)
    if rd['unread']:
        return _pr_unread_words(rd['unread'])
    if all_vacuous(envelope):                     # reading B: nothing fell in the scope of a rule, said plainly
        return ALL_VACUOUS_HEADLINE
    if rd['no_reading'] is not None:
        return 'Assure reached no reading of this change.'
    n = sum('conditional_grade' not in item for item in rd['broken'])
    conditional = rd.get('assumed', ())
    if conditional:
        parts = (['This change breaks %s.' % _plural(n, 'rule', 'rules')] if n else [])
        parts.append(_conditional_counts(conditional) + '.')
        stops = rd.get('stops') or {}
        if stops:
            listed = ', '.join(one if stops[kind] == 1 else many % stops[kind]
                               for kind, one, many in SUMMARY_STOP_KINDS if stops.get(kind))
            parts.append('Your policy also stops this change for %s.' % listed)
        return ' '.join(parts)
    stops = rd.get('stops') or {}
    if stops:
        items = '; '.join(one if stops[kind] == 1 else many % stops[kind]
                          for kind, one, many in SUMMARY_STOP_KINDS if stops.get(kind))
        words = (SUMMARY_STOPS_BROKEN % (_plural(n, 'rule', 'rules'), items) if n else SUMMARY_STOPS % items)
        loose = rd.get('loose') or 0
        if loose:
            words += ' ' + (SUMMARY_LOOSE[0] if loose == 1 else SUMMARY_LOOSE[1] % loose)
        return words
    if n:
        return 'This change breaks %s.' % _plural(n, 'rule', 'rules')
    k = len(rd['deviations']) + len(rd['others'])
    if k:
        return 'No rule Assure decided is broken by this change; %s below %s a look.' % (
            _plural(k, 'finding', 'findings'), 'needs' if k == 1 else 'need')
    return 'No rule Assure decided is broken by this change.'


def _summary_job_words(env):
    """'The job does not stop (exit 0).' or 'The job stops (exit N).' from the verdict's policy exit; None when it carries none."""
    code = (env.get('policy') or {}).get('exit')
    if type(code) is not int:
        return None
    return 'The job does not stop (exit 0).' if code == 0 else 'The job stops (exit %d).' % code


def _express_review(env):
    if env.get('profile') in ('typescript-express-declared-model', 'typescript-nextjs-declared-model'):
        obligation = 'NEXTJS-AUTH-1' if env['profile'] == 'typescript-nextjs-declared-model' else 'EXPRESS-AUTH-1'
        return next((r for r in _rows(env) if r.get('id') == obligation
                     and r.get('word') == 'not_established' and r.get('act')), None)
    return None


def summary_steps(envelope, reading=None):
    """The steps in customer words, one action each, in order (issue #4580)."""
    rd = reading if reading is not None else pr_reading(envelope)
    env = envelope if isinstance(envelope, dict) else {}
    if rd['unread']:
        return [SUMMARY_STEP_READER_GAP]
    if all_vacuous(env):
        return [ALL_VACUOUS_STEP]
    if rd['no_reading'] is not None:
        review = _express_review(env)
        if review is not None:
            return [_esc_line(review['act'])]
        return [SUMMARY_STEP_NO_READING if env.get('a0') is not None else SUMMARY_STEP_NOT_DECIDED]
    steps = []
    if rd.get('assumed'):
        steps.append('Check the named assumptions for each conditional result below.')
    if any('conditional_grade' not in item for item in rd['broken']):
        steps.append(SUMMARY_STEP_BROKEN)
    if any('conditional_grade' in item for item in rd['broken']):
        steps.append('Review the disproof evidence below and confirm its assumptions before applying a fix.')
    if rd.get('stops'):
        steps.append(SUMMARY_STEP_STOPS)
        if rd.get('loose'):
            steps.append(SUMMARY_STEP_LOOSE)
    elif rd['deviations'] or rd['others']:
        steps.append(SUMMARY_STEP_FINDINGS)
    written = bool(requirement_rows(envelope))
    listed = [u for u in rd['unchecked']
              if u['requirement'] is not None or u.get('coverage') or not (written or u.get('quiet'))]
    if any(u.get('cls') == NOT_DECIDED for u in listed):
        steps.append(SUMMARY_STEP_UNDECIDED)
    if any(u.get('cls') != NOT_DECIDED for u in listed):
        steps.append(SUMMARY_STEP_UNCHECKED)
    return steps or [SUMMARY_STEP_NONE]


def readable_summary_markdown(*args, **kwargs):
    """serving 12498: the render with its own premise registry, so adapter-level premises are numbered P1, P2 ... once
    per summary and listed under its sections (`_with_premise`, `_premise_list`)."""
    token = _PREMISE_REG.set({})
    try:
        return _readable_summary_markdown_body(*args, **kwargs)
    finally:
        _PREMISE_REG.reset(token)


def _readable_summary_markdown_body(envelope):
    """The job summary's readable part (issue #4580): '## <summary_headline>', the job's exit in words,
    "What to do next" as numbered steps, then the comment's sections in words (`_pr_sections`)."""
    env = envelope if isinstance(envelope, dict) else {}
    rd = pr_reading(env)
    out = ['## %s' % _esc_line(summary_headline(env, rd)), '']
    job = _summary_job_words(env)
    if job is not None:
        out += [job, '']
    out += ['### %s' % SUMMARY_STEPS_HEAD, '']
    out += ['%d. %s' % (i, step) for i, step in enumerate(summary_steps(env, rd), 1)]
    out.append('')
    for notice in usage_notice_lines(env.get('usage')):  # keep the allowance/spent notice visible above the fold
        out += [_esc_line(notice), '']
    adapter = adapter_step(env)                   # #5269: the coverage request stays visible before the agents' fold
    if adapter is not None:
        out += [_esc_line(adapter_line(adapter)), '']
    out += kernel_premise_lines(env)
    out += config_default_premise_lines(env)
    out += django_token_action_lines(env)
    out += _pr_sections(env, rd)
    return '\n'.join(out) + '\n'


def bridge_premise_lines(envelope):
    """assure.adapter-bridge/v1: one line per premise a customer's adapter states (`readings.<machine>.bridge`), so a
    bridged reading is never shown without what it assumes: a heading, then "- <premise>" per statement, escaped and
    bounded; [] when no reading carries a bridge."""
    env = envelope if isinstance(envelope, dict) else {}
    readings = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    texts = []
    for r in readings.values():
        b = r.get('bridge') if isinstance(r, dict) else None
        for p in (b.get('premises') if isinstance(b, dict) and isinstance(b.get('premises'), list) else ()):
            if isinstance(p, dict) and isinstance(p.get('text'), str) and p['text'] and p['text'] not in texts:
                texts.append(p['text'])
    if not texts:
        return []
    return ['### Assuming your adapter (stated by you)', '',
            'This reading maps your app onto a served adapter through the bridge in `.assure/declaration.json`. '
            'Assure re-read that map against your code on this run; what it cannot read from the code is assumed:', ''] + \
        ['- %s' % _esc_line(_clip(t)) for t in texts[:MAX_ANNOTATIONS]] + ['']


def kernel_premise_lines(env):
    """Keep the grade, its evidence and the work to close it on the same obligation."""
    out = []
    records = {}
    read = _read_set(env)
    run = (env.get('readings') or {}).get('kernel_run') if isinstance(env.get('readings'), dict) else None
    if not isinstance(run, dict) or run.get('premise_floor') not in ('general', 'strict'):
        return []
    for row in _obligation_rows(env):
        grade = row.get('status')
        code = row.get('assumed_code') or []
        interpreter = row.get('assumed')
        if row.get('machine') not in read:
            continue
        if not (grade in ASSUMED_GRADES or (row.get(KERNEL_WORD) == TURNED_WORD and (code or interpreter))
                or (row.get(KERNEL_WORD) in ('holds', 'disproven') and row.get('premises'))):
            continue
        references = row.get('premises') or ()
        if (row.get('basis') == 'judgement' and grade == 'holds' and references and not (code or interpreter)
                and all(not (p.get('statement') or p.get('label')) and re.fullmatch(r'[0-9a-f]{64}', str(p.get('id')))
                        for p in references)):
            for p in references:
                records.setdefault(p['id'], []).append(esc(row.get('id')))
            continue
        out.append('- **%s** — %s' % (esc(row.get('id')), _esc_line(label(row[KERNEL_WORD]))))
        if grade in ASSUMED_DISPROVEN:
            words = witness_words(env, row) or row.get('reason')
            out.append('  - ' + (_esc_line(words) if words else 'The check supplied no counterexample details.'))
        if (env.get('profile') in ('typescript-express-declared-model', 'typescript-nextjs-declared-model') and
                grade in ('holds_on_assumed_code', 'disproven_on_assumed_code') and row.get('premise') and row.get('act')):
            out.append('  - ' + _esc_line(row['premise']))
            out.append('    - ' + _esc_line(row['act']))
        for premise in row.get('premises') or ():
            name = premise.get('premise_id') or premise.get('id')
            statement = premise.get('statement')
            if not (isinstance(statement, str) and statement.strip()):
                # STEP-WORDS-1: an entry with no statement (the pinned kernel writes none) shows its `label` where it
                # carries one: the kernel's own words on the premise's footing (claims.rs GENESIS_LABEL); S2-M2: an
                # empty or blank statement is none
                label_text = premise.get('label')
                statement = label_text if isinstance(label_text, str) and label_text.strip() else None
            if name:
                out.append('  - ' + _esc_line('%s — %s' % (name, statement) if statement else name))
        if isinstance(interpreter, dict):
            release = interpreter.get('text')
            out.append('  - ' + (_esc_line('Assumes Python %s.' % release) if release
                                  else 'The Python interpreter release could not be established.'))
            for source in interpreter.get('files') or ():
                constraint = source['set']
                if constraint is None:
                    constraint = 'unread'
                elif constraint == '':
                    constraint = 'allows every release'
                out.append('    - ' + _esc_line('%s — %s' % (source['path'], constraint)))
            for source in interpreter.get('not_looked_at') or ():
                out.append('    - ' + _esc_line('%s — %s' % (source['kind'], source['place'])))
            out.append('    - ' + INTERPRETER_CLOSER)
        for premise in code:
            places = ', '.join('%s:%s' % (place['path'], place['line']) for place in premise['places'])
            out.append('  - ' + _esc_line('%s — %s (%s)' % (premise['class'], premise['sentence'], places)))
            out.append('    - ' + _esc_line(premise['closer']))
    if records:
        out += ['Some results rely on judgement. Open their evidence in the proof tree for the limits.',
                '', '<details><summary>Assumption identifiers</summary>', '']
        out += ['- `%s` applies to %s' % (key, ', '.join(names)) for key, names in records.items()]
        out += ['', '</details>']
    return ['### Named assumptions', '', *out, ''] if out else []


def _conditional_counts(rows):
    counts = [(sum(r.get('status') == grade for r in rows), grade) for grade in ASSUMED_GRADES]
    return ', '.join('%s (%s)' % (_plural(count, 'rule', 'rules'), label(grade))
                     for count, grade in counts if count)


def django_token_action_lines(env):
    rules = [e.get('id') for e in env.get('not_established') or () if isinstance(e, dict)
             and e.get('reason_class') == 'missing_method' and e.get('action') == DJANGO_NON_SESSION_ACTION]
    if not rules:
        return []
    return ['### Django token coverage', '', '%s — %s' % (', '.join(esc(i) for i in rules),
                                                          DJANGO_NON_SESSION_ACTION), '']


def config_default_premise_lines(envelope):
    """Every source-derived env/default assumption, including on an unread machine.

    Native machine warnings live in readings.<machine>.warnings; older/native
    carriers may put them at the top or directly in readings.warnings. Keep all
    conditional clauses, without the generic warning-count or line truncation.
    These source facts do not assert that a runtime environment was observed.
    """
    env = envelope if isinstance(envelope, dict) else {}
    readings = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    groups = [env.get('warnings'), readings.get('warnings')]
    groups.extend(reading.get('warnings') for reading in readings.values() if isinstance(reading, dict))
    texts, seen = [], set()
    for entries in groups:
        for entry in entries if isinstance(entries, list) else ():
            if not _shown_warning(entry) or entry.get('kind') != 'config_default_premise':
                continue
            text = entry['text']
            if text not in seen:
                seen.add(text)
                texts.append(text)
    if not texts:
        return []
    return ['### Environment assumptions from source', ''] + ['- %s' % _esc_line(text) for text in texts] + ['']


def summary_markdown(envelope, now=None):
    """The job summary for a verdict (issue #4580): `readable_summary_markdown`, then the agents' full reading
    (`agent_summary_markdown`) in one <details> fold, its heading line kept as a bold first line inside it."""
    agent = agent_summary_markdown(envelope, now, include_adapter=False, footer=False)
    head, _, rest = agent.partition('\n')
    head = head[len('## '):] if head.startswith('## ') else head
    nd = '\n'.join(rules_not_decided_lines(envelope))         # each rule not decided, above the fold
    return (readable_summary_markdown(envelope) + ('\n' + nd if nd else '') + '\n' + SUMMARY_FOLD
            + '\n\n**%s**\n' % head + rest.rstrip('\n') + '\n\n</details>\n')


def agent_summary_markdown(envelope, now=None, *, include_adapter=True, footer=True):
    """The full reading for agents and for the fold (main's summary before issue #4580): the verdict line as its
    heading, the statuses, reason codes, obligation ids and the exit. The combined summary prints the coverage
    request above its fold, so only that caller omits its duplicate here. Issue #6423: a vacuous row (`vacuous_rows`)
    is never listed; the one `vacuous_footer` line follows the listing (`footer`; the combined summary says it above
    its fold instead)."""
    env = envelope
    precedence = list(env.get('vocabulary', {}).get('precedence') or sorted(env.get('counts', {})))
    counts = env.get('counts', {})
    policy = env.get('policy', {})
    fail_on = policy.get('fail_on') or []
    line = verdict_line(env)                      # serve-016: the one first line, then the not-established list
    out = ['## Assure: %s' % (_headline(env) if line is None else _esc_spans(line)), '']
    meaning = meaning_line(env)                   # DD-073 Addendum 2 (a): what the first line means, in plain words
    if line is not None and meaning:
        out += [_esc_spans(meaning), '']
    adapter = adapter_step(env) if include_adapter else None  # the combined summary already prints this above the fold
    if adapter is not None:
        out += [_esc_line(adapter_line(adapter)), '']
    # Source env assumptions have their own complete section, outside the generic five-warning cap.
    shown = [text for kind, text in warning_items(env) if kind != 'config_default_premise']
    if shown:
        out += [WARNING_LINE % _esc_line(t) for t in shown[:5]]
        if len(shown) > 5:
            out.append('- and %d more warnings' % (len(shown) - 5))
        out.append('')
    out += bridge_premise_lines(env)              # assure.adapter-bridge/v1: what a bridged reading assumes
    out += kernel_premise_lines(env)
    out += config_default_premise_lines(env)
    up_front = scope_notes_line(env)              # serve-012: a selected scope's bound sits under the headline
    if up_front is not None:
        out += ['Scope: %s' % esc(up_front), '']
    done = completion_line(env, now)              # coordination 2102 A25: three answers under the first line
    if line is not None and done is not None:
        out += [_esc_line(done), '']
    for notice in usage_notice_lines(env.get('usage')):     # serve-019: an allowance threshold crossed
        out += [_esc_line(notice), '']
    unsupported = set(((env.get('completion') or {}).get('unsupported') or {}).get('ids') or ())
    entries = [e for e in env.get('not_established') or () if isinstance(e, dict)] if line is not None else []
    undecided = [e for e in entries if e.get('reason_class') == NOT_DECIDED]     # UNREAD-SENTENCE-1: apart
    apart = (NOT_DECIDED,) + KERNEL_CLASSES                                       # STATUS-TRUTH-1, -2: apart too
    gaps = [e for e in entries if e.get('id') not in unsupported and e.get('reason_class') not in apart]
    if undecided:
        out += ['### %s: %d' % (NOT_DECIDED_HEADING, len(undecided)), '']
        out += not_established_lines(undecided[:MAX_ANNOTATIONS], env)
        if len(undecided) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(undecided) - MAX_ANNOTATIONS))
        out.append('')
    if env.get('colour') == 'green' and gaps:
        out += undecided_lines(gaps, env)          # issue #1193: by cause, largest first, then row by row
        out += not_established_lines(gaps[:MAX_ANNOTATIONS], env)
        if len(gaps) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(gaps) - MAX_ANNOTATIONS))
        out.append('')
    for heading, group in ((NOT_BUILT_HEADING, [e for e in entries if e.get('reason_class') in (NOT_BUILT, NOT_FOOTED)]),
                           (PART_UNREAD_HEADING, [e for e in entries if e.get('reason_class') == PART_UNREAD])):
        if not group:                              # STATUS-TRUTH-1: each apart, after the steps the customer can take
            continue
        out += ['### %s: %d' % (heading, len(group)), '']
        out += not_established_lines(group[:MAX_ANNOTATIONS], env)
        if len(group) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(group) - MAX_ANNOTATIONS))
        out.append('')
    reqs = requirement_rows(env) if line is not None else None
    if reqs:                                      # serve-019: one line per requirement, under the not-established list
        out += ['### %s' % _esc_line(requirements_words(env)[0].upper() + requirements_words(env)[1:]), '']
        lines, kept = _kept_with_limits([('- %s' % _esc_line(requirement_line(r, env)),
                                          _limit_lines(_limits_members(_basis_accounting_rows(env, r))) +
                                          _held_lines(_held_of(_basis_accounting_rows(env, r)))) for r in reqs],
                                        MAX_REQUIREMENT_LINES)
        out += lines
        if len(reqs) > kept:
            out.append('- and %d more' % (len(reqs) - kept))
        out.append('')
    limits = [e for e in entries if e.get('id') in unsupported]
    if limits:                                    # A25: the profile's own limits, apart from the customer's gaps
        out += ['### Unsupported by this profile version: %d' % len(limits), '']
        out += not_established_lines(limits[:MAX_ANNOTATIONS], env)
        if len(limits) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(limits) - MAX_ANNOTATIONS))
        if env.get('colour') == 'green':          # issue #5033: a representation limit's next step, with its reasons
            out += undecided_lines([e for e in limits if e.get('reason_class') == 'representation'], env)
        out.append('')
    if line is not None:                          # serve-077 (3817 point 4): the findings, yours first, on the first screen
        out += findings_lines(env)
    why = why_lines(env) if line is not None else []
    if why:                                       # DD-073 Addendum 2 (b): why each disproof or deviation matters
        out += ['### Why it matters', '']
        out += ['- %s' % _esc_line(w) for w in why[:MAX_ANNOTATIONS]]
        if len(why) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(why) - MAX_ANNOTATIONS))
        out.append('')
    out.append('Profile %s, check %s.' % (esc(env.get('profile')), esc(env.get('check_id'))))
    reason = policy.get('reason')
    code = esc(policy.get('exit'))
    machines = _machines(env)
    # serve-016: with the verdict line as the headline, the contract's words (section 5) lead the body instead
    lead_a0, lead_nv = ('No reading: input integrity. ', 'No verdicts: ') if line is not None else ('', '')
    if gate_stopped(env):
        out.append('')
        out.append('%sThe input integrity gate stopped the check, so no obligation was read: %s'
                   % (lead_a0, esc(env.get('a0'))))
        named_file = re.search(r'raw/[A-Za-z0-9_./-]{1,200}', str(env.get('a0')))   # R2-7: what the yellow line means
        if named_file:
            out.append('The file it names: %s.' % esc(named_file.group(0).rstrip('.')))
    elif env.get('a0') is not None:               # issue #7951: the gate left a machine read (PR #7375's sentence)
        out.append('')
        out.append('The input integrity gate refused every machine but %s: %s'
                   % (esc(', '.join(machines['read'])), esc(env.get('a0'))))
    elif env.get('outcome') != 'verdict':
        out.append('')
        out.append('%sNone of the readings is a verdict that checked something; a vacuous reading only says a domain '
                   'was empty. Read each status below for what was and was not checked.' % lead_nv)
    statuses = [s for s in fail_on if s != STRICT]
    if 'fails' in statuses and (set(ASSUMED_DISPROVEN) & _verdicts(env)):
        statuses.extend(grade for grade in ASSUMED_DISPROVEN if grade not in statuses)
    strict = (', or when an obligation marked security is not resolved, intent-bound ones included (strict)'
              if STRICT in fail_on else '')
    if statuses:                                  # R2-10 (b): the sentence names strict when it is set
        out.append('Policy: the job stops with exit 1 when any reading is %s%s.'
                   % (' or '.join(esc(label(s)) for s in statuses), strict))
    if not fail_on and reason == 'not_proven':    # REFUTATION-028-R6, R6-2: never, and the bias binds exit 1
        out.append('Policy: readings never stop the job. This run: exit %s, because a prove-class obligation is not '
                   'proven.' % code)
    elif reason == 'never' or not fail_on:
        out.append('Policy: readings never stop the job. This run: exit %s.' % code)
    elif reason == 'could_not_look' and decided_no_rule(env):
        out.append(NO_RULE_DECIDED_POLICY % code)
    elif reason == 'could_not_look':              # serve-016: the three new reasons
        out.append('Could not look: nothing could be read, so the job stops with exit %s.' % code)
    elif reason == PLATFORM_OWNED:                # serve-077 (3817 point 1): someone else's disproof, excluded
        out.append('This run: exit %s. Every disproof your fail-on names is platform-owned (its findings are all '
                   'platform or extension), so it is excluded from the exit; it stays red above, and the platform '
                   'is named below as the owner.' % code)
    elif reason == 'disproven' and policy.get('exit') == 0:     # REFUTATION-028 F1: red, exit as fail-on chose
        out.append('This run: exit %s. Something is disproven, and your fail-on leaves its status out, so the job does '
                   'not stop.' % code)
    elif reason == 'disproven':
        kind = (lead_finding(env) or ('disproven', None, None))[0]
        out.append({'disproven': 'This run: exit %s, because a reading has a status the policy fails on.',
                    'not_proven': 'This run: exit %s, because a prove-class obligation is not proven.',
                    'strict': 'This run: exit %s, because an obligation marked security is not resolved and strict is '
                              'set.',
                    'chosen': 'This run: exit %s, because a reading has a status you chose to stop on.'}[kind] % code)
    elif reason == 'not_proven':                  # R2-10 (a)
        out.append('This run: exit %s, because a prove-class obligation is not proven.' % code)
    elif reason == 'unresolved_strict':
        out.append('This run: exit %s, because an obligation marked security is not resolved and strict is set.' % code)
    elif reason == 'stopped_by_choice':           # REFUTATION-028 F2; R2-2: never asserts that nothing is disproven
        out.append('This run: exit %s. The job stopped on a status you named in fail-on; the colour above says whether '
                   'anything is disproven.' % code)
    elif reason == 'nothing_disproven':
        out.append('This run: exit %s. Within these bounds, nothing disproven.' % code)
        if (machines is not None and machines['refused']) or (_scope(env) or {}).get('refused'):
            out.append('What could not be read is listed below; it bounds the result and does not stop the job.')
    elif reason == 'input_integrity':
        out.append('No reading: the input integrity gate stopped the check, so the job stops with exit %s.' % code)
    elif reason == 'no_verdict':
        out.append('No verdicts: nothing was checked, so the job stops with exit %s.' % code)
    elif reason == 'policy_failed':
        out.append('This run: exit %s, because a reading has a status the policy fails on.' % code)
    elif reason == 'machines_refused':
        out.append('Some machines could not be read, so the job stops with exit %s: the readings cover only the '
                   'machines that were read. Set allow-partial to accept a partial read.' % code)
    elif reason == 'scope_refused':
        sc = _scope(env) or {}
        out.append('Some selected %s were not %s, so the job stops with exit %s: the readings cover only what was '
                   '%s. Set allow-partial to accept a partial read.'
                   % (esc(sc.get('label') or 'units'), esc(sc.get('verb') or 'observed'), code,
                      esc(sc.get('verb') or 'observed')))
    elif policy.get('allow_partial') is True and ((machines is not None and machines['refused'])
                                                  or (_scope(env) or {}).get('refused')):
        out.append('This run: exit %s. allow-partial is set, so the machines that could not be read do not stop the '
                   'job.' % code)
    else:
        out.append('This run: exit %s.' % code)
    out += ['', '| Status | Count |', '| --- | --- |']
    shown_turned = [r for r in env.get('rows') or [] if turned(r) and r.get('id') is not None]
    for s in precedence:
        out.append('| %s | %d |' % (esc(label(s)), int(counts.get(s, 0))
                                     - len([r for r in shown_turned if r.get('status') == s])))
    if shown_turned:
        out.append('| %s | %d |' % (esc(TURNED_WORDS), len(shown_turned)))
    refused_line = machines_refused_line(env)            # serve-071: the table counts the obligation rows only
    if refused_line:
        out += ['', refused_line]
    refusal_rows = machine_refusal_rows(env)
    rows = [r for r in env.get('rows') or [] if not any(r is x for x in refusal_rows)]
    kept = [r for r in rows if kept_on_refused(env, r)] if line is not None else []
    if kept:                                      # R3-1 (ii): the raw counts stand; the kept rows are coverage
        out += ['', 'Readings the checker kept on refused machines and read as not observed: %d.' % len(kept)]
        rows = [r for r in rows if not any(r is k for k in kept)]
    footed = vacuous_rows(env)                    # issue #6423: said once, on the footer line under the listing
    rows = [r for r in rows if not any(r is v for v in footed)]
    managed = provider_managed(env)                      # supabase-profile-001: listed apart, never by status
    managed_keys = {(e['machine'], e['id']) for e in managed}
    rows = [r for r in rows if (r.get('machine'), r.get('id')) not in managed_keys]
    for s in dict.fromkeys(list(precedence) + [TURNED_WORD]):
        group = [r for r in rows if (TURNED_WORD if turned(r) else r.get('status')) == s]
        if not group:
            continue
        out += ['', '### %s' % esc(label(s)), '']
        for r in group:
            where = esc(r.get('machine')) + (' ' + esc(r.get('id')) if r.get('id') is not None else '')
            line = '- %s: %s' % (where, esc(TURNED_WORDS if turned(r) else r.get('status_text')))
            if basis_clause(r):
                line += BASIS_JOIN + esc(basis_clause(r))
            extra = _row_extra(env, r)
            if extra:
                line += ' (%s)' % extra
            out.append(line)
            if s in POSITIVE:
                out += _limit_lines(_limits_members([r])) + _held_lines(_held_of([r]))
            named = objects_text(env, r) if s == 'deviates' else None
            if named:                                     # issue #2176: one entry per object, its roles as a list
                out.append('  - %s' % esc(named))
    vacuous = vacuous_footer(env) if footer else None
    if vacuous is not None:
        out += ['', vacuous]
    if machines is not None and machines.get('source') == 'inferred' and not machines['refused']:
        out += ['', 'The checker did not report which machines it refused; which machines were read is inferred from the '
                'readings.']
    if managed:
        out += ['', '### Provider-managed', '']
        for e in managed[:MAX_ANNOTATIONS]:
            out.append('- %s %s: %s (reading: %s)' % (esc(e['machine']), esc(e['id']), esc(e['text']),
                                                      esc(label(e.get('status')))))
    limits = scope_limits(env) if line is not None else []
    limited = scope_limited_machines(env) if line is not None else set()
    if limits:                                    # serve-077 (3817 point 3): each permanent limit said once
        out += ['', '### Out of scope', '']
        for e in limits[:MAX_ANNOTATIONS]:
            out.append('- %s %s' % (esc(e['text']), esc(e['action'])))
    refused_here = [r for r in machines['refused'] if not (isinstance(r, dict) and r.get('machine') in limited)] \
        if machines is not None else []
    if refused_here:
        out += ['', '### Machines not read', '']
        if machines.get('source') == 'inferred':
            out += ['The checker did not report which machines it refused; this list is inferred from the readings.', '']
        for r in refused_here:
            r = r if isinstance(r, dict) else {}
            out.append('- %s: %s' % (esc(r.get('machine')), _refusal_md(env, r.get('reason')) or _reason(r.get('reason'))))
            for row in refusal_rows:                  # serve-071: its own status and what admits it
                if row.get('machine') == r.get('machine'):
                    out.append('  - %s' % needs_words(row))
            for k in kept:                            # R3-1 (ii): under its refused machine, never under its status
                if k.get('machine') == r.get('machine'):
                    out.append('- %s refused — %s %s' % (esc(k.get('machine')), esc(k.get('id')), KEPT_WORDS))
    sc = _scope(env)
    if sc is not None and sc['refused']:
        out += ['', '### %s not %s' % (esc(str(sc.get('label') or 'units').capitalize()),
                                       esc(sc.get('verb') or 'observed')), '']
        for r in sc['refused'][:MAX_ANNOTATIONS]:
            r = r if isinstance(r, dict) else {}
            out.append('- %s: %s' % (esc(r.get('id')), esc(r.get('reason'))))
        if len(sc['refused']) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(sc['refused']) - MAX_ANNOTATIONS))
    withheld = env.get('not_observed_lines')
    if isinstance(withheld, list) and withheld:
        out += ['', '### Not observed: lines the collector withheld', '',
                'The collector withheld these rules or settings whole; the check read each one as not observed.', '']
        for item in withheld[:MAX_ANNOTATIONS]:
            out.append('- %s' % esc(_withheld_line(item)))
        if len(withheld) > MAX_ANNOTATIONS:
            out.append('- and %d more' % (len(withheld) - MAX_ANNOTATIONS))
    notes = env.get('scope_notes') or []
    if notes:
        out += ['', '### Scope', '']
        out += ['- %s' % esc(n) for n in notes]
    covered = coverage_line(env) if line is not None or env.get('requirements') else None
    if covered is not None:                       # issue #4230: last, so the first screen keeps its order
        out += ['', esc(covered, COVERAGE_CAP)]
    return '\n'.join(out) + '\n'


_CONTROL_BUT_NEWLINES = re.compile(r'[\x00-\x09\x0b\x0c\x0e-\x1f\x7f-\x9f]')


def _cmd_data(value, cap=CAP):
    s = '' if value is None else str(value)
    s = s if cap is None or len(s) <= cap else s[:cap - 1] + '…'
    s = _CONTROL_BUT_NEWLINES.sub(' ', s)
    return s.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')


def _cmd_prop(value):
    return _cmd_data(value).replace(':', '%3A').replace(',', '%2C')


def _cmd_where(path, line):
    """'file=<path>,line=<n>,' for an annotation on a repository line (issue #3174), '' when either part does not
    validate (`REPO_PATH_RE`, a positive line)."""
    if REPO_PATH_RE.fullmatch(str(path)) is None or not re.fullmatch(r'[1-9][0-9]{0,6}', str(line)):
        return ''
    return 'file=%s,line=%s,' % (_cmd_prop(path), line)


def _warning_entries(envelope):
    """(kind, text, (path, line) or None) of each entry `warning_items` lists, in the same order (the same
    `_shown_warning` filter: issue #3269, a standing flag's `declared_ignored` entry is never annotated)."""
    w = envelope.get('warnings') if isinstance(envelope, dict) else None
    return [(w_.get('kind'), warning_text(w_), warning_locator(w_)) for w_ in w
            if _shown_warning(w_)] if isinstance(w, list) else []      # main #3269: the standing flags stay unshown


def scope_notes_line(envelope):
    """serve-012: the row's scope notes as one line for an envelope whose scope unit is not a machine (it carries
    `scope_observed`), else None. That bound (for the HTTP row: freshness, replay, intent-only coverage) is shown under
    the headline, as the first annotation and in the Action's log, not only at the summary's end. A machine-scoped
    envelope (both PostgreSQL rows) renders as before."""
    notes = envelope.get('scope_notes') if isinstance(envelope, dict) else None
    if _scope(envelope) is None or not isinstance(notes, list) or not notes:
        return None
    return ' '.join(str(n) for n in notes)


def annotations(envelope):
    """`::error` for fails and `::warning` for deviates, fails first, at most fifty; first, for a selected scope, one
    `::notice` with its scope notes (`scope_notes_line`). serve-016: before them, the verdict line as the one first
    notice; under the strict preset, after them, one `::notice` per not-established obligation, at most fifty in all (STEP-ROOM-2: past fifty, forty-nine and one that says how many more there are and that the verdict file lists them all)."""
    rows = envelope.get('rows') or []
    if envelope.get('colour') in COLOURS:         # R2-1: a row the checker kept on a refused machine is coverage
        read = _read_set(envelope)
        rows = [r for r in rows if r.get('machine') in read]
    picked = [('error', r) for r in rows if r.get('status') in ('fails',) + ASSUMED_DISPROVEN and not turned(r)]
    picked += [('warning', r) for r in rows if r.get('status') == 'deviates' and not turned(r)]
    lines = []
    first = verdict_line(envelope)
    if first is not None:
        # issue #3174: a check that could not read a named line puts its line on that code line
        unread = _pr_unread(envelope) if envelope.get('a0') is None and envelope.get('outcome') != 'verdict' else []
        at = _cmd_where(*unread[0][1].rsplit(':', 1)) if unread else ''
        lines.append('::notice %stitle=Assure::%s' % (at, _cmd_data(first, cap=None)))
    notes = scope_notes_line(envelope)
    if notes is not None:
        lines.append('::notice title=%s::%s' % (_cmd_prop('Assure scope'), _cmd_data(notes)))
    for kind, text, loc in _warning_entries(envelope)[:MAX_ANNOTATIONS]:   # serve-041 / serve-048: titled by kind
        lines.append('::warning %stitle=%s::%s' % (_cmd_where(*loc) if loc else '', _cmd_prop(WARNING_TITLES.get(
            kind, 'Assure') if isinstance(kind, str) else 'Assure'), _cmd_data(text)))   # #3174: on its code line
    for level, r in picked[:MAX_ANNOTATIONS]:
        where = '%s %s' % (r.get('machine'), r.get('id')) if r.get('id') is not None else str(r.get('machine'))
        title = 'Assure %s %s' % (label(r.get('status')), where)
        text = str(r.get('status_text') or '')
        clause = basis_clause(r)
        msg = BASIS_JOIN + clause if clause else ''
        # issue #492: as in _row_extra, a reason taken from the witness defers to the fuller witness line
        witness = witness_text(envelope, r) if r.get('status') in ('fails',) + ASSUMED_DISPROVEN and (
            not _extra_reason(r) or r.get('reason') == witness_words(envelope, r)) else None
        part = None
        if witness:
            part = str(witness)
        elif _extra_reason(r) and reason_code(envelope.get('readings'), r) is None:     # STEP-WORDS-1
            gloss = bound_gloss(r.get('reason'))
            part = '%s%s' % (r.get('reason'), '; %s' % gloss if gloss else '')
        named = objects_text(envelope, r) if r.get('status') == 'deviates' else None
        tail = ' — %s' % named if named else ''     # issue #2176: the annotation names the objects too
        if part is not None:
            room = CAP - len(text) - len(msg) - len(' ()') - len(tail)
            if clause and len(part) > room:
                part = '…' + part[len(part) - room + 1:] if room > 1 else '…'
            msg += ' (%s)' % part
        if clause and len(text) + len(msg) + len(tail) > CAP:
            cut = CAP - len(text) - len(msg)
            tail = tail[:cut - 1] + '…' if cut > 1 else '…' if tail else ''
        keep = CAP - len(msg) - len(tail)
        if clause and len(text) > keep > 1:
            text = text[:keep - 1] + '…'
        msg = text + msg + tail
        at = ''
        if r.get('status') in ASSUMED_DISPROVEN:
            loc = next((loc for loc in _pr_locators(envelope, None, r) if _PR_LOCATOR.fullmatch(loc)), None)
            at = _cmd_where(*loc.rsplit(':', 1)) if loc else ''
            if loc and loc not in msg:            # Include both the route and its source place even when the first witness has no locator.
                msg += ' (' + loc + ')'
        lines.append('::%s %stitle=%s::%s' % (level, at, _cmd_prop(title), _cmd_data(msg)))
    if first is not None:                         # serve-019: each requirement that does not hold, in the same words
        for r in [r for r in requirement_rows(envelope) or () if r.get('state') != 'holds'][:MAX_ANNOTATIONS]:   # issue #5032: `requirement_line` bounds each part, so the line is never clipped whole (as in the summary)
            lines.append('::%s title=%s::%s' % ('error' if r.get('state') == 'disproven' else 'notice',
                                                _cmd_prop('Assure requirement %s' % _clip(r.get('id'))),
                                                _cmd_data(requirement_line(r, envelope), cap=None)))
    if first is not None and STRICT in ((envelope.get('policy') or {}).get('fail_on') or ()):
        ne = [e for e in envelope.get('not_established') or () if isinstance(e, dict)]   # STEP-ROOM-2: fifty notices in all
        for e in ne[:MAX_ANNOTATIONS - 1 if len(ne) > MAX_ANNOTATIONS else MAX_ANNOTATIONS]:
            lines.append('::notice title=%s::%s' % (_cmd_prop('Assure not established %s' % e.get('id')), _cmd_data(not_established_annotation(e, envelope), cap=None)))
        lines += ['::notice title=%s::%s' % (_cmd_prop('Assure not established (more)'), _cmd_data('%d more rows are not established and have no notice '
                  'of their own: these notices show %d of %d. The verdict file lists all %d.' % (len(ne) - MAX_ANNOTATIONS + 1, MAX_ANNOTATIONS - 1, len(ne), len(ne))))] if len(ne) > MAX_ANNOTATIONS else []
    return lines


def _withheld_line(item):
    """'not observed: raw/pg_hba.conf line 4 (<the reason in plain words>[; setting <name>])' for one item."""
    item = item if isinstance(item, dict) else {}
    setting = item.get('setting')
    return 'not observed: %s line %s (%s%s)' % (item.get('file'), item.get('line'), item.get('text') or 'a withheld line',
                                               '; setting %s' % setting if setting else '')


def _malformation_line(m):
    if not isinstance(m, dict) or not isinstance(m.get('kind'), str):
        return None
    where = []
    if m.get('file'):
        where.append(str(m['file']))
    if m.get('line') is not None:
        where.append('line %s' % m['line'])
    if m.get('field'):
        where.append('field %s' % m['field'])
    return 'What was malformed: %s%s. Expected: %s.' % (m['kind'].replace('_', ' '),
                                                       (' (%s)' % ', '.join(where)) if where else '', m.get('expected'))


NOT_SENT = 'No check was sent.'
NO_ID_BACK = 'No check id came back from the API.'
API_REFUSED = 'The API refused the request before a check started; the collected files were sent and not kept.'
PROFILES_REFUSED = ('The API refused the request for the profile list before anything was collected; nothing from '
                    'your system was sent.')
POLL_REFUSED = 'The check was sent; the API refused the poll for its result.'
# issue #1263: the GitHub OIDC sign-in (`POST /v1/auth/oidc`) comes before the profile list and any collection
SIGN_IN_REFUSED = ('The API refused the GitHub sign-in before anything was collected; nothing from your system was '
                   'sent.')
# #4907: the size pre-check (`GET /v1/profiles?request_bytes=`) refused the upload by its byte count alone
PRECHECK_REFUSED = 'The API refused the request by its size before it was sent; nothing from your system was sent.'
ANSWERED = ('sign_in', 'profiles', 'precheck', 'check', 'poll')   # the request the API answered, as the client records it


def check_line(failure_envelope):
    """The last line of a failure page, from the request the API answered (`detail.answered`, set by the client):
    - 'sign_in' (`POST /v1/auth/oidc`, before anything was collected; issue #1263): SIGN_IN_REFUSED;
    - 'profiles' (`GET /v1/profiles`, before anything was collected): PROFILES_REFUSED;
    - 'precheck' (the size pre-check, #4907: the byte count alone was sent): PRECHECK_REFUSED;
    - the server's check id came back (`detail.check_id` equals `check_id`): 'Check <id>.';
    - 'poll' (`GET /v1/checks/{id}` refused without the id): 'Check <id>. ' + POLL_REFUSED, the id from the 202
      (`detail.sent_check_id`), or POLL_REFUSED alone when it is not known;
    - 'check' (`POST /v1/checks`, the upload left the runner): API_REFUSED;
    - a delivery failure, or an `answered` mark this renderer does not know: NO_ID_BACK (the request may have left
      the runner);
    - no mark, a refusal in the runner before anything was sent: NOT_SENT."""
    f = failure_envelope
    cid = f.get('check_id')
    detail = f.get('detail') if isinstance(f.get('detail'), dict) else {}
    answered = detail.get('answered')
    typed = f.get('outcome') not in ('api_unreachable', 'api_error')
    if answered == 'sign_in' and typed:
        return SIGN_IN_REFUSED
    if answered == 'profiles' and typed:
        return PROFILES_REFUSED
    if answered == 'precheck' and typed:
        return PRECHECK_REFUSED
    if isinstance(cid, str) and cid and detail.get('check_id') == cid:
        return 'Check %s.' % esc(cid)
    if answered == 'poll' and typed:
        sent = detail.get('sent_check_id')
        if isinstance(sent, str) and re.fullmatch(r'[0-9a-f]{32}', sent) and sent == cid:
            return 'Check %s. %s' % (sent, POLL_REFUSED)
        return POLL_REFUSED
    if answered == 'check' and typed:
        return API_REFUSED
    if not typed or 'answered' in detail:
        return NO_ID_BACK
    return NOT_SENT


NO_RAW_STEP = ('Point artefacts in the workflow step at the directory that holds raw/ (a path relative to the workspace, '
               'or absolute), then run again.')
MANIFEST_PROFILE = 'http-observed-baseline'


def _layout_step(detail):
    """Issue #274: the no-raw/ step naming the profile's expected layout, from the Action's `detail` (`profile`, `layout`
    = the listing's required raw/ paths, `manifest` = manifest.json sits where raw/ was looked for). None without them."""
    profile, layout = detail.get('profile'), detail.get('layout')
    if not isinstance(profile, str) or not isinstance(layout, list) or not all(isinstance(p, str) for p in layout):
        return None
    files = ', '.join(layout) if layout else 'the files the profile lists'
    if detail.get('manifest') is True:
        # Refutation of PR #358 F1: `esc` clips the summary's What-to-do value at CAP, so the sentence stays under it
        # for every served listing (test_issue_274_accept checks each); the second half names the other input, not the
        # same profile twice, when the profile is already http-observed-baseline (a scope-binding file was given).
        other = 'With a scope-binding file' if profile == MANIFEST_PROFILE else 'For profile %s' % profile
        return ('manifest.json without raw/ is an endpoint manifest: it needs profile: %s with scope-binding empty. '
                '%s, point artefacts at the directory that holds raw/ with %s, then run again.'
                % (MANIFEST_PROFILE, other, files))
    return ('Point artefacts in the workflow step at the directory that holds raw/ (a path relative to the workspace, '
            'or absolute); profile %s expects %s under it. Then run again.' % (profile, files))


# Refutation-010 F1: a bad_input whose cause is a workflow input, not a file, gets a next step naming the input instead
# of the files sentence. Matched on the fixed reason text the Action writes; the step is fixed text (issue #274: the
# no-raw/ step names the profile's layout when the Action's detail carries it).
_CREDENTIAL_STEP = ('Set the repository secret ASSURE_API_KEY (gh secret set ASSURE_API_KEY, the value pasted at the '
                    'prompt) and pass it to the Assure step as api-key, or add id-token: write to the job\'s permissions; '
                    'then run again.')
_INPUT_STEPS = (
    (re.compile(r'fail-on '), 'Set fail-on in the workflow step to a comma list of statuses (for example '
                              'fails,deviates) or to never, then run again.'),
    (re.compile(r'allow-partial '), 'Set allow-partial in the workflow step to true or false, then run again.'),
    (re.compile(r'no raw/ directory under the artefacts path|the raw directory is a link or not a directory'),
     NO_RAW_STEP),
    (re.compile(r'(?:mode|output|api-url|api-key|data-dir|config-dirs|collection-role|collection-privileges'
                r'|connection)\b|set exactly one of connection and artefacts|the user in the connection'
                r'|local mode is not available'),
     'Fix the workflow step input the reason names, then run again.'),
    # assure-on-itself-001: no api-key and no id-token permission (action/entry.py oidc_sign_in), the first run of a
    # repository whose key secret is not set yet
    (re.compile(r"Assure needs this workflow's GitHub identity or an api-key"), _CREDENTIAL_STEP),
)


def _input_step(failure_envelope):
    """The _INPUT_STEPS text of a bad_input caused by a workflow input (the Action's own, not the server's), or None."""
    f = failure_envelope
    detail = f.get('detail') if isinstance(f.get('detail'), dict) else {}
    if f.get('outcome') == 'bad_input' and 'answered' not in detail:
        reason = str(f.get('reason') or '')
        for pattern, text in _INPUT_STEPS:
            if pattern.match(reason):
                return text
    return None


#: #4597: the adapter bridge's next step (serve/outcomes.py `bridge_action`) names two commands, the declaration and the
#: contract link, so its line is bounded here rather than at CAP, which would cut the link off.
BRIDGE_STEP_CAP = 600


def step_cap(failure_envelope, *, explicit=False, text=None):
    """Keep actual identity advice complete; retain all legacy explicit/implicit caps otherwise."""
    detail = failure_envelope.get('detail') if isinstance(failure_envelope.get('detail'), dict) else {}
    identity = identity_required_step(detail) if failure_envelope.get('outcome') == 'profile_refused' else None
    if identity is not None:
        # Required rows are already bounded by the server/client. The path is an
        # already-accepted caller file, with no invented presentation length limit.
        return max(CAP, len(text if isinstance(text, str) else identity))
    if explicit:
        return CAP
    doc = detail.get('adapter_bridge')
    return BRIDGE_STEP_CAP if isinstance(doc, str) and BRIDGE_DOC_RE.fullmatch(doc) else CAP


def _manual_tier_step(failure, text):
    """An absent or legacy manual tier step from an older API or Action."""
    return failure.get('outcome') == 'tier_required' and (
        not text or isinstance(text, str) and 'ask symbolia' in text.casefold())


def next_step(failure_envelope):
    """The input's own step for workflow bad_input; otherwise the action, with legacy tier steps using checkout."""
    f = failure_envelope
    text = _input_step(f)
    if text is None:
        action = f.get('action')
        return OUTCOMES['tier_required']['action'] if _manual_tier_step(f, action) else action
    detail = f.get('detail') if isinstance(f.get('detail'), dict) else {}
    return (_layout_step(detail) or text) if text is NO_RAW_STEP else text


# SELFHOSTED-001: a fixed next step for the connection errors a first run meets. Matched on the error text psql gives;
# the hint itself is fixed text and never repeats a name from the reason.
_HINTS = (
    ('collector_cannot_connect', re.compile(r'permission denied for database'),
     'Grant the collection role CONNECT on the database: GRANT CONNECT ON DATABASE <your database> TO <the collection '
     'role>; (quick start section 2).'),
    ('collector_cannot_connect', re.compile(r'no pg_hba\.conf entry'),
     'Add a pg_hba.conf rule for the collection role from the runner\'s address, then reload the server (quick start '
     'section 2).'),
    ('collector_cannot_connect', re.compile(r'root certificate file|certificate verify failed'),
     'sslmode=verify-full needs a server certificate the runner trusts: give it with sslrootcert=, or use '
     'sslmode=require (quick start section 3).'),
)


def hint_line(failure_envelope):
    """'Next step: ...' for a failure whose reason matches a known first-run error, or None."""
    f = failure_envelope
    reason = str(f.get('reason') or '')
    for outcome, pattern, text in _HINTS:
        if f.get('outcome') == outcome and pattern.search(reason):
            return 'Next step: %s' % text
    return None


# Issue #4732 (part 4 of #4580): the job summary's failure section says its outcome in one plain sentence, not
# 'Outcome: <raw code>.'; the code stays in the failure file and in the Action's `::error title=Assure <outcome>`. One
# entry per outcome in serve/outcomes.py less the two not yet active (tests/serving/test_issue_4732_accept.py).
OUTCOME_WORDS = MappingProxyType({
    'bad_input': 'Assure did not run this check: something it was given is not one it accepts, or is malformed.',
    'oversize_input': 'Assure did not run this check: the request holds more or larger files than the published limits '
                      'allow.',
    'unknown_profile': 'Assure did not run this check: the profile named is not one it serves.',
    'unauthenticated': 'Assure did not run this check: the request carried no valid API key.',
    'key_expired': 'Assure did not run this check: the API key has expired.',
    'rotate_too_early': 'Assure did not rotate the key: its rotation window has not opened yet.',
    'rate_limited': 'Assure did not run this check: this account sent more requests than its rate allows just now.',
    'credit_exhausted': "Assure did not run this check: this account's free credit is spent. "
                        f"Buy credit at {_outcomes.BUY_CREDIT_URL}.",
    'credit_short': 'Assure needs more prepaid credit on this account to admit the request.',
    'accounting_pending': 'Assure is waiting for the account ledger to reconcile this request.',
    'engine_digest_mismatch': 'Assure did not run this check: the engine files differ from their pinned release.',
    'collector_cannot_connect': 'Assure did not run this check: the collector could not connect to the database.',
    'collector_refused': 'Assure did not run this check: the collector refused something in the input it cannot read.',
    'profile_not_servable': 'Assure did not run this check: the profile is not qualified to serve yet.',
    'profile_on_earlier_release': 'Assure did not run this check: this release does not read this profile, or does not read it on the stack declared, and an earlier release does.',
    'profile_not_read_yet': 'Assure did not run this check: no release of Assure reads this profile yet, or none reads it on the stack declared.',
    'profile_refused': 'Assure gave no reading: the checker refused the collection or the declaration it was sent.',
    'input_too_large': 'Assure gave no reading: the application as sent is larger than this release reads.',
    # issue #5138: the checker, the server (a stored verdict that does not read, a restart) or the Action's own step
    'checker_error': 'Assure gave no reading: a part of Assure failed in a way it should not.',
    # issue #5138: the check's own limit, the Action's collector or its wait for the check, or a job lease
    'checker_timeout': 'Assure gave no reading: a time limit was reached.',
    'checker_cpu_limit': 'Assure gave no reading: the check ran past its CPU time limit.',
    'checker_memory_limit': ('Assure gave no reading: the check reached its memory bound or its working files\' size '
                             'bound.'),
    # issue #5138: a full queue, the usage ledger, an Idempotency-Key in flight, a plan change or GitHub's keys
    'server_busy': 'Assure did not run this check: the server could not take this request just now.',
    'not_found': 'Assure did not find what the request asked for.',
    'server_fault': 'Assure gave no reading: the server could not serve a record it keeps.',
    'tier_excludes': "Assure did not run this check: this account's tier does not include the report.",
    'allowance_exhausted': "Assure did not run this check: this account's allowance is spent.",
    'overage_ceiling': "Assure did not run this check: this month's spending would go over this account's limit.",
    'daily_report_cap': 'Assure did not run this check: this account has had its reports for the day.',
    'job_ceiling': "Assure did not run this check: its quote is above this account's job ceiling.",
    'tier_required': "Assure did not run this check: paid formalisation is not part of this account's plan.",
    'billing_unavailable': "Assure did not change this account's tier: billing is not available on this server just "
                           'now.',
    # ACC-1: the account routes of a GitHub sign-in session (serve/accounts.py), which the Action never calls
    'forbidden': 'Assure did not change this account: the GitHub user signed in may not do what was asked.',
    'not_configured': 'Assure did not sign in with GitHub: GitHub sign-in is not configured on this server.',
    'api_unreachable': 'Assure did not run this check: the runner could not reach the API.',
    'api_error': 'Assure did not run this check: the API answered in a way the Action does not accept.',
})
# REFUTATION-r1 HIGH-1: a bad_input whose cause is a workflow step input (_input_step, as next_step reads it) says so,
# never the files sentence; keyed by the _INPUT_STEPS text, an input step not keyed here reads as _INPUT_WORD.
_INPUT_WORDS = {
    NO_RAW_STEP: 'Assure did not run this check: the artefacts path holds no raw/ directory it can read.',
    _CREDENTIAL_STEP: 'Assure did not run this check: the step has no api-key and no GitHub identity to sign in with.',
}
_INPUT_WORD = 'Assure did not run this check: a workflow step input is not one it accepts.'
# Round 2: most bad_input sites name no file (a method, a query string, a header, the feedback body, the Action's own
# flags), so the table's bad_input sentence names none; the files sentence is kept for a detail that names the file
# (`malformation.file`, the server's; `path`, the Action's withhold).
_FILE_WORD = 'Assure did not run this check: a file in the request is not one the profile accepts, or is malformed.'
_OUTCOME_CODE = re.compile(r'[a-z][a-z0-9_]*')


def outcome_words(outcome):
    """The plain sentence for `outcome` (OUTCOME_WORDS); for one outside the table, 'Assure did not run this check.'
    with the code in a code span (escaped plain when it is not code-shaped; left out when there is none)."""
    if isinstance(outcome, str) and outcome in OUTCOME_WORDS:
        return OUTCOME_WORDS[outcome]
    if outcome is None or outcome == '':
        return 'Assure did not run this check.'
    code = '`%s`' % _clip(outcome) if isinstance(outcome, str) and _OUTCOME_CODE.fullmatch(outcome) else esc(outcome)
    return 'Assure did not run this check. Outcome code: %s.' % code


def _names_a_file(detail):
    """True when a failure's detail names the file it is about: `path`, or `malformation.file`, a non-empty string."""
    if not isinstance(detail, dict):
        return False
    m = detail.get('malformation')
    return any(isinstance(v, str) and v for v in (detail.get('path'), m.get('file') if isinstance(m, dict) else None))


def _outcome_line(failure_envelope):
    """outcome_words, but the input's own sentence for a bad_input caused by a workflow input, and the files sentence
    for a bad_input whose detail names its file."""
    f = failure_envelope
    step = _input_step(f)
    if step is not None:
        return _INPUT_WORDS.get(step, _INPUT_WORD)
    if f.get('outcome') == 'bad_input' and _names_a_file(f.get('detail')):
        return _FILE_WORD
    rule = f.get('detail').get('rule') if isinstance(f.get('detail'), dict) else None
    if f.get('outcome') in UNBOUND and rule in UNBOUND[f['outcome']]['rules']:
        return UNBOUND[f['outcome']]['rules'][rule]['line']
    if (f.get('outcome'), rule) in RULE_LINES:           # NO-OFF-ARM-2: the core gate's line
        return RULE_LINES[(f.get('outcome'), rule)]
    return outcome_words(f.get('outcome'))


def failure_markdown(failure_envelope, reason=True):
    """The job summary's failure section. `reason` False (issue #3118: the Action shows its own plain next step above
    it) leaves out the reason, its 'What to do', the hint, the malformation and the fault lines; the failure file keeps
    them. Issue #4577: a failure that carries `upgrade` (a free account's refusal on its spent once-only balance, or a
    gifted plan's keyed refusal in its last 30 days, `gift_upgrade_for`) prints its line (`upgrade_markdown`: the
    notice, then Premium's price and the payment link, or the gift's renewal link) under the outcome, with or without
    `reason`."""
    f = failure_envelope
    hint = hint_line(f) if reason else None
    malformation = _malformation_line(f['detail'].get('malformation')) \
        if reason and isinstance(f.get('detail'), dict) else None
    upgrade = upgrade_markdown(f).rstrip('\n')
    return '\n'.join(['## Assure: no reading', '',
                      _outcome_line(f), ''] +
                     ([upgrade, ''] if upgrade else []) +
                     (['Reason: %s' % esc(f.get('reason')), '',
                       'What to do: %s' % esc(next_step(f), step_cap(f, text=next_step(f))), ''] if reason else []) +
                     ([esc(hint), ''] if hint else []) +
                     ([esc(malformation), ''] if malformation else []) +
                     (_fault_lines(f.get('detail')) if reason or identity_required_step(
                         f.get('detail') if isinstance(f.get('detail'), dict) else {}) is not None else []) +
                     ([esc('Add coverage: ' + coverage_words(f['detail']['coverage'])), '']
                      if isinstance(f.get('detail'), dict) and isinstance(f['detail'].get('coverage'), dict)
                      else []) +
                     [check_line(f)]) + '\n'


def _fault_lines(detail):
    """Customer feedback 18 Oct 2026: a declaration refusal's every fault, one line each (`<pointer> (keyword <k>):
    expected <shape>`), under a heading with the total `fault_count`, then `and N more` for the rows past the server's
    cap; [] when the detail carries no rows. DECLARATION-REFUSAL-WORDS-1: a refusal of the new core (its rule
    DECLARATION_FORM_RULE) prints each fault's own plain sentence, its row's `text`."""
    faults = detail.get('faults') if isinstance(detail, dict) else None
    rows = [r for r in faults if isinstance(r, dict) and isinstance(r.get('pointer'), str)
            and isinstance(r.get('keyword'), str)] if isinstance(faults, list) else []
    if not rows:
        return []
    total = detail.get('fault_count') if type(detail.get('fault_count')) is int else len(rows)
    total = max(total, len(rows))
    lines = [esc('Every fault in raw/declaration.json (%d):' % total), '']
    plain = detail.get('rule') == _outcomes.DECLARATION_FORM_RULE
    for r in rows:
        if plain and isinstance(r.get('text'), str) and r['text']:
            lines.append('- %s' % esc(r['text']))
            continue
        shape = r.get('expected') if isinstance(r.get('expected'), str) and r['expected'] else None
        lines.append('- %s' % esc('%s (keyword %s)%s' % (r['pointer'], r['keyword'],
                                                         ': expected %s' % shape if shape else '')))
    if total > len(rows):
        lines.append('- %s' % esc('and %d more; correct these and run the check again to see them'
                                  % (total - len(rows))))
    return lines + ['']


# ---------- issue #2189: the pull request comment, from the stored envelope, no model ----------
PR_COMMENT_MARKER = '<!-- assure:pr-comment -->'
PR_COMMENT_OWNER_LINE = re.compile(re.escape('<!-- assure:pr-comment-owner:v2:') + '[0-9a-f]{64}' + re.escape(' -->'))


def pr_comment_owner(profile, job=None):
    """Stable profile/job ownership, or no owner when a standalone caller supplies no usable profile."""
    if not isinstance(profile, str) or not profile.strip():
        return None
    identity = json.dumps([profile.strip(), str(job or '')], ensure_ascii=True, separators=(',', ':'))
    return '<!-- assure:pr-comment-owner:v2:%s -->' % hashlib.sha256(identity.encode('utf-8')).hexdigest()


def pr_with_owner(body, owner):
    """Set one exact owner line above the last footer rule, else below the unchanged legacy marker."""
    if not isinstance(owner, str) or not PR_COMMENT_OWNER_LINE.fullmatch(owner):
        return body
    lines = [line for line in body.split('\n') if not PR_COMMENT_OWNER_LINE.fullmatch(line)]
    at = next((i for i in range(len(lines) - 1, 0, -1) if lines[i] == '---'), 1)
    return '\n'.join(lines[:at] + [owner] + lines[at:])


NO_READING_HEAD = 'no reading of this change'
# the red findings that are not a broken rule, in the summary's own words (`_red_words`): one count each in the heading
PR_OTHER_KINDS = (('not_proven', 'not proven', 'not proven: it must hold, and no machine that was read shows it holds'),
                  ('strict', 'not resolved under strict', 'not resolved, and strict is set'),
                  ('chosen', 'stopped by your choice', 'stopped by your choice: its status is one your fail-on names'))


# The demo-grade comment (the Director, 13 Oct 2026: the platform writes the comment the launch video showed;
# tests/serving/test_pr_comment_demo_grade.py). Every rule is labelled by the customer's requirement id and sentence
# (the obligation id only when no requirement row maps), each holding rule says what was checked in the checker's own
# words, a rule not checked yet reads one plain sentence for its reason class, and the closing line says what Assure
# read. Nothing is written anew: the plain words come from the profile row (`obligation_words`, carried in the envelope:
# a short name, what was checked when it holds, and a fix filled from the reading's own witnesses); where the envelope
# carries none, the checker's own words stand, and the catalogue's phrase names the rule.
#
# The catalogue's requirement phrase per obligation, copied from the checker's pinned catalogue
# (assure/checkers/python-auth-declared-model/catalogue/AUTH-CATALOGUE-001.json; the Action ships no checker): the
# name of a rule no requirement row maps. test_pr_comment_demo_grade pins it to the catalogue file.
PR_CATALOGUE_PHRASES = {'python-auth-declared-model': {
    'AUTH-1': 'No route outside the declared public routes is reachable without signing in.',
    'AUTH-2': 'Routes that carry a declared role guard are reachable only by that role.',
    'AUTH-3': 'The signed-in identity is set only after second-factor verification.',
    'AUTH-4': 'Signing out always returns to the signed-out state.',
    'AUTH-5': 'Elevated sessions start only from a signed-in admin.',
    'AUTH-6': 'Bearer-token routes check the caller.'}}
# serve/requirements.py's default reason for a holding or disproven row: it says nothing about the rule, so the row's
# own words (its matched obligation's reason) take its place
PR_DEFAULT_REASONS = ('The matched methods hold within the stated observed bounds.',
                      'The matched methods hold under the named assumptions within the stated observed bounds.',
                      'An applicable witnessed result contradicts the sentence.')
# "Not checked yet": one plain sentence per reason class ({s}: "app" for a python-* profile, else "system")
PR_UNCHECKED_WORDS = {
    'vacuous': 'the {s} declares none, so there is nothing to check',
    'missing_method': 'this profile does not check this yet; nothing for you to do',
    'not_observed': 'the check could not look at this part',
    'missing_premise': 'the check could not look at this part',
    'not_observable_at_pin': 'the check could not look at this part; nothing for you to do',
    'missing_baseline': 'the baseline for this version is not pinned yet; nothing for you to do',
    'needs_intent': 'this depends on what the {s} is for; say so in requirements.md',
    'representation': 'the check could not read this part in the form it is written',
    'not_evaluated': 'the check did not reach this part',
    'method_stopped_early': 'the check stopped before it reached this part; nothing for you to do',
    'checker_contract': 'the profile failed its own verification; nothing for you to do, Symbolia repairs it',
    'scope_mismatch': 'no profile in this check reads this kind of rule',
    'not_understood': 'Assure could not read this line of requirements.md; write it as one sentence',
    'duplicate_id': 'this id is used twice in requirements.md; give each rule its own id',
    # STATUS-MARKS-1 (the meaning reviewer's 136350): a line its author marked not in force
    'not_in_force': 'marked as not in force yet, so left out of the check; remove the mark when it is in force'}
PR_UNCHECKED_WORDS[NOT_DECIDED] = NOT_DECIDED_WORDS + '; nothing here says it is kept or broken'   # UNREAD-SENTENCE-1
PR_UNCHECKED_WORDS[NOT_BUILT] = NOT_BUILT_WORDS          # STATUS-TRUTH-1: CLASS_OWNERS names neither class, so no
PR_UNCHECKED_WORDS[PART_UNREAD] = PART_UNREAD_WORDS      # "nothing for you to do" is added to either
PR_UNCHECKED_FALLBACK = 'the check could not decide this yet; the job summary gives the reason'
# The Next.js road serves every claim the core left not established as missing_method, ours (serve/kernel_nextjs.py
# rows_of; serve/kernel_status.py tables no not-established row for the profile). Its one rule is the sign-in rule, so
# the sentence says why it was not decided, that a handler may still be open, and the step a person can take until it
# is (`_pr_unchecked_words`), in place of the class's own sentence and NOTHING_TO_DO. A row that names assumed code
# (`act`), or a caller with no row, reads NEXTJS_NOT_DECIDED_WORDS, which names no cause: the assumed code is the cause.
NEXTJS_PROFILE = 'typescript-nextjs-declared-model'      # serve/kernel_status.py NEXTJS (the Action ships no kernel_status)
NEXTJS_NO_METHOD_WORDS = ('Assure has no method yet for this shape of Next.js app, so a route handler may still answer '
                          'without sign-in')
NEXTJS_NOT_DECIDED_WORDS = ('Assure did not decide the rule for this Next.js app, so a route handler may still answer '
                            'without sign-in')
NEXTJS_NO_METHOD_STEP = ('until Assure decides it, confirm that each private route checks sign-in in middleware or in '
                         'its handler')
# Journey F14 (#4994): the one-route promises the setup draft writes for Premium (serve/setup_draft.py PAID_CLASSES).
# Premium decides each as a `route_requires` method; the free check cannot bind a sentence to one route
# (requirements_compiler.WHY_SPECIFIC). Rows use the ordinary not-established wording; the footer counts these rows.
PREMIUM_ROW_SENTENCES = {'route-sign-in': 'Only a signed-in user can reach {route}.',
                         'route-role': 'Only a signed-in {role} can reach {route}.'}
_PREMIUM_ROW = re.compile(r'Only a signed-in [\w-]+ can reach (?:GET|POST|PUT|PATCH|DELETE) /[^\s{}]*\.')


def premium_row(row):
    """True for a requirement row in one of PREMIUM_ROW_SENTENCES' words that the check left not established for want of
    a method (`missing_method`): a row Premium checks. Never a row that holds or is disproven."""
    r = row if isinstance(row, dict) else {}
    return (r.get('state') == 'not_established' and r.get('reason_class') == 'missing_method'
            and isinstance(r.get('sentence'), str) and _PREMIUM_ROW.fullmatch(r['sentence'].strip()) is not None)


PR_VACUOUS_OBSERVED = 'the {s} has none, so there is nothing to check'
# issue #2381 (main): an HTTP needs_intent row is decided by the HTTP-INTENT.json key it names, so the comment asks for
# that key, in the words of the first line's action (HTTP_INTENT_GROUP_ACTION)
PR_HTTP_NEEDS_INTENT = ('declare in raw/HTTP-INTENT.json the key this row names (docs/customer/VERDICTS.md); '
                        'requirements.md cannot state an HTTP requirement in this release')
# Issue #3221: a run that sent no requirements.md skips every check that depends on what the system is for; the comment
# says so once ({n} checks, {verb} "depends" or "depend"), never once per row
PR_SKIPPED_INTENT = '{n} {verb} on what your system is for; you chose not to send requirements.md, so they were skipped.'
PR_SKIPPED_INTENT_HTTP = ('{n} {verb} on what your system is for, so they were skipped; declare them in '
                          'raw/HTTP-INTENT.json beside the collected files (docs/customer/VERDICTS.md). requirements.md '
                          'cannot state an HTTP requirement in this release.')
# #4281: when every skipped check has the profile's words, the line names each by its short name, the id after it
# ({which}: '<name> (<id>) on <machine>; ...'), or lists them under it past MAX_PR_GROUP
PR_SKIPPED_INTENT_WHICH = ('{n} {verb} on what your system is for; you chose not to send requirements.md, so they were '
                           'skipped: {which}.')
PR_SKIPPED_INTENT_HTTP_WHICH = ('{n} {verb} on what your system is for, so they were skipped: {which}. Declare them in '
                                'raw/HTTP-INTENT.json beside the collected files (docs/customer/VERDICTS.md). '
                                'requirements.md cannot state an HTTP requirement in this release.')
MAX_PR_GROUP = 5                    # issue #3221: a longer list of grouped rows or objects goes in <details>
NOTHING_TO_DO = 'nothing for you to do'
PROPOSE_COVERAGE = 'your agent can propose coverage'    # issue #4363: a row the Add coverage line counts
_PR_REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}')
_PR_COMMIT = re.compile(r'[0-9a-f]{7,40}')
_PR_LOCATOR = re.compile(r'(%s):([1-9][0-9]{0,6})' % REPO_PATH_RE.pattern)
_PR_PROFILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}')
_PR_SCOPE_READ = re.compile(r'\bover [^:.]{1,100}: ([^.]{1,300})\.')
MAX_PR_LOCATORS = 5


def _plural(n, one, many):
    return '%d %s' % (n, one if n == 1 else many)


def _pr_requirements(env):
    """{requirement id: row} and {(machine, obligation id): the first requirement row matched to it}."""
    by_id, by_ob = {}, {}
    for r in requirement_rows(env) or ():
        by_id.setdefault(r.get('id'), r)
        for m in r.get('matched_obligations') or ():
            if isinstance(m, dict):
                by_ob.setdefault((m.get('machine'), m.get('id')), r)
    return by_id, by_ob


def _pr_static(env):
    return str(env.get('profile') or '').startswith('python-')    # a reading of the repository's files


def _pr_shows_machine(env):
    """False when the envelope reads one machine of one, none refused: naming it adds nothing for the reader."""
    m = _machines(env)
    return m is None or len(m['read']) != 1 or int(m['total']) != 1 or bool(m['refused'])


def _pr_obligation_text(env, r):
    if r.get('machine') and _pr_shows_machine(env):
        return '%s on %s' % (_clip(r.get('id')), _clip(r.get('machine')))
    return _clip(r.get('id'))


def _pr_phrase(env, ob_id):
    table = PR_CATALOGUE_PHRASES.get(env.get('profile')) if isinstance(env.get('profile'), str) else None
    return (table or {}).get(ob_id) if isinstance(ob_id, str) else None      # b1 LOW-1: an unhashable id


def _pr_words(env, ob_id, key):
    """The profile's plain words for an obligation (the envelope's `obligation_words`, from the profile row:
    short_name, plain_checked, plain_broken, remedy, remedy_generic), or None when the envelope carries none."""
    words = env.get('obligation_words') if isinstance(env.get('obligation_words'), dict) else {}
    w = words.get(ob_id) if isinstance(ob_id, str) else None
    t = w.get(key) if isinstance(w, dict) else None
    return t if isinstance(t, str) and t.strip() else None


def _pr_reading_ob(env, row):
    """The obligation's entry in `readings` for a row ({machine, id}), or None."""
    try:
        rd = (env.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = obs.get(row.get('id')) if isinstance(obs, dict) else next(
            (o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None) \
            if isinstance(obs, list) else None
    except (AttributeError, TypeError):
        return None
    return ob if isinstance(ob, dict) else None


_PR_PLACEHOLDER = re.compile(r'\{([a-z_]+)\}')


#: agent-first setup (19 Oct 2026): a path segment of a page meant to be reached signed out, for display order only
_SIGNIN_SEGMENT = re.compile(r'^(log_?in|log_?out|sign_?in|sign_?up|sign_?out|register|reset_password(_request)?|'
                             r'forgot_password|password_reset)$', re.I)


def _signin_page_route(route):
    """1 for a route whose path has a sign-in, sign-out, sign-up or password-reset segment, else 0: the sort key that
    lists every other route first (the order among each group kept). Display order only; no route is added or dropped."""
    path = route.split(' ', 1)[-1]
    return 1 if any(_SIGNIN_SEGMENT.match(seg) for seg in path.strip('/').split('/')) else 0


def _pr_fill(env, row, key):
    """The profile's template `key` for a failing obligation, its placeholders filled from the reading's own witnesses
    (each distinct value of the field, at most MAX_PR_LOCATORS); None when the profile gives none, or a witness lacks a
    field the template names, or the reading carries no witness. Never a value the witnesses do not hold."""
    row = row if isinstance(row, dict) else {}
    template = _pr_words(env, row.get('id'), key)
    names = _PR_PLACEHOLDER.findall(template) if template is not None else []
    if not names:
        return template
    ob = _pr_reading_ob(env, row) or {}
    ws = ob.get('witnesses') if isinstance(ob.get('witnesses'), list) else (
        [ob['witness']] if isinstance(ob.get('witness'), dict) else [])
    values = {}
    for n in names:
        vals = [w.get(n) if isinstance(w, dict) else None for w in ws]
        if not vals or not all(_scalar(v) and str(v).strip() for v in vals):
            return None
        seen = []
        for v in vals:
            if format_space(_clip(v)).strip() not in seen:
                seen.append(format_space(_clip(v)).strip())
        if n == 'route':                          # agent-first setup: a sign-in page never hides a real route
            seen.sort(key=_signin_page_route)
        values[n] = ', '.join(seen[:MAX_PR_LOCATORS])
    return _PR_PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def _pr_remedy(env, row):
    """The profile's fix for a failing obligation filled from its witnesses (`_pr_fill`), else the obligation's unfilled
    generic remedy; None when the profile gives no fix."""
    row = row if isinstance(row, dict) else {}
    return _pr_fill(env, row, 'remedy') or _pr_words(env, row.get('id'), 'remedy_generic')


def _pr_trim(text):
    """`text` bounded, without its final full stop, its first letter upper case; None when empty."""
    t = format_space(_clip(text)).strip().rstrip('.').strip() if text is not None else ''
    return (t[:1].upper() + t[1:]) if t else None


def _pr_own_words(row, text):
    """`text` less serve/requirements.py's default reason and less a bare repeat of the row's status; None when nothing
    is left (the row then says nothing of its own)."""
    t = format_space(text).strip() if isinstance(text, str) else ''
    for d in PR_DEFAULT_REASONS:
        if t.startswith(d):
            t = t[len(d):].strip()
    if not t or t in (row.get('status'), row.get('status_text'), label(row.get('status'))):
        return None
    return t


def _pr_ob_row(env, machine, ob_id):
    return next((r for r in _obligation_rows(env) if r.get('machine') == machine and r.get('id') == ob_id), None)


def _pr_matched_rows(env, req):
    out = []
    for m in req.get('matched_obligations') or ():
        r = _pr_ob_row(env, m.get('machine'), m.get('id')) if isinstance(m, dict) else None
        if r is not None:
            out.append(r)
    return out


def _pr_reading_text(env, req):
    """The reading's own requirement line after its '<id> reads <state> through <obligation>:' lead, or None."""
    for rd in (env.get('readings') or {}).values() if isinstance(env.get('readings'), dict) else ():
        for q in (rd.get('requirements') if isinstance(rd, dict) else None) or ():
            if isinstance(q, dict) and q.get('id') == req.get('id') and isinstance(q.get('text'), str):
                m = re.match(r'\S+ reads \S+ through \S+: (.+)$', q['text'], re.S)
                if m:
                    return m.group(1)
    return None


def _pr_label(env, req, row):
    """(label, name): the requirement id and its sentence, or the obligation (with its machine when more than one is
    read) and the profile's short name for it, else the catalogue's phrase; name None when there is none."""
    if req is not None:
        name = _pr_trim(req.get('sentence'))
        statements, more, why = _checked_as_parts(req, env)
        if name and statements:
            # Uppercasing can expand a character; recap only the newly composed mapped name and parts.
            parts = [_clip(_pr_trim(x) or format_space(_clip(x)).strip()) for x in statements]
            said = NOT_DECIDED_MAPPED_PR if req.get('reason_class') == NOT_DECIDED else ' · checked as: '
            name = _clip(name) + said + '; '.join(parts)
            if more:
                name += '; %d more' % more
        elif name and why is not None:
            name = _clip(name) + ' · checked as: no rule; ' + format_space(_clip(why)).strip()
        return _clip(req.get('id')), name
    row = row if isinstance(row, dict) else {}
    return _pr_obligation_text(env, row), _pr_trim(_pr_words(env, row.get('id'), 'short_name')
                                                   or _pr_phrase(env, row.get('id')))


def _premise_label(text):
    """The served premise clause of a status text, as served: from its "premised" word to the end of that clause (the
    next top-level "; ", or the end), e.g. "premised: stated by you (...)" for a declared hand-off or a config value."""
    i = text.lower().find('premised')
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(text):
        c = text[j]
        depth += (c == '(') - (c == ')')
        if depth <= 0 and text.startswith('; ', j):
            break
        j += 1
    return text[i:j].rstrip(' .;') or None


def _pr_checked(env, req, row):
    """codex-conflicts 4237 HIGH-1: what Assure checked for a rule that holds (`_pr_checked_words`), keeping the served
    premise clause ("premised: stated by you (...)") of every row it rests on whose status carries one (a declared
    hand-off or config value), so
    the PR comment and the readable summary never show a premised result as an ordinary holding row."""
    rows = (_pr_matched_rows(env, req) or []) + [req] if req is not None else [row]
    return _with_premise(_pr_checked_words(env, req, row), rows)


# serving 12498 / 12501: the premise clauses a row carries inline, as on main: python-auth's own row evidence. Every
# other premise is an adapter-level constant (an adapter's run-time premise, a graded census or early-error premise):
# while a comment or summary renders (`_PREMISE_REG` set), its cell names it by a marker "premised: P1, P2" and
# `_pr_sections` lists each one in full, once, under the sections.
INLINE_PREMISES = ('premised: stated by you', 'premised: password fields')
_PREMISE_REG = contextvars.ContextVar('assure_premise_registry', default=None)
_PREMISE_MARK = re.compile(r'premised: (P\d+(?:, P\d+)*)')


def _premise_spans(text):
    """[(label, full)] for every premise clause of a status text: `label` cut as `_premise_label` cuts it, `full` the
    premise's own text (after "premised: ") up to the next top-level "; premised" or the end, so a premise that holds
    a "; " of its own (the census premise) is listed whole."""
    out = []
    for lab in _premise_clauses(text):
        i = text.find(lab)
        k = text.find('; premised', i + len(lab))
        full = text[i:k if k >= 0 else len(text)].rstrip(' .;')
        out.append((lab, full[len('premised: '):] if full.startswith('premised: ') else full))
    return out


def _with_premise(words, rows):
    """codex-conflicts 4237 / 4363: `words` (the row's plain wording, kept) followed by each served premise clause
    ("premised: stated by you (...)") of `rows` that it does not already carry, for every row state the comment and
    the readable summary reach (holds, broken, not checked yet). serving 12498 / 12501: while a comment or summary
    renders, an adapter-level premise is named by its marker ("premised: P1, P2"), after the inline clauses."""
    reg = _PREMISE_REG.get()
    inline, listed = [], []
    for r in rows or ():
        text = r.get('status_text') if isinstance(r, dict) else None
        for lab, full in (_premise_spans(text) if isinstance(text, str) else ()):
            if reg is None or lab.startswith(INLINE_PREMISES):
                inline.append(lab)
            else:
                listed.append(full)
    labels = [x for x in dict.fromkeys(inline) if not (isinstance(words, str) and x in words)]
    listed = list(dict.fromkeys(listed))
    if not labels and not listed:
        return words
    parts = ([words] if words else []) + labels
    if listed:
        parts.append('premised: ' + ', '.join('P%d' % reg.setdefault(t, len(reg) + 1) for t in listed))
    return '; '.join(parts)


def _premise_list(lines, reg):
    """serving 12498: `lines` with the markers renumbered P1, P2, ... in first-appearance order, then "Premises:" and
    one "- P<n>: <full premise text>" line per premise some row names, in label order; `lines` unchanged when none."""
    text_of = {n: t for t, n in reg.items()}
    order = []
    for line in lines:
        for m in _PREMISE_MARK.finditer(line):
            for ref in m.group(1).split(', '):
                if int(ref[1:]) not in order:
                    order.append(int(ref[1:]))
    if not order:
        return lines
    new = {old: i for i, old in enumerate(order, 1)}

    def renumber(m):
        return 'premised: ' + ', '.join('P%d' % new[int(r[1:])] for r in m.group(1).split(', '))
    out = [_PREMISE_MARK.sub(renumber, line) for line in lines]
    return out + ['Premises:', ''] + ['- P%d: %s' % (new[old], esc(text_of[old], cap=4096)) for old in order] + ['']


def _premise_clauses(text):
    """Every served premise clause of a status text, in order (serving 12471: a reading names every premise it rests
    on, e.g. an adapter's run-time premise then its census premise). Each is cut as `_premise_label` cuts the first, so
    a text with one premise gives exactly [_premise_label(text)]."""
    out, start, low = [], 0, text.lower()
    while True:
        i = low.find('premised', start)
        if i < 0:
            return out
        depth, j = 0, i
        while j < len(text):
            c = text[j]
            depth += (c == '(') - (c == ')')
            if depth <= 0 and text.startswith('; ', j):
                break
            j += 1
        lab = text[i:j].rstrip(' .;')
        if lab:
            out.append(lab)
        start = j + 2


def _premise_labels(rows):
    """The distinct served premise clauses of `rows`' status texts, in order: every clause of each text."""
    labels = []
    for r in rows or ():
        text = r.get('status_text') if isinstance(r, dict) else None
        if isinstance(text, str):
            labels.extend(_premise_clauses(text))
    return list(dict.fromkeys(labels))


def _pr_checked_words(env, req, row):
    """What Assure checked for a rule that holds, never the default holds sentence: the profile's plain sentence for
    each matched obligation (`obligation_words` plain_checked, when every one has it), then the matched obligation's
    reason (the checker's own words), then the requirement row's reason, then the reading's requirement line, then the obligation's
    catalogue phrase, then the rule's sentence or status."""
    rows = _pr_matched_rows(env, req) if req is not None else [row]
    if req is not None:
        rows = rows or [{'id': m.get('id'), 'machine': m.get('machine')} for m in req.get('matched_obligations') or ()
                        if isinstance(m, dict)]
    plain = [_pr_words(env, r.get('id'), 'plain_checked') for r in rows]
    if plain and all(plain):
        signout = _pr_signout_holds(env, rows)      # note 10: the profile's sign-out sentence names the view
        return _pr_trim(signout) if signout is not None else '; '.join(dict.fromkeys(_pr_trim(p) for p in plain))
    for r in rows:
        w = _pr_own_words(r, r.get('reason'))
        if w:
            return _pr_trim(w)
    if req is not None:
        observed = _pr_route_holds(env, req)        # note 11: what Assure observed on the route, not the rule again
        if observed is not None:
            return _pr_trim(observed)
        for text in (_pr_own_words(req, req.get('reason')), _pr_reading_text(env, req)):
            if text:
                return _pr_trim(text)
    for r in rows:
        if _pr_phrase(env, r.get('id')):
            return _pr_trim(_pr_phrase(env, r.get('id')))
    if req is not None:
        return _pr_trim(req.get('sentence')) or 'Holds'
    return _pr_trim(row.get('status_text') or row.get('status')) or 'Holds'


def _pr_reason_class(env, row):
    """A reading's reason class: NOT_DECIDED when its not-established entry reads that class, else its obligation's
    own `reason_class` in `readings` (vacuous, missing_method), else the row's status."""
    for e in env.get('not_established') or ():
        if (isinstance(e, dict) and e.get('reason_class') in (NOT_DECIDED,) + KERNEL_CLASSES
                and e.get('id') == row.get('id') and e.get('machine') == row.get('machine')):
            return e['reason_class']                 # STATUS-TRUTH-1: its two classes as NOT_DECIDED
    try:
        rd = (env.get('readings') or {}).get(row.get('machine'))
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        obs = rd.get('obligations') if isinstance(rd, dict) else None
        ob = obs.get(row.get('id')) if isinstance(obs, dict) else next(
            (o for o in obs if isinstance(o, dict) and o.get('id') == row.get('id')), None) if isinstance(obs, list) \
            else None
        if isinstance(ob, dict) and isinstance(ob.get('reason_class'), str) and ob['reason_class']:
            return ob['reason_class']
    except (AttributeError, TypeError):
        pass
    return row.get('status')


# Requirement rows use the ordinary reason-class wording; Free conversion belongs in the shared footer (the retired
# formal-model row words are deleted, BILL-STRINGS-1).

# #6332, Director 20/21 and 27 Oct: rows keep their ordinary undecided reason.
# Only the footer names plans, counted from this app's served reading rows. BILL-STRINGS-1 (option A): a row's
# `tier_needed` names the customer plan that decides it, Pro for both paid methods, and the line is said only while Pro
# is on sale (serve.outcomes PRO_CREDIT_ON_SALE) and paid formalisation runs from its credit
# (PRO_FORMALISATION_FROM_CREDIT, REVIEW F5); before both, no plan is named.
PLAN_WORDS = {'premium': 'Pro', 'pro': 'Pro', 'enterprise': 'Enterprise'}


def _pr_plan_needed(env, r):
    """The additional tier whose live method decides this row, or None.

    A stage estimate is insufficient. The known one-route method is also served
    for the setup draft's route sentences, even when the free matcher estimates
    their stage. Account re-grading clears beyond_tier for stages it covers.
    """
    if (not isinstance(r, dict) or r.get('reason_class') != 'missing_method'
            or r.get('state') != 'not_established'):
        return None
    readings = env.get('readings')
    if not isinstance(readings, dict):
        return None
    machine = r.get('machine')
    for m, rd in readings.items():
        if isinstance(machine, str) and m != machine:
            continue
        rd = rd.get('reading') if isinstance(rd, dict) and isinstance(rd.get('reading'), dict) else rd
        rows = rd.get('requirements') if isinstance(rd, dict) else None
        for q in rows if isinstance(rows, list) else ():
            if not (isinstance(q, dict) and q.get('id') == r.get('id') and q.get('beyond_tier') is True):
                continue
            need = q.get('tier_needed')
            if (isinstance(need, str) and need in ('premium', 'pro') and q.get('stage_live') is True
                    and (q.get('stage_estimated') is False or (need == 'premium' and premium_row(r)))):
                return need
    return None


def additional_checks_line(env):
    """One grounded footer line; count each requirement once, omit zero tiers; None while Pro is not on sale, or while
    the paid formalisation these rows need does not run from prepaid credit."""
    if not (_outcomes.PRO_CREDIT_ON_SALE and _outcomes.PRO_FORMALISATION_FROM_CREDIT):
        return None
    counts = {'premium': 0, 'pro': 0}
    seen = set()
    for r in requirement_rows(env) or ():
        key = (r.get('machine'), r.get('id'))
        if key in seen:
            continue
        seen.add(key)
        need = _pr_plan_needed(env, r)
        if need is not None:
            counts[need] += 1
    words = {}
    for tier, count in counts.items():
        if count:
            words[PLAN_WORDS[tier]] = words.get(PLAN_WORDS[tier], 0) + count
    return '; '.join('%s can decide %d additional checks' % (word, count) for word, count in words.items()) or None


# Night read of #5006 at a860ed09 (HIGH-1): the paid formalisation serves only the profiles the bound Premium runner
# serves (serve/premium_runner.py SERVES['profiles']; the API refuses any other with `profile_not_bound` before a hold).
# render stays standard library only (action/build_dist.py), so the set is a constant here, pinned equal to the
# runner's by tests/serving/test_readable_report_redesign_accept.py; never type it anywhere else.
FORMAL_MODEL_PROFILES = frozenset({'python-auth-declared-model'})


def _pr_formalisable(env, r):
    # night read of #5006 HIGH-1: `needs_formalisation_quote` is true on every declared profile's missing_method row; only
    # a row whose profile the formalisation namespace serves carries a priced `formalisation_quote` (a dict;
    # serve/requirements_adapter.py `quote` leaves it null elsewhere, e.g. mysql-declared-model). render stays standard
    # library only (action/build_dist.py), so the served list is read from the row the server built, not imported.
    return (env.get('profile') in FORMAL_MODEL_PROFILES
            and r.get('reason_class') == 'missing_method' and r.get('needs_formalisation_quote') is True
            and isinstance(r.get('formalisation_quote'), dict)
            and _free_upgrade_url(env.get('upgrade')) is not None)      # a free account (#4611), never a gifted plan


def _pr_pg_intent_words(env, rows):
    """The fields that settle these PostgreSQL intent rows; the checker remains authoritative."""
    if env.get('profile') != pg_nextsteps.PROFILE:
        return None
    return '; '.join(dict.fromkeys(text for r in rows if r.get('status') == 'needs_intent'
                                   for text in [_pg_core_step(env, r.get('id')) or pg_nextsteps.step(r.get('id'))]
                                   if text)) or None


def _pg_core_step(env, ob_id):
    """OBSERVED-PG-ROAD-2: pg_nextsteps.core_step for `ob_id` on the new core's observed PostgreSQL road, else None."""
    if not isinstance(env, dict) or env.get('profile') != pg_nextsteps.PROFILE or not _kernel_road(env):
        return None
    files = env.get('input').get('files') if isinstance(env.get('input'), dict) else ()
    return pg_nextsteps.core_step(ob_id, pg_nextsteps.declaration_sent(files))


def _pr_unchecked_words(env, cls, coverage=False, paid=False, row=None):
    """The plain sentence for a reason class; "nothing for you to do" when the class is Symbolia's, and "your agent
    can propose coverage" in its place for a row whose coverage step is set (issue #4363). codex-conflicts 4229: a row
    the footer counts as paid-supported (`_pr_paid_row`) has a step, the footer's Premium plan, so it reads the plain
    sentence alone, neither "nothing for you to do" nor a coverage proposal. A Next.js missing_method row reads
    NEXTJS_NO_METHOD_WORDS (NEXTJS_NOT_DECIDED_WORDS when it names assumed code or no row is given) and, where neither
    of those steps is set, NEXTJS_NO_METHOD_STEP in place of "nothing for you to do"."""
    s = 'app' if _pr_static(env) else 'system'
    if cls == 'vacuous' and not _pr_static(env):
        words = PR_VACUOUS_OBSERVED.format(s=s)
    elif cls == 'needs_intent' and env.get('profile') == HTTP_PROFILE:    # serve-041: no HTTP requirement can hold yet
        words = PR_HTTP_NEEDS_INTENT
    elif cls == 'missing_baseline' and baseline_disagrees(env.get('profile'), env.get('readings')) is not None:
        words = BASELINE_DISAGREE_UNCHECKED      # STEP-WORDS-1: the record disagrees about this release
    elif row is not None and kernel_pair_words(env, row) is not None:     # DECLARATION-JUDGE-1: any class; was
        words = kernel_pair_words(env, row)     # cls == 'representation' and ...; STEP-WORDS-1; NOT-DECIDED-PAIR-WORDS-1
    elif cls == 'missing_method' and env.get('profile') == NEXTJS_PROFILE:    # the sign-in rule was not decided
        words = NEXTJS_NO_METHOD_WORDS if row is not None and not row.get('act') else NEXTJS_NOT_DECIDED_WORDS
    else:
        words = PR_UNCHECKED_WORDS.get(cls, PR_UNCHECKED_FALLBACK).format(s=s)
    if paid:
        return words.replace('; ' + NOTHING_TO_DO, '')
    if coverage:
        return words.replace('; ' + NOTHING_TO_DO, '') + '; ' + PROPOSE_COVERAGE
    if words in (NEXTJS_NO_METHOD_WORDS, NEXTJS_NOT_DECIDED_WORDS):
        return words + '; ' + NEXTJS_NO_METHOD_STEP
    if CLASS_OWNERS.get(cls) == 'symbolia' and NOTHING_TO_DO not in words:
        words += '; ' + NOTHING_TO_DO
    return words


def _pr_locators(env, req, row):
    """The locators a finding carries: the requirement row's (`requirement_locator`), then each witness's `locator`
    and the obligation's sibling `locator` in `readings`; at most MAX_PR_LOCATORS, never invented."""
    out = []
    if req is not None and requirement_locator(req):
        out.append(requirement_locator(req))
    if isinstance(row, dict):
        ob = _pr_reading_ob(env, row)
        if env.get('profile') in ('typescript-express-declared-model', 'typescript-nextjs-declared-model') and row.get('counterexample'):
            out.append('{source}:{line}'.format(**row['counterexample']))
        if isinstance(ob, dict):
            ws = ob.get('witnesses') if isinstance(ob.get('witnesses'), list) else [ob.get('witness')]
            for w in ws + [ob]:
                loc = w.get('locator') if isinstance(w, dict) else None
                if _scalar(loc) and str(loc).strip():
                    out.append(_clip(loc))
    seen = []
    for loc in out:
        if loc not in seen:
            seen.append(loc)
    return seen[:MAX_PR_LOCATORS]


def blob_url(locator, repository=None, commit=None):
    """'https://github.com/<repo>/blob/<commit>/<path>#L<line>' for a repository path and line locator when the
    repository and commit are known and every part validates; None otherwise. The one place a blob link is built
    (the pull request comment and the proof tree, serve/proof_tree.py)."""
    m = _PR_LOCATOR.fullmatch(str(locator))
    repo_ok = (isinstance(repository, str) and _PR_REPOSITORY.fullmatch(repository) is not None
               and '..' not in repository)
    if m and repo_ok and isinstance(commit, str) and _PR_COMMIT.fullmatch(commit):
        return 'https://github.com/%s/blob/%s/%s#L%s' % (repository, commit, m.group(1), m.group(2))
    return None


def _pr_where(locator, repository=None, commit=None):
    """A file:line locator as a link to the commit's blob on GitHub when the repository and commit are known and the
    locator is a repository path and line ('[`app/x.py:7`](https://github.com/<repo>/blob/<commit>/app/x.py#L7)',
    `blob_url`), else as a code span; any other locator is escaped text. The link is built only from validated parts."""
    loc = str(locator)
    m = _PR_LOCATOR.fullmatch(loc)
    url = blob_url(loc, repository, commit)
    if url is not None:
        return '[`%s`](%s)' % (loc, url)
    if m or REPO_PATH_RE.fullmatch(loc):
        return '`%s`' % loc
    return esc(loc)


# Issue #3148: a broken sign-out rule says what is wrong with the declared sign-out view, from the reading's premise
# record for it (python-auth-declared-model extract_premises.py: 'premise signout-view:<module.view> (signout_view,
# declared): fault: <fault>[; <fault>]', with the view's locator), and gives the concrete fix. Each fault the checker
# writes (grade.py `signout_faults`, extract_premises.py) maps to (what the change does, the fix), '{v}' the view's
# name; a fault with no entry leaves the profile's words in place.
_PR_SIGNOUT = re.compile(r'premise signout-view:([A-Za-z_][A-Za-z0-9_.]{0,200}) \(signout_view, declared\): fault: (.+)')
_PR_SIGNOUT_WORDS = {
    'first statement is not the clearing write': ('your sign-out view {v} does not clear the session first',
                                                  'Make {c} the first line of {v}'),
    'the statements after the clearing write are not straight-line': (
        'your sign-out view {v} branches after it clears the session',
        'Keep {v} to plain steps after {c}, with no branch or loop'),
    'guarded': ('your sign-out view {v} is behind a guard', 'Remove the guard from {v}, so every signed-in user can '
                                                            'sign out'),
    'not registered as a route': ('your sign-out view {v} is not registered as a route', 'Register {v} as a route')}
_PR_SIGNOUT_PROFILE, _PR_SIGNOUT_OB = 'python-auth-declared-model', 'AUTH-4'


def _pr_signout(env, rows):
    """[(view, locator or None, (what, fix))] for a broken sign-out obligation among `rows`: one per declared sign-out
    view whose premise record carries a fault with words in _PR_SIGNOUT_WORDS (the first such fault), its locator
    'path:line' when the record gives one; [] otherwise (another profile, no fault, a fault with no words)."""
    if env.get('profile') != _PR_SIGNOUT_PROFILE or not any(
            isinstance(r, dict) and r.get('id') == _PR_SIGNOUT_OB for r in rows):
        return []
    rd = (env.get('readings') or {}) if isinstance(env.get('readings'), dict) else {}
    out = []
    for reading in rd.values():
        for w in (reading.get('warnings') if isinstance(reading, dict) else None) or ():
            m = _PR_SIGNOUT.fullmatch(w.get('text') or '') if isinstance(w, dict) and isinstance(
                w.get('text'), str) else None
            if m is None:
                continue
            words = next((_PR_SIGNOUT_WORDS[f.split(' (')[0].strip()] for f in m.group(2).split('; ')
                          if f.split(' (')[0].strip() in _PR_SIGNOUT_WORDS), None)
            if words is None:
                continue
            loc = next(('%s:%s' % (x.get('path'), x.get('line')) for x in w.get('locators') or ()
                        if isinstance(x, dict) and _PR_LOCATOR.fullmatch('%s:%s' % (x.get('path'), x.get('line')))),
                       None)
            out.append((m.group(1).rsplit('.', 1)[-1], loc, words))
    return out[:MAX_PR_LOCATORS]


# v0.1.4 comment honesty (chief of staff 5629, the Director's production walk of 23 Oct 2026). Every helper below reads
# the verdict's own records (premise records with their locators, a stored method's evidence and witnesses, a
# requirement row's tag); none guesses, and each returns None when its record is absent, so the comment reads as before.
_PR_PREMISE_OK = re.compile(r'premise (signout-view|role-source|guard-definition):([A-Za-z_][A-Za-z0-9_.]{0,200}) \([a-z_]+, [a-z]+\): '
                            r'confirmed')
_PR_ROUTE_ROLE = re.compile(r'Form route_requires: the route ((?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) /[^\s{}]{0,200}) '
                            r'is enabled only in a \(state, actor\) pair where every one of these 1 condition\(s\) '
                            r'holds: the actor has the role ([A-Za-z0-9_-]{1,64})\.')
_PR_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,79}')
# the signed-out state: python-auth's explorer names it ANON (remodel 5662 HIGH-1); compared case-folded
_PR_SIGNED_OUT = frozenset({'', 'anon', 'none', 'empty', 'anonymous', 'signed_out'})


def _pr_premises(env, kind):
    """[(name, 'path:line' or None)] for each confirmed premise record of `kind` ('signout-view', 'role-source',
    'guard-definition')."""
    out = []
    rd = env.get('readings') if isinstance(env.get('readings'), dict) else {}
    for reading in rd.values():
        for w in (reading.get('warnings') if isinstance(reading, dict) else None) or ():
            m = _PR_PREMISE_OK.fullmatch(w.get('text') or '') if isinstance(w, dict) and isinstance(
                w.get('text'), str) else None
            if m is None or m.group(1) != kind:
                continue
            name = m.group(2).rsplit('.', 1)[-1]
            if not _PR_NAME.fullmatch(name):
                continue
            loc = next(('%s:%s' % (x.get('path'), x.get('line')) for x in w.get('locators') or ()
                        if isinstance(x, dict) and _PR_LOCATOR.fullmatch('%s:%s' % (x.get('path'), x.get('line')))),
                       None)
            if (name, loc) not in out:
                out.append((name, loc))
    return out


# Note 10: AUTH-4 holds through the declared sign-out views; the row names each view and its line.
PR_SIGNOUT_HOLDS = 'An available sign-out route clears the session first, on every path: %s'


def _pr_signout_holds(env, rows):
    """PR_SIGNOUT_HOLDS naming each confirmed sign-out view ('view logout') for a holding AUTH-4 row of the
    python-auth profile, else None. The view's name only: the free proof tree shares these words and names no file."""
    if env.get('profile') != _PR_SIGNOUT_PROFILE or not any(
            isinstance(r, dict) and r.get('id') == _PR_SIGNOUT_OB for r in rows):
        return None
    views = _pr_premises(env, 'signout-view')
    if not views:
        return None
    return PR_SIGNOUT_HOLDS % ', '.join(dict.fromkeys('view %s' % v for v, _ in views[:MAX_PR_LOCATORS]))


def _pr_route_evidence(req):
    """[(status, route, role, witnesses, truncated)] for each stored `route_requires` method with one role condition
    the requirement row's evidence carries; `truncated` unless the evidence says its witness list is whole."""
    out = []
    for match in (req.get('matches') if isinstance(req, dict) else None) or ():
        for ev in (match.get('evidence') if isinstance(match, dict) else None) or ():
            m = _PR_ROUTE_ROLE.fullmatch(ev.get('holds_condition') or '') if isinstance(ev, dict) and isinstance(
                ev.get('holds_condition'), str) else None
            if m is not None:
                out.append((ev.get('status'), m.group(1), m.group(2),
                            [x for x in ev.get('witnesses') or () if isinstance(x, dict)],
                            ev.get('witnesses_truncated') is not False))
    return out


def _pr_role_guard(env):
    """(guard, 'path:line' of its definition or None) for the one confirmed role-source guard the reading names, else
    None."""
    guards = {g for g, _ in _pr_premises(env, 'role-source')}
    if len(guards) != 1:
        return None
    guard = next(iter(guards))
    return guard, next((loc for g, loc in _pr_premises(env, 'guard-definition') if g == guard and loc), None)


def _pr_route_holds(env, req):
    """Note 11: what Assure observed for a holding one-route role rule, never the rule again: 'Only callers with the
    role admin reach GET /admin/users'; None otherwise."""
    held = [(route, role) for status, route, role, _, _ in _pr_route_evidence(req) if status == 'holds']
    if len(held) != 1:
        return None
    route, role = held[0]
    # remodel 5662 MEDIUM-1: the verdict binds no guard to the route, so the row names none
    return 'Only callers with the role %s reach %s' % (role, route)


def _pr_route_broken(env, req):
    """Note 11: {what, route, role, guard, guard_at, also, signed_in} for a failing one-route role rule whose witness
    names the caller, else None. `what` leads with who can reach the route; the fix names the role guard to add."""
    failed = [(route, role, w, cut) for status, route, role, w, cut in _pr_route_evidence(req)
              if status == 'fails' and w]
    if len(failed) != 1:
        return None
    route, role, witnesses, truncated = failed[0]
    states = [str(w.get('state') or '').strip().lower() for w in witnesses]
    # remodel 5662 HIGH-1: "signed-in" only when the whole witness list is known and none of it is signed out (ANON)
    signed_out = any(st in _PR_SIGNED_OUT for st in states)
    signed_in = not truncated and not signed_out
    if signed_out:
        who = 'anyone, including a caller who has not signed in'
    elif signed_in:
        roles = {str(w.get('actor_role') or '') for w in witnesses}
        who = ('a signed-in %s' % _clip(next(iter(roles))) if len(roles) == 1 and next(iter(roles)) not in ('', 'none')
               else 'a signed-in non-%s' % role)
    else:
        who = 'a caller without the role %s' % role
    also = []
    for other in requirement_rows(env) or ():
        if other is not req and other.get('state') == 'holds' and not assumed_grades(other):     # S2-1
            also += [r for s, r, ro, _, _ in _pr_route_evidence(other) if s == 'holds' and ro == role]
    guard = _pr_role_guard(env)
    return {'what': '%s is reachable by %s' % (route, who), 'route': route, 'role': role,
            'guard': guard[0] if guard else None, 'guard_at': guard[1] if guard else None, 'also': also[:1],
            'signed_in': signed_in}


# Note 3: a line tagged for another check (`[http GET /admin/users]` on the Flask auth check) is written for a different
# check; the row shows this check's own per-route form (PREMIUM_ROW_SENTENCES), apart from a line with no method yet.
PR_SCOPE_OTHER = ('this line is tagged for another check (%s), so this check does not read it; for this check write it '
                  'per route with the [auth] tag: %s [auth]: %s')
PR_SCOPE_OTHER_ONLY = 'this line is tagged for another check (%s), so this check does not read it'
# "Only <who> may access|can reach <METHOD> <path>." with who one or two words ("administrators", "signed-in users")
_PR_ACCESS_PROMISE = re.compile(r'(?i)only (?:an? )?(?P<who>(?:signed-in )?[a-z][a-z_-]{0,63}) (?:may|can) '
                                r'(?:access|reach|use|call) (?P<method>GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) '
                                r'(?P<path>/[^\s{}]{0,200}?)\.?')
_PR_SCOPE_METHODS = frozenset({'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'})


def _pr_scope_words(env, r):
    """PR_SCOPE_OTHER for a python-auth `scope_mismatch` row whose tag names another check and one route, else None."""
    tag = r.get('tag') if isinstance(r, dict) else None
    if env.get('profile') != _PR_SIGNOUT_PROFILE or r.get('reason_class') != 'scope_mismatch' or not isinstance(tag, dict):
        return None
    family, method, path = tag.get('profile'), tag.get('method'), tag.get('path')
    if not (isinstance(family, str) and _PR_NAME.fullmatch(family) and family != 'auth' and method in _PR_SCOPE_METHODS
            and isinstance(path, str) and re.fullmatch(r'/[^\s{}]{0,200}', path)):
        return None
    sentence = r.get('sentence') if isinstance(r.get('sentence'), str) else ''
    other = PR_SCOPE_OTHER_ONLY % ('%s %s %s' % (family, method, path))
    # remodel 5662 HIGH-2: a rewrite is suggested only for an access promise about this route, with the role the line
    # itself names; any other line (a public route, a latency bound) gets no suggested sentence
    m = _PR_ACCESS_PROMISE.fullmatch(sentence.strip())
    if m is None or '%s %s' % (m.group('method'), m.group('path')) != '%s %s' % (method, path):
        return other
    who = m.group('who').lower()
    route = '%s %s' % (method, path)
    if who in ('user', 'users', 'signed-in user', 'signed-in users'):
        native = PREMIUM_ROW_SENTENCES['route-sign-in'].format(route=route)
    else:
        role = re.sub(r'^signed-in ', '', who)
        role = role[:-1] if role.endswith('s') and not role.endswith('ss') else role
        if not re.fullmatch(r'[a-z][a-z_-]{0,63}', role):
            return other
        native = PREMIUM_ROW_SENTENCES['route-role'].format(role=role, route=route)
    rid = r.get('id') if isinstance(r.get('id'), str) and _PR_NAME.fullmatch(r['id'].replace('-', '_')) else 'R1'
    return PR_SCOPE_OTHER % ('%s %s %s' % (family, method, path), rid, native)


def _pr_signout_text(signout, part, code=False, where=None):
    """The `part` (0 what, 1 fix) of each sign-out fault, joined: names in code spans when `code`, and for the fix
    each view's locator in brackets rendered by `where` (plain when None)."""
    out = []
    for view, loc, words in signout:
        t = words[part].format(v='`%s`' % view if code else view, c='`session.clear()`' if code else 'session.clear()')
        if part == 1 and loc is not None:
            t += ' (%s)' % (where(loc) if where else loc)
        out.append(t)
    return '; '.join(out)


def _pr_item(env, finding, by_id, by_ob):
    """{label, name, text, what, where, locators, fix, requirement, sentence, escaped} for one red finding: for a
    requirement row (or an obligation a requirement row is matched to) its id and sentence, what the change does (the
    profile's `plain_broken` filled from the witnesses, else the row's own reason, else its matched obligation's), the
    locators, and the fix (the profile's remedy filled from the witnesses, `_pr_remedy`, else the row's action); else
    the obligation and its machine, the profile's short name for it, its status text, the witness the summary shows and
    the profile's remedy."""
    kind, ob_id, row = finding
    row = row if isinstance(row, dict) else {}
    req = by_id.get(row.get('requirement')) if row.get('requirement') is not None else by_ob.get(
        (row.get('machine'), row.get('id')))
    lab, name = _pr_label(env, req, row if row.get('id') is not None else {'id': ob_id})
    locators = _pr_locators(env, req, row)
    if req is not None:
        obs = [row] + _pr_matched_rows(env, req)        # the finding's own obligation, then the rule's matched ones
        fix = CONTRACT_WORDS if req.get('reason_class') == 'checker_contract' else (
            next((x for x in map(lambda r: _pr_remedy(env, r), obs) if x), None) or req.get('establishing_action'))
        what = (next((x for x in map(lambda r: _pr_fill(env, r, 'plain_broken'), obs) if x), None)
                or _pr_own_words(req, req.get('reason')) or _pr_own_words(row, row.get('reason')))
        if what is None:
            what = next((_pr_own_words(r, r.get('reason')) for r in _pr_matched_rows(env, req)
                         if _pr_own_words(r, r.get('reason'))), None) or witness_words(env, row)
        route = _pr_route_broken(env, req)           # note 11: who reaches the route, and the guard to add
        if route is not None:
            what = route['what']
        signout = _pr_signout(env, obs)              # issue #3148: the sign-out view's own fault, line and fix
        if signout:
            what, fix = _pr_signout_text(signout, 0), _pr_signout_text(signout, 1)
            locators = [loc for _, loc, _ in signout if loc] or locators
        what = _with_premise(what, obs + [req])     # codex-conflicts 4363: a broken row keeps its served premise
        return {'premise': _premise_labels(obs + [req]),   # codex-conflicts 4452: for text regenerated later (signout)
                'label': lab, 'name': name, 'text': format_space(req.get('sentence') or req.get('id')),
                'what': what, 'where': locators[0] if locators else None, 'locators': locators, 'fix': fix,
                'requirement': req.get('id'), 'sentence': format_space(req.get('sentence') or ''), 'escaped': None,
                'signout': signout, 'route': route, **({'mapped': True} if name and _checked_as(req) else {})}
    text = _pr_obligation_text(env, row) if row.get('id') is not None else _clip(ob_id)
    plain = _pr_fill(env, row, 'plain_broken') if row.get('id') is not None else None
    if env.get('profile') in ('typescript-express-declared-model', 'typescript-nextjs-declared-model') and row.get('counterexample'):
        plain = row['reason']
    return {'label': lab, 'name': name, 'text': text,
            'what': _with_premise(plain or row.get('status_text') or (label(row['status']) if row.get('status') else None),
                                  [row]),     # codex-conflicts 4363: a broken row keeps its served premise
            'where': None, 'locators': locators, 'fix': _pr_remedy(env, row) if row.get('id') is not None else None,
            'requirement': None, 'sentence': None,
            # the plain words say what the witness shows, and its locators are under Where
            'escaped': None if plain else (_row_extra(env, row) if row else None)}


# Issue #3146: a refusal that names the line Assure could not read (the checker's incomplete-reading reason
# `<class> (<module>, <line>, <what>)`, grade.py `_REASON_RE`); several are joined with '; '. Issue #4927: `<what>` may
# be followed by the checker's explanation, `<what>; <why>)` (#3927); `<why>` nests parentheses at most one level deep.
_PR_UNREAD = re.compile(r'([a-z][a-z0-9_]+) \(([^,()\r\n]{1,200}), ([1-9][0-9]{0,6}), ([^;\r\n]{0,200}?)'
                        r'(?:;(?:[^()\r\n]|\([^()\r\n]*\)){0,200})?\)(?=;|\s*$)')
_PR_UNREAD_WHAT = re.compile(r'[A-Za-z_][A-Za-z0-9_.]{0,79}')
# note 5 (chief 5629): a guard the reader refused, as the checker reports it: 'refused guard listed on a route: <guard>
# (<class>: <what it could not read> at <path>:<line>)'
_PR_UNREAD_GUARD = re.compile(r'refused guard listed on a route: ([A-Za-z_][A-Za-z0-9_]{0,79}) \(([a-z_]{1,40}): '
                              r'[^\r\n;]{0,300}? at (%s):([1-9][0-9]{0,6})\)' % REPO_PATH_RE.pattern)
MAX_PR_UNREAD = 1                   # issue #3174: the first cause, then "and other lines"
# issue #3174: the next step when Assure could not read the app (the reason classes are forms the reader does not
# admit yet, most of them ordinary code; no rewrite is asked of the customer, except that a dynamic registration
# warning's rewrite is named instead, issue #4544)
PR_UNREAD_NEXT = '**What to do:** nothing in your code. Assure does not read this kind of line yet.'
PR_UNREAD_HEAD = 'Assure could not read your app'
_PR_REWRITE_DONE = ' as a static route registration and resubmit.'
_PR_REWRITE_TAIL = 'the lines above need nothing in your code: Assure does not read that kind of line yet.'


def _pr_rewrite_next(env, repository=None, commit=None, unread=()):
    """issue #4544: the next step naming the rewrite the run's own dynamic-registration warning asks for (the first
    located site, then every other shown site counted, with or without a locator), the same step the annotation and
    the yellow line give; None when the run carries none. "Nothing in your code" is said of the unread lines
    (`unread`, `_pr_unread`, the whole list, not only the ones the comment names): plainly when none of them is a
    located site and every site has a locator, set apart ("Apart from that rewrite") when one is a site or a site has
    no locator (it may be one of them), and not at all when there is no unread line or every unread line is a located
    site (REFUTATION-r2 and REFUTATION-r3 HIGH-1)."""
    ws = env.get('warnings') if isinstance(env, dict) else None
    sites = [w for w in ws if _shown_warning(w) and w.get('kind') == 'dynamic_registration'] \
        if isinstance(ws, list) else []
    if not sites:
        return None
    located = [loc for loc in map(warning_locator, sites) if loc is not None]
    rewrite = {'%s:%d' % loc for loc in located}
    lines = [loc for _, loc in unread]
    if not lines or (len(located) == len(sites) and all(loc in rewrite for loc in lines)):
        tail = ''
    elif len(located) < len(sites) or any(loc in rewrite for loc in lines):
        tail = ' Apart from %s, %s' % ('that rewrite' if len(sites) == 1 else 'those rewrites', _PR_REWRITE_TAIL)
    else:
        tail = ' T' + _PR_REWRITE_TAIL[1:]
    if not located:
        return '**What to do:** rewrite each route registered dynamically' + _PR_REWRITE_DONE + tail
    more = len(sites) - 1
    return '**What to do:** rewrite the route registered dynamically at %s%s%s%s' % (
        _pr_where('%s:%d' % located[0], repository, commit),
        ' and %d other line%s' % (more, '' if more == 1 else 's') if more else '', _PR_REWRITE_DONE, tail)


# ---------- the extension adapter: the customer's coverage route (the Director, 18 and 20 Oct 2026) ----------
# A check refuses `<ext>.init_app(app)` for an extension whose init_app the reader does not know:
# `app_object_escape (<module>, <line>, call_argument <ext>.init_app)`. No declaration field admits that call, so the
# customer's next step is coverage, not a change to their code or declaration. The verdict then carries
# `detail.coverage` (`extension_adapter_step`): the receiver, the library it comes from (the refused module's own import
# lines, followed one hop into a repository module that constructs it; read by `ast`, never run), its path:line, the
# guide's section, `request` (the one "Request coverage for <library>" sentence) and a `coverage_gap` feedback note
# pre-filled from the fixed text below for the customer's agent to complete. The note's `coverage` object carries what
# Symbolia needs to build the coverage (the Director, 20 Oct 2026: coverage is request-based): the library's package
# index name and the version the runner's record pins, each refused call and its construction as names only (never a
# literal) with their path:line, and the refusal reason; `formal_model` stays null for the agent to fill. The summary
# and the pull request comment carry one "Request coverage" line (`adapter_line`). Nothing here changes a reading: the
# extension stays refused until Symbolia ships an adapter, read from the library's source.
EXTENSION_ADAPTER = 'extension_adapter'
ADAPTER_SECTION = 'Extension adapter'
ADAPTER_GUIDE = 'skills/assure/references/feedback.md'
ADAPTER_ROUTE = 'POST /v1/feedback'
_ADAPTER_REASON = re.compile(r'app_object_escape \(([A-Za-z_][A-Za-z0-9_.]{0,199}), ([1-9][0-9]{0,6}), '
                             r'call_argument (?:([A-Za-z_][A-Za-z0-9_]{0,63}(?:\.[A-Za-z_][A-Za-z0-9_]{0,63}){0,3})'
                             r'\.init_app|([A-Z][A-Za-z0-9_]{0,63}))\)')
MAX_ADAPTER_MORE = 8
_ADAPTER_MODULE = re.compile(r'[A-Za-z_][A-Za-z0-9_]{0,63}(?:\.[A-Za-z_][A-Za-z0-9_]{0,63}){0,7}')
_ADAPTER_AT = re.compile(r'(%s):([1-9][0-9]{0,6})' % REPO_PATH_RE.pattern)
_ADAPTER_SOURCE_BYTES = 1 << 20
# the bounds of the feedback route's `coverage` object (serve/feedback.py COVERAGE_*; the serving path never imports it)
_ADAPTER_CALLS = 4
_ADAPTER_CALL_BYTES = 128
_ADAPTER_AT_BYTES = 160
_ADAPTER_REASON_BYTES = 320
_ADAPTER_ARGS = 8
_ADAPTER_PACKAGE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}')
_ADAPTER_CALL_AT = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}(?:/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}){0,15}:[1-9][0-9]{0,6}')
_ADAPTER_VERSION = re.compile(r'[0-9][0-9A-Za-z.+!-]{0,63}')
_ADAPTER_PIN = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*===?\s*([0-9][0-9A-Za-z.+!-]{0,63})'
                          r'\s*(?:[;#].*)?$', re.M)
_ADAPTER_LOCK = re.compile(r'^name\s*=\s*"([^"]+)"\s*\nversion\s*=\s*"([^"]+)"\s*$', re.M)
_ADAPTER_DEPENDENCY = re.compile(r'(?i)(?:^|/)(?:requirements[^/]*\.(?:txt|in)|constraints[^/]*\.txt|poetry\.lock|uv\.lock)$')
LIBRARY_VERSIONS = 'raw/LIBRARY-VERSIONS.json'
ADAPTER_TEXT = ('Coverage request: %(receiver)s (%(library)s) at %(at)s.\n'
                'Library: %(package)s %(version)s, source <package index link>, '
                'init_app at <file:line in that version>.\n'
                'Registers: <one line per route or blueprint: METHODS /path (endpoint), guarded or unguarded>, or none.\n'
                'Hooks: <before_request, after_request, teardown, dispatch replaced, each with file:line>, or none.\n'
                'Identity: <every session, g or current_user read or write, with file:line>, or none.\n'
                'Active when: <the config key that turns init_app into a no-op, its default, and its value in your '
                'production configuration>, or always.')


def _import_origins(tree, name):
    """The absolute modules `name` is imported from or as, anywhere in the module."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            out |= {node.module for a in node.names if (a.asname or a.name) == name}
        elif isinstance(node, ast.Import):
            out |= {a.name if a.asname else a.name.split('.')[0] for a in node.names
                    if (a.asname or a.name.split('.')[0]) == name}
    return out


def _receiver_library(source, name):
    """The one module `name` comes from in `source`: imported as that name, or bound by a call of a name imported
    (`toolbar = DebugToolbarExtension()` names flask_debugtoolbar); None when none or more than one."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    found = _import_origins(tree, name)
    if not found:
        for node in ast.walk(tree):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] \
                if isinstance(node, ast.AnnAssign) else ()
            if not (any(isinstance(t, ast.Name) and t.id == name for t in targets)
                    and isinstance(node.value, ast.Call)):
                continue
            f = node.value.func
            while isinstance(f, ast.Attribute):
                f = f.value
            if isinstance(f, ast.Name):
                found |= _import_origins(tree, f.id)
    one = next(iter(found)) if len(found) == 1 else None
    return one if one is not None and _ADAPTER_MODULE.fullmatch(one) else None


def _dotted(node):
    """`a.b.c` of a Name or an Attribute chain of names, else None."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    return '.'.join([node.id] + parts[::-1])


def _call_text(call):
    """A call as names only: `toolbar.init_app(app)`, `UserManager(app, db, User)`; an argument that is not a name
    (a literal, an expression, a keyword) reads `...`, so no literal of the customer's source is ever carried."""
    func = _dotted(call.func)
    if func is None or not _ADAPTER_MODULE.fullmatch(func) or func.count('.') > 3:
        return None
    args = [_dotted(a) or '...' for a in call.args] + ['...' for _k in call.keywords]
    args = [a if a == '...' or (a.count('.') <= 3 and _ADAPTER_MODULE.fullmatch(a)) else '...' for a in args]
    text = '%s(%s)' % (func, ', '.join(args[:_ADAPTER_ARGS]))
    return text if len(text) <= _ADAPTER_CALL_BYTES else None


def _parse(source):
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def _call_at(source, line, receiver):
    """The text (`_call_text`) of the call of `receiver` (`toolbar.init_app`, `UserManager`) on `line`, else None."""
    tree = _parse(source)
    for node in ast.walk(tree) if tree is not None else ():
        if isinstance(node, ast.Call) and getattr(node, 'lineno', None) == line and _dotted(node.func) == receiver:
            return _call_text(node)
    return None


def _construction(source, name):
    """(call text, line) of the one `name = <call>` that binds `name` in `source` (`toolbar = DebugToolbarExtension()`),
    else None."""
    tree = _parse(source)
    found = []
    for node in ast.walk(tree) if tree is not None else ():
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] \
            if isinstance(node, ast.AnnAssign) else ()
        if any(isinstance(t, ast.Name) and t.id == name for t in targets) and isinstance(node.value, ast.Call):
            found.append(node)
    text = _call_text(found[0].value) if len(found) == 1 else None
    return (text, found[0].lineno) if text is not None else None


def package_name(module):
    """The package index name of a top-level import (`flask_debugtoolbar` is `flask-debugtoolbar`, the normalised form
    the index answers for Flask-DebugToolbar)."""
    return re.sub(r'[-_.]+', '-', module.split('.')[0]).lower()


def _pinned_version(files, package):
    """(version, source) the runner's record pins for `package` (raw/LIBRARY-VERSIONS.json; it records the libraries
    the checker reads), else the one exact pin a dependency file of the bundle gives (`name==X`, a lock's
    `[[package]]`; a direct API call may send them as repository files), else ('', None)."""
    files = files if isinstance(files, dict) else {}
    try:
        record = json.loads(bytes(files.get(LIBRARY_VERSIONS) or b'{}').decode('utf-8'))
    except (ValueError, TypeError, RecursionError):
        record = {}
    entry = record.get(package) if isinstance(record, dict) else None
    if isinstance(entry, dict) and isinstance(entry.get('version'), str) and _ADAPTER_VERSION.fullmatch(entry['version']):
        return entry['version'], LIBRARY_VERSIONS
    pins = set()
    for name in sorted(files):
        rel = name[len('raw/repository/'):] if isinstance(name, str) and name.startswith('raw/repository/') else None
        data = files[name] if rel is not None and _ADAPTER_DEPENDENCY.search(rel) else None
        if not isinstance(data, (bytes, bytearray)) or len(data) > _ADAPTER_SOURCE_BYTES:
            continue
        text = bytes(data).decode('utf-8', 'replace')
        for m in list(_ADAPTER_PIN.finditer(text)) + list(_ADAPTER_LOCK.finditer(text)):
            if package_name(m.group(1)) == package and _ADAPTER_VERSION.fullmatch(m.group(2)):
                pins.add((m.group(2), rel))
    versions = {v for v, _rel in pins}
    if len(versions) == 1:
        return next(iter(versions)), sorted(pins)[0][1]
    return '', None


def _repo_source(files, module):
    """(path, bytes) of the one repository file `module` names in the bundle `files` ({name: bytes}), else None."""
    rows = [{'path': n} for n in files] if isinstance(files, dict) else ()
    found = source_candidates(module, rows)
    path = next(iter(found)) if len(found) == 1 else None
    if path is None or not REPO_PATH_RE.fullmatch(path):
        return None
    data = files.get('raw/repository/' + path)
    if isinstance(data, str):
        data = data.encode('utf-8', 'replace')
    if not isinstance(data, (bytes, bytearray, memoryview)) or len(data) > _ADAPTER_SOURCE_BYTES:
        return None
    return path, bytes(data)


def extension_adapter_step(env, files):
    """The `extension_adapter` coverage step of a verdict whose refusal names an unknown extension's init_app, or None:
    {shape, section, guide, route, receiver, library, in_repository, at, template}. `library` is the module the
    receiver's name comes from in the refused module; when that module is a file of the bundle (`files`, {name: bytes};
    `cookiecutter`'s `my_flask_app.extensions`), the module its constructor comes from there, one hop, never more.
    `template` is a `coverage_gap` feedback note of fixed text for the agent to complete."""
    env = env if isinstance(env, dict) else {}
    m = env.get('machines') if isinstance(env.get('machines'), dict) else {}
    reasons = []
    for r in list(m.get('refused') or ()) + list(env.get('rows') or ()):
        reason = r.get('reason') if isinstance(r, dict) else None
        reason = reason.get('reason') if isinstance(reason, dict) else reason
        if isinstance(reason, str):
            reasons.append(reason[:_STRUCTURAL_REASON_CLIP])
    matches, seen = [], set()
    for r in reasons:
        for x in _ADAPTER_REASON.finditer(r):
            if (x.group(1), x.group(2)) not in seen:
                seen.add((x.group(1), x.group(2)))
                matches.append(x)
    if not matches:
        return None
    # a receiver whose constructor no library import names (the app's own `Config.init_app`) is the app's own code,
    # not an extension: its line keeps the summary's own next step
    steps = [e for e in (_adapter_entry(x, files) for x in matches) if e['library'] is not None
             and not e['in_repository']][:MAX_ADAPTER_MORE + 1]
    if not steps:
        return None
    first = steps[0]
    package = package_name(first['library'])
    version, version_source = _pinned_version(files, package)
    words = {'receiver': first['receiver'], 'library': first['library'] or '<library>',
             'at': first['at'] or first['module_line'], 'package': package,
             'version': version or '<exact version, from your dependency file>'}
    calls = [c for e in steps if e['library'] == first['library'] for c in e['calls']]
    check_id = env.get('check_id') if isinstance(env.get('check_id'), str) and re.fullmatch(
        r'[0-9a-f]{32}', env['check_id']) else None
    profile = env.get('profile') if isinstance(env.get('profile'), str) else 'python-auth-declared-model'
    step = {'shape': EXTENSION_ADAPTER, 'section': ADAPTER_SECTION, 'guide': ADAPTER_GUIDE, 'route': ADAPTER_ROUTE,
            'receiver': first['receiver'], 'library': first['library'], 'in_repository': first['in_repository'],
            'at': first['at'], 'package': package, 'version': version, 'version_source': version_source,
            'more': [{k: e[k] for k in ('receiver', 'library', 'in_repository', 'at')} for e in steps[1:]],
            'template': {'kind': 'coverage_gap', 'check_id': check_id, 'profile': profile,
                         'package': {'name': package, 'version': version},
                         'text': ADAPTER_TEXT % words, 'consent_follow_up': False}}
    if calls and _ADAPTER_PACKAGE.fullmatch(package):     # the route's closed `coverage` object; else the text alone
        step['template']['coverage'] = {'library': {'name': package, 'version': version},
                                        'calls': calls[:_ADAPTER_CALLS],
                                        'reason': first['reason'][:_ADAPTER_REASON_BYTES], 'formal_model': None}
    step['request'] = adapter_line(step)
    return step


def _adapter_entry(match, files):
    """{receiver, library, in_repository, at, module_line} of one refused extension call: `<ext>.init_app(app)`, or a
    constructor that takes the app (`UserManager(app, db, User)`)."""
    module, line, ext, ctor = match.group(1), int(match.group(2)), match.group(3), match.group(4)
    head = (ext or ctor).split('.')[0]
    refused = _repo_source(files, module)
    library = _receiver_library(refused[1], head) if refused is not None else None
    in_repository = False
    built = _construction(refused[1], head) if refused is not None and ext else None
    built_at = refused[0] if built is not None else None
    if library is not None and _repo_source(files, library) is not None:
        hop_source = _repo_source(files, library)
        hop = _receiver_library(hop_source[1], head)
        in_repository = hop is None or _repo_source(files, hop) is not None
        library = hop if hop is not None else library
        if built is None and ext:
            built, built_at = _construction(hop_source[1], head), hop_source[0]
    at = '%s:%d' % (refused[0], line) if refused is not None else None
    receiver = '%s.init_app' % ext if ext else ctor
    calls = []
    if at is not None:              # the refused call, then the construction of its receiver: names only, never a literal
        calls.append({'call': _call_at(refused[1], line, receiver) or ('%s(app)' % receiver), 'at': at})
    if built is not None:
        calls.append({'call': built[0], 'at': '%s:%d' % (built_at, built[1])})
    calls = [c for c in calls if len(c['call']) <= _ADAPTER_CALL_BYTES and len(c['at']) <= _ADAPTER_AT_BYTES
             and _ADAPTER_CALL_AT.fullmatch(c['at']) and '/../' not in '/%s/' % c['at'].rsplit(':', 1)[0]
             and '/./' not in '/%s/' % c['at'].rsplit(':', 1)[0]]
    return {'receiver': '%s.init_app' % ext if ext else '%s(app)' % ctor, 'library': library,
            'in_repository': in_repository, 'at': at, 'module_line': 'module %s line %d' % (module, line),
            'calls': calls, 'reason': match.group(0)}


def adapter_step(envelope):
    """The verdict's stored `detail.coverage` when it is an extension_adapter step, else None."""
    d = envelope.get('detail') if isinstance(envelope, dict) else None
    step = d.get('coverage') if isinstance(d, dict) else None
    return step if isinstance(step, dict) and step.get('shape') == EXTENSION_ADAPTER else None


def _pr_config_next_step(envelope):
    """A conditional config step before coverage, using only located, external extension metadata.
    A module name does not establish its constructor, version or runtime value; the customer must review the fact.
    Unreadable metadata and other libraries keep their existing next step."""
    step = adapter_step(envelope)
    if step is None or envelope.get('profile') != 'python-auth-declared-model':
        return None
    more = step.get('more') if isinstance(step.get('more'), list) else []
    for entry in [step] + more[:MAX_ADAPTER_MORE]:
        if not isinstance(entry, dict) or entry.get('in_repository') is not False:
            continue
        library, receiver, at = entry.get('library'), entry.get('receiver'), entry.get('at')
        if library not in ('flask_debugtoolbar', 'flask_caching'):
            continue
        if not isinstance(receiver, str) or not (
                len(receiver) <= 300 and _ADAPTER_MODULE.fullmatch(receiver) and receiver.endswith('.init_app')
                or re.fullmatch(r'[A-Z][A-Za-z0-9_]{0,63}\(app\)', receiver)):
            continue
        if not isinstance(at, str) or len(at) > _ADAPTER_AT_BYTES or not _ADAPTER_AT.fullmatch(at) \
                or any(part in ('.', '..') for part in at.rsplit(':', 1)[0].split('/')):
            continue
        fact = ('If the debug toolbar is off where this check runs, state `DEBUG_TB_ENABLED=false`'
                if library == 'flask_debugtoolbar' else
                'If this call uses a supported built-in cache backend where this check runs, state its actual '
                '`CACHE_TYPE` value')
        return ('**What to do:** %s in `config_surfaces` in `.assure/declaration.json` for %s at %s; '
                'review the stated fact and rerun. This fact is stated by you, not observed by Assure. '
                'Other refusals may remain. See [Declared hand-offs and config values]('
                'https://github.com/Symbolia-Assurance/assure-action/blob/main/docs/'
                'EXTEND-COVERAGE.md#declared-hand-offs-and-config-values).') % (fact, esc(receiver), esc(at))
    return None


def adapter_line(step):
    """The one "Request coverage for <library>" sentence of an extension_adapter step, from its closed fields only: the
    API's `detail.coverage.request`, and the line of the job summary and of the pull request comment (#5269: one
    sentence per surface, within `CAP` so no surface clips it)."""
    receiver = step.get('receiver') if isinstance(step.get('receiver'), str) and re.fullmatch(
        r'[A-Za-z_][A-Za-z0-9_.]{0,300}', step['receiver']) else 'this extension\'s init_app'
    library = step.get('library') if isinstance(step.get('library'), str) and _ADAPTER_MODULE.fullmatch(
        step['library']) else None
    at = step.get('at') if isinstance(step.get('at'), str) and _ADAPTER_AT.fullmatch(step['at']) else None
    more = step.get('more') if isinstance(step.get('more'), list) else []
    others = (' (and %d more, in detail.coverage.more)' % len(more)) if more else ''
    package = step.get('package') if isinstance(step.get('package'), str) and _ADAPTER_MODULE.fullmatch(
        step['package'].replace('-', '_')) else package_name(library) if library else 'this extension'
    head = 'Request coverage for %s: Assure does not read what %s registers yet%s%s' % (
        package, receiver, ', at %s' % at if at else '', others)
    tail = ('; your agent can send the request pre-filled under detail.coverage.template with %s after it asks you'
            % ADAPTER_ROUTE)
    for line in ('%s, and no declaration field admits it%s (%s section, %s).' % (head, tail, ADAPTER_SECTION,
                                                                                 ADAPTER_GUIDE),
                 '%s, and no declaration field admits it%s (%s section).' % (head, tail, ADAPTER_SECTION),
                 '%s%s (%s section).' % (head, tail, ADAPTER_SECTION)):
        if len(line) <= CAP:
            return line
    return line


def _pr_unread(env, kinds=None):
    """[(what, 'path:line')] for the lines a refused check names as unread (`machines.refused` reasons, then the rows'
    reasons), each module resolved to the one repository file the manifest holds for it (`source_candidates`; none or
    several: that line is skipped, never guessed); `what` is the source text when it is a plain dotted name, else
    None. At most MAX_PR_UNREAD + 1 (the comment says how many more), deduplicated, in order. With `kinds` (#6238),
    only the `machines.refused` reasons are read and only the lines whose refusal class is in `kinds`."""
    m = _machines(env)
    reasons = [r.get('reason') for r in (m['refused'] if m is not None else ()) if isinstance(r, dict)]
    reasons += [r.get('reason') for r in _rows(env)] if kinds is None else []
    files = (env.get('input') or {}).get('files') if isinstance(env.get('input'), dict) else None
    out = []
    for reason in reasons:
        if not isinstance(reason, str):
            continue
        for x in _PR_UNREAD_GUARD.finditer(reason[:_STRUCTURAL_REASON_CLIP]):     # note 5: a refused guard's line
            what, kind, path, line = x.groups()
            item = (what, '%s:%s' % (path, line))
            if kinds is not None and kind not in kinds:
                continue
            if _PR_LOCATOR.fullmatch(item[1]) and item not in out:
                out.append(item)
        for x in _PR_UNREAD.finditer(reason[:_STRUCTURAL_REASON_CLIP]):
            kind, source, line, what = (g.strip() for g in x.groups())
            if kinds is not None and kind not in kinds:
                continue
            if '/' in source:
                path = source if REPO_PATH_RE.fullmatch(source) else None
            else:
                found = source_candidates(source, files)
                path = next(iter(found)) if len(found) == 1 else None
            if path is None or not _PR_LOCATOR.fullmatch('%s:%s' % (path, line)):
                continue
            item = (what if _PR_UNREAD_WHAT.fullmatch(what) else None, '%s:%s' % (path, line))
            if item not in out:
                out.append(item)
    return out


def _pr_unread_words(unread, where=None):
    """'Assure could not read <what> at <where>[, ... and ...], so it decided no rule in this change.': plain text
    (the proof tree) when `where` is None, else Markdown with each `what` a code span (`_PR_UNREAD_WHAT` admits no
    character Markdown reads) and each locator rendered by `where` (a link or code span, `_pr_where`)."""
    return 'Assure could not read %s, so it decided no rule in this change.' % _pr_unread_parts(unread, where)


def _pr_unread_parts(unread, where=None):
    """'<what> at <where>[, ... and ...]', the unread lines `_pr_unread_words` names."""
    code = where is not None
    where = where or (lambda loc: loc)
    parts = [('%s at %s' % ('`%s`' % w if code else w, where(loc)) if w else where(loc))
             for w, loc in unread[:MAX_PR_UNREAD]]
    if len(unread) > MAX_PR_UNREAD:
        parts.append('other lines')     # a count would be a floor: the checker bounds the reasons it reports
    return parts[0] if len(parts) == 1 else '%s and %s' % (', '.join(parts[:-1]), parts[-1])


def pr_reading(envelope):
    """The comment's reading (issue #2189), decided from the sets the job summary decides from: `red_findings` (the
    obligation readings on machines that were read, then the requirement rows), the read set, `could_not_look`, `a0`
    and `outcome`. Returns {no_reading, red, broken, deviations, others, holds, unchecked}:
    - no_reading: None, or the summary's words for why there is no reading (`gate_stopped`: "No reading: input integrity";
      an outcome that is not `verdict`: the lines a refusal names as unread when it names any (issue #3146,
      `_pr_unread`), else "No verdicts"; nothing could be read: "Could not look");
    - unread: those lines, [(what, 'path:line')], for the comment to link; empty otherwise;
    - red: `red_findings(envelope)`, unchanged; every red finding is in exactly one of broken, deviations (those
      marked red) and others, so their counts add up to len(red);
    - broken: the 'disproven' findings whose reading is not `deviates` (a deviation is never called broken);
    - deviations: every `deviates` reading on a machine that was read, as (item, red);
    - others: the 'not_proven', 'strict' and 'chosen' findings, as (kind, item);
    - stops: {kind: count} of the findings that bind the exit (`binding_reason`) and are not broken rules, by kind
      ('deviates', 'not_proven', 'strict', 'chosen'); loose: the deviations and others that do not bind, so the
      deviations and others count sum(stops) + loose, none in both;
    - holds: the requirement rows that plainly hold, then the `holds` readings on read machines no requirement row
      names, each {label, name, checked} (`_pr_label`, `_pr_checked`); S2-1: a row that holds on an assumed grade
      (`assumed_grades`) is in neither list, the conditional section carries it as it carries such an obligation;
    - unchecked: every other requirement row and reading, vacuous ones included (never shown as holds), and a reading
      the checker kept on a refused machine as not observed, each {label, name, requirement, words}: the plain
      sentence for its reason class (`_pr_unchecked_words`), None when `unread` is the reason for all of them."""
    env = envelope if isinstance(envelope, dict) else {}
    by_id, by_ob = _pr_requirements(env)
    red = red_findings(env)
    read = _read_set(env)
    broken, others, red_dev = [], [], set()
    stops, loose = {}, 0
    shown_reqs, shown_rows, shown_ids = set(), set(), set()
    assumed = [r for r in decided_rows(env) if r.get('status') in ASSUMED_GRADES]
    for f in red:
        kind, ob_id, row = f
        binds = binding_reason(env, f) is not None
        deviates = kind == 'disproven' and isinstance(row, dict) and row.get('status') == 'deviates'
        if kind != 'disproven' or deviates:
            if binds:
                stops['deviates' if deviates else kind] = stops.get('deviates' if deviates else kind, 0) + 1
            elif not deviates:
                loose += 1
        item = _pr_item(env, f, by_id, by_ob)
        if item['requirement'] is not None:
            shown_reqs.add(item['requirement'])
        if isinstance(row, dict) and row.get('requirement') is None:
            shown_rows.add((row.get('machine'), row.get('id')))
        if kind in ('not_proven', 'strict'):
            shown_ids.add(ob_id)
        if kind == 'disproven' and isinstance(row, dict) and row.get('status') == 'deviates':
            red_dev.add((row.get('machine'), row.get('id')))
        elif kind == 'disproven':
            item['basis_clause'] = basis_clause(row)
            if isinstance(row, dict) and row.get('status') in ASSUMED_DISPROVEN:
                item['conditional_grade'] = row['status']
                witness = witness_words(env, row) or row.get('reason')
                if witness:
                    item['what'] = witness
                # rule 2 (SERIES 2 mend 2): the lines beneath its grade: its requirement row's (every obligation
                # it matched), else its own reading's
                item['assumes'] = assumption_lines(by_id.get(item['requirement'])
                                                   if item['requirement'] is not None else row)
            broken.append(item)
        else:
            others.append((kind, item))
    obligations = [r for r in _obligation_rows(env) if not is_machine_refusal(r)]
    deviations = []
    for r in obligations:
        if r.get('status') == 'deviates' and r.get('machine') in read and not turned(r):
            key = (r.get('machine'), r.get('id'))
            item = _pr_item(env, ('disproven', r.get('id'), r), by_id, by_ob)
            item['objects'] = top_objects(row_objects(env, r))     # issue #3221: the objects, most roles first
            shown_rows.add(key)
            if item['requirement'] is not None:
                shown_reqs.add(item['requirement'])
            deviations.append((item, key in red_dev))
            loose += key not in red_dev
    holds, unchecked = [], []
    spent_rows = _pr_spent_rows(env)
    # issue #3146: when the check could not read a named line, that line is the reason for every rule; no rule's
    # wording is blamed
    unread = _pr_unread(env) if env.get('a0') is None and env.get('outcome') != 'verdict' else []
    # refs #4503: the rows the Add coverage line counts, by the same predicate and labels (`coverage_rows`)
    counted = coverage_rows(env)
    counted_reqs = {rid for rid, _, _ in counted if rid is not None}
    counted_obs = {key for _, key, _ in counted if key is not None}
    for r in requirement_rows(env) or ():
        if r.get('id') in shown_reqs:
            continue
        shown_reqs.add(r.get('id'))
        if r.get('state') == 'holds' and assumed_grades(r):
            continue    # S2-1: the conditional section carries it, as it carries an assumed-grade obligation (below)
        lab, name = _pr_label(env, r, None)
        if r.get('state') == 'holds':
            holds.append({'label': lab, 'name': name, 'checked': _pr_checked(env, r, None), 'requirement': r.get('id'),
                          'basis_clause': pr_holds_basis_clause(_basis_accounting_rows(env, r)),
                          **({'mapped': True} if name and _checked_as(r) else {}),
                          **_limits_members(_basis_accounting_rows(env, r)),
                          **_held_item(_basis_accounting_rows(env, r))})
        else:
            # issue #4626: an empty domain (issue #1292) says there is nothing to check, never its coverage class
            cls = 'vacuous' if empty_domain_requirement(r, env) is not None else r.get('reason_class')
            words = None if unread else _pr_unchecked_words(env, cls, r.get('id') in counted_reqs,
                                                            paid=_pr_paid_row(env, r))
            if cls == 'needs_intent' and not unread:
                words = _pr_pg_intent_words(env, _pr_matched_rows(env, r)) or words
            scope = _pr_scope_words(env, r)         # note 3: written for another check, apart from no method yet
            if scope is not None:
                words = scope
            if spent_rows and _pr_unread_row(r):    # the Director, 14 Oct 2026: the spent balance left it unread
                words = PR_SPENT_ROW if words is None else words + '; ' + PR_SPENT_ROW
            if words is not None:                   # codex-conflicts 4363: a served premise stays on the row
                words = _with_premise(words, [r] + _pr_matched_rows(env, r))
            unchecked.append({'label': lab, 'name': name, 'requirement': r.get('id'), 'words': words,
                              'cls': r.get('reason_class'), **({'mapped': True} if name and _checked_as(r) else {})})
    for r in obligations:
        key = (r.get('machine'), r.get('id'))
        if key in shown_rows or r.get('id') in shown_ids:
            continue
        req = by_ob.get(key)
        if req is not None and req.get('id') in shown_reqs:
            continue                                   # its requirement row is listed already
        lab, name = _pr_label(env, None, r)
        ids = {'machine': _clip(r.get('machine')) if _pr_shows_machine(env) and r.get('machine') else None,
               'id': _clip(r.get('id'))}            # issue #3221: for grouping rows and naming their machine
        if kept_on_refused(env, r):
            unchecked.append(dict(ids, label=lab, name=name, requirement=None, cls=KEPT_READ_AS,
                                  words='%s (machine %s was not read)' % (
                                      _pr_unchecked_words(env, KEPT_READ_AS, key in counted_obs),
                                      _clip(r.get('machine'))),
                                  coverage=True))      # issue #3150: a machine left unread is always said
        elif r.get('machine') not in read:
            intent = _pr_pg_intent_words(env, [r])
            if intent:
                unchecked.append(dict(ids, label=lab, name=name, requirement=None, cls='needs_intent',
                                      words='machine not read; ' + intent, coverage=True))
            continue                                   # the intent step never asserts a machine was read
        elif r.get('status') in ASSUMED_GRADES and not turned(r):
            continue  # The conditional section carries the evidence and closer.
        elif r.get('status') == 'holds':
            holds.append(dict(ids, label=lab, name=name, checked=_pr_checked(env, None, r), requirement=None,
                              basis_clause=pr_holds_basis_clause([r]), **_limits_members([r]), **_held_item([r])))
        else:
            cls = _pr_reason_class(env, r)
            express_work = r.get('reason') if (r.get('id') in ('EXPRESS-AUTH-1', 'NEXTJS-AUTH-1') and r.get('act')
                                               and r.get('word') == 'not_established') else None
            said = 'vacuous' if _empty_domain(r, env) else cls      # issue #4626: an empty domain, nothing to check
            unchecked.append(dict(ids, label=lab, name=name, requirement=None, cls=cls,
                                  words=None if unread else _with_premise(express_work or _pr_pg_intent_words(env, [r]) or
                                              _pr_unchecked_words(env, said, key in counted_obs, row=r),  # STEP-WORDS-1
                                              [r]),     # codex-conflicts 4363
                                  # STATUS-TRUTH-1: a rule not built asks nothing of anyone, as missing_method did;
                                  # part_unread is listed, since the customer's own files may decide it
                                  quiet=cls in ('vacuous', NOT_BUILT, NOT_FOOTED) or CLASS_OWNERS.get(cls) == 'symbolia'))
    if gate_stopped(env):
        no_reading = ('No reading: input integrity. The input integrity gate stopped the check, so no rule was read: '
                      '%s' % _clip(env.get('a0')))
    elif env.get('outcome') != 'verdict' and unread:
        no_reading = _pr_unread_words(unread)       # issue #3146: the line it could not read
    elif env.get('outcome') != 'verdict' and (review := _express_review(env)) is not None:
        no_reading = review['reason']
    elif env.get('outcome') != 'verdict':
        no_reading = ('No verdicts: none of the readings is a verdict that checked something, so no rule was read; '
                      'a vacuous reading only says a domain was empty.')
    elif could_not_look(env):
        no_reading = 'Could not look: %s.' % _could_not_look_words(env)
    else:
        no_reading = None
    return {'no_reading': no_reading, 'red': red, 'broken': broken, 'deviations': deviations, 'others': others,
            'holds': holds, 'unchecked': unchecked, 'unread': unread,
            **({'assumed': assumed} if assumed else {}),
            'app_unread': bool(unread) and not read, 'stops': stops, 'loose': loose}


PR_STOPPED_HEAD = 'stopped by your policy'


def pr_heading(reading, setup=False):
    """'Assure: <n> rules broken by this change' ('no rule', '1 rule'), or 'Assure: no reading of this change' when
    the reading has none, then one count per other red kind and the deviations; the counts of broken, red deviations
    and other kinds add up to the red findings. F10: on a setup run (`setup`, the pull request adds Assure's own
    workflow) the rules are 'broken in your code': the change did not break them."""
    parts = []
    n = sum('conditional_grade' not in item for item in reading['broken'])
    if reading.get('app_unread'):
        return PR_UNREAD_HEAD                         # issue #3174: no machine read, the lines it could not read named
    if reading['no_reading'] is not None:
        parts.append(NO_READING_HEAD)
    if reading['no_reading'] is None and n == 0 and reading.get('stops'):
        parts.append(PR_STOPPED_HEAD)                 # the job is stopped and no rule is broken: said first
    if reading.get('assumed'):
        parts.append(_conditional_counts(reading['assumed']))
    if (reading['no_reading'] is None and not reading.get('assumed')) or n:
        parts.append('%s broken %s' % ('no rule' if n == 0 else _plural(n, 'rule', 'rules'),
                                       'in your code' if setup else 'by this change'))
    if reading['deviations']:
        parts.append(_plural(len(reading['deviations']), 'deviation', 'deviations'))
    for kind, words, _ in PR_OTHER_KINDS:
        k = len([1 for x, _ in reading['others'] if x == kind])
        if k:
            parts.append('%d %s' % (k, words))
    return 'Assure: ' + '; '.join(parts)


def _pr_item_text(item):
    """Mapped names have individually bounded parts; all other items retain their historical text and whole cap."""
    return _esc_line(item['name']) if item.get('mapped') else esc(item['text'])


def _pr_worded_text(item):
    """#5204: a bullet's rule as the other comment lines name it: an obligation with the profile's words is
    '<words> (<id> on M<n>)', its machine id plain (`_pr_plain_label`); any other item keeps `_pr_item_text`."""
    if item.get('name') and item.get('requirement') is None:
        return '%s (%s)' % (esc(item['name']), esc(item['label']))
    return _pr_item_text(item)


def _pr_bullet(item, label_what):
    line = '- **%s**' % _pr_worded_text(item)
    sub = []
    if item['what']:
        sub.append('  - %s: %s%s' % (label_what, esc(item['what']), ' (%s)' % esc(item['where'])
                                     if item['where'] else ''))
    elif item['where']:
        sub.append('  - Where: %s' % esc(item['where']))
    if item.get('escaped'):
        sub.append('  - Witness: %s' % item['escaped'])          # `_row_extra` is escaped and bounded already
    if item['fix']:
        sub.append('  - Fix: %s' % esc(item['fix']))
    return [line] + sub


# Issue #3149: the requirements file a quoted rule was read from, as the Action's `requirements` input names it: a
# relative path in the checkout ('.assure/requirements-auth.md'), segments of letters, digits, '_', '.', '-', none
# of them '.' or '..'.
_PR_REQ_SEGMENT = r'(?!\.\.?(?:/|$))[A-Za-z0-9_.][A-Za-z0-9_.-]{0,63}'
_PR_REQ_FILE = re.compile(r'(?:%s/){0,10}%s' % (_PR_REQ_SEGMENT, _PR_REQ_SEGMENT))


class _PrRequirementsSource(str):
    """A validated source label, distinct from the Action's raw off input."""


def pr_requirements_file(named, workspace=None):
    """The requirements file `named` (the Action's `requirements` input) as a path relative to the checkout, for the
    comment's quotes: a leading './' dropped, an absolute path inside `workspace` made relative to it; None when it is
    empty, 'none', outside the checkout or not a plain relative path (`_PR_REQ_FILE`). Never a guessed name. The
    in-memory source label preserves a real file named 'none' when the Action and renderer both validate it."""
    validated = type(named) is _PrRequirementsSource
    named = str(named or '').strip()
    if not named or (named == 'none' and not validated):
        return None
    if named.startswith('/'):
        root = str(workspace or '').strip().rstrip('/')
        if not root or not named.startswith(root + '/'):
            return None
        named = named[len(root) + 1:]
    while named.startswith('./'):
        named = named[2:]
    return _PrRequirementsSource(named) if _PR_REQ_FILE.fullmatch(named) else None


def _pr_broken(item, repository, commit, requirements_file=None, setup=False):
    """One broken rule: '### Broken: <name> (<id>)', what the change does with each locator (a link to the commit's
    blob when the repository and commit are known), the witness the summary shows, the requirement as quoted (with the
    file it was read from when `requirements_file` names one, issue #3149), the fix. F10: on a setup run (`setup`) it
    is what Assure found in your code, not what the change does."""
    name = _esc_line(item['name']) if item.get('mapped') else esc(item['name'])
    head = ('%s (%s)' % (name, esc(item['label'])) if item['name'] else esc(item['label']))
    clause = BASIS_JOIN + esc(item['basis_clause']) if item.get('basis_clause') else ''
    grade = label(item['conditional_grade']).capitalize() if 'conditional_grade' in item else 'Broken'
    out = ['### %s: %s%s' % (grade, head, '' if item.get('signout') or item['what'] else clause), '']
    where = ', '.join(_pr_where(x, repository, commit) for x in item['locators'])
    parts, lead = [], 'Found in your code' if setup else 'What this change does'
    if item.get('signout'):
        # codex-conflicts 4452: the regenerated sign-out finding keeps the served premise clause of the rows it rests on
        signout = _pr_signout_text(item['signout'], 0, code=True)
        extra = [esc(x) for x in item.get('premise') or () if x not in signout]
        parts.append('%s: %s%s.' % (lead, '; '.join([signout] + extra), clause))
    elif item['what']:
        parts.append('%s: %s%s.' % (lead, esc(str(item['what']).rstrip('.')), clause))
    if where:
        parts.append('Where: %s.' % where)
    if item.get('escaped'):
        parts.append('Witness: %s.' % str(item['escaped']).rstrip('.'))     # `_row_extra` is escaped already
    if parts:
        out += [' '.join(parts), '']
    if item['requirement'] is not None and item['sentence']:
        source = pr_requirements_file(requirements_file)
        out += ['> **%s**%s: %s' % (esc(item['requirement']), ' (`%s`)' % source if source else '',
                                    esc(item['sentence'])), '']
    if item.get('signout'):
        out += ['**Fix:** %s.' % _pr_signout_text(item['signout'], 1, code=True,
                                                 where=lambda loc: _pr_where(loc, repository, commit)), '']
    elif item.get('route') and item['route'].get('guard'):      # note 11: the role guard this route is missing
        r = item['route']
        at = ' (defined at %s)' % _pr_where(r['guard_at'], repository, commit) if r.get('guard_at') else ''
        view = ' (%s)' % ', '.join(_pr_where(x, repository, commit) for x in item['locators'][:1]) \
            if item['locators'] else ''
        also = ', as on %s' % esc(r['also'][0]) if r.get('also') else ''
        now = ('; it already turns away callers who have not signed in, but nothing on it requires the role %s'
               % esc(r['role'])) if r.get('signed_in') else ''
        out += ['**Fix:** Add `@%s`%s to the view for %s%s%s%s.' % (r['guard'], at, esc(r['route']), view, also, now),
                '']
    elif item['fix']:
        out += ['**Fix:** %s' % esc(item['fix']), '']
    return out


def _pr_rule(lab, name, mapped=False):
    shown = _esc_line(name) if mapped else esc(name)
    return '**%s** %s' % (esc(lab), shown) if name else '**%s**' % esc(lab)


def _pr_closing(env, commit, read=True, names=None):
    """The closing line: a static check that could not look says so; otherwise what Assure read (for a python-* profile the profile's own scope note, '... over <catalogue>:
    <what it reads>.'; else the machines read and not read when there is more than one or one was refused, else the
    inputs the profile lists), that it ran none of the app's code (python-* profiles, which read the repository's
    files), the profile and the commit. `names` (`_PrMachines`, issue #3221) names a machine the comment has not named
    yet."""
    names = names or (lambda m: m)
    words = None
    if _pr_static(env):
        for note in env.get('scope_notes') or ():
            m = _PR_SCOPE_READ.search(note) if isinstance(note, str) else None
            if m:
                words = esc(m.group(1).strip())
                break
    m = _machines(env)
    if words is None and m is not None and _pr_shows_machine(env):
        refused = [r.get('machine') for r in m['refused'] if isinstance(r, dict)]
        words = ('machines %s' % ', '.join(esc(names(x)) for x in m['read'])) if m['read'] else 'no machine'
        words += ('; it could not read %s' % ', '.join(esc(names(x)) for x in refused)) if refused else ''
    if words is None:
        words = 'the inputs the profile lists'
    profile = env.get('profile')
    profile = ('`%s`' % profile if isinstance(profile, str) and _PR_PROFILE.fullmatch(profile) else esc(profile))
    named = '`%s`' % commit[:7] if isinstance(commit, str) and _PR_COMMIT.fullmatch(commit) else (
        esc(commit[:12]) if commit else 'not named')
    # issue #3174: nothing was read, so nothing is claimed read; a static check that could not look says so (main)
    reading = ('Assure could not read this change.' if not read or (_pr_static(env) and could_not_look(env))
               else 'Assure read %s.' % words)
    return '%s%s Profile %s, commit %s.' % (
        reading, " It ran none of the app's code." if _pr_static(env) else '', profile, named)


# The Director, 14 Oct 2026: "after the $1 ends the comment says please buy credits or upgrade". Free credits are not
# purchasable (assure/pricing.py: paying begins at the USD 20 tier), so the line offers the Premium upgrade only.
PR_SPENT_WORDS = ('Your free starter balance for reading your requirements and writing reports is used up. '
                  'The checks above still run.')
PR_SPENT_UPGRADE = 'To keep Assure reading your own words, add prepaid credit on Pro:'   # with a link only (Pro on sale)
# a requirement line left unread because the shared free balance was spent (#2315's `requirements_compilation` block,
# status `refused` with refusal `allowance_exhausted`, on a verdict carrying the spent notice): said on its "Not
# checked yet" row
PR_SPENT_ROW = 'not read: your free balance for reading requirements is used up'
# serve/requirements_compiler.py CANDIDATE_CLASSES (issue #2544: never a grammar-refused row). render ships in the
# Action, which imports no API-side module, so this is a copy; tests/serving/test_spent_pr_comment_accept.py pins it
_PR_COMPILE_CANDIDATES = ('missing_method',)


def _spent_notice(up):
    """True when `upgrade` carries the server's spent notice (serve/api.py `_with_upgrade`, usage.SPENT_NOTICE) as one
    plain sentence: the same test `upgrade_markdown` applies before it prints the notice."""
    notice = up.get('notice') if isinstance(up, dict) else None
    return (isinstance(notice, str) and bool(notice.strip()) and not _CONTROL.search(notice) and len(notice) <= CAP
            and '://' not in notice and not _UPGRADE_URL.search(notice))


# Issue #6045 (the Director, 23 Oct 2026): a Free account whose credit is used up reads it at the top of the pull
# request comment, in one short sentence ("<what is used up>, upgrade to continue") with the account's Payment Link.
# The header then carries the comment's one link: the bottom upgrade line and every other upsell line leave that
# comment. Paid accounts and gifts carry no free `upgrade` url, so they never read a header.
PR_HEADER_BALANCE = ('**Reports and requirements translation used up.** This check ran, but the written report and '
                     'plain-language requirement reading need credit. Buy credit to continue.')
PR_HEADER_CREDIT = '**There is insufficient available credit for this check.**'
PR_HEADER_KEYLESS = '**The limit for checks without a key has been reached.**'
CREDIT_HEADERS = (PR_HEADER_BALANCE, PR_HEADER_CREDIT, PR_HEADER_KEYLESS)
PR_HEADER_STEP = 'Add prepaid credit in OpenPremise and run the check again.'
PR_OPENPREMISE_FOOTER = 'Learn more at [OpenPremise](https://openpremise.com).'
_PR_CREDIT_REFUSALS = frozenset({
    'credit_exhausted', 'insufficient_credit', 'credit_short',
})
_VERDICT_SCHEMA = 'assure.serve.verdict/v1'          # serve/envelope.py VERDICT_SCHEMA (render imports no serve module)


def credit_header(envelope):
    """The comment's credit notice, with navigation in the common footer."""
    env = envelope if isinstance(envelope, dict) else {}
    detail = env.get('detail') if isinstance(env.get('detail'), dict) else {}
    block = env.get('upgrade') if 'upgrade' in env else detail.get('upgrade')
    outcome = env.get('outcome')
    if outcome == 'keyless_cap' or detail.get('rule') == 'keyless_cap':
        return PR_HEADER_KEYLESS
    if isinstance(outcome, str) and outcome in _PR_CREDIT_REFUSALS:
        return PR_HEADER_CREDIT
    if env.get('schema') == _VERDICT_SCHEMA and _free_upgrade_url(block) is not None and _spent_notice(block):
        return PR_HEADER_BALANCE
    return None


def pr_spent_line(envelope):
    """The comment's one line for a free account whose shared once-only USD 1 is spent (`upgrade.notice`), or None:
    PR_SPENT_WORDS, then PR_SPENT_UPGRADE and `upgrade.url` as `<url>` only when that url is the server's own
    buy.stripe.com payment link (`_UPGRADE_URL`). None when the verdict carries no `upgrade` (a paid account, or a
    server with no payment link) or no notice (the balance is not spent), and for a gifted plan's block (its line
    starts GIFT_LINE_PREFIX; its notice names the plan's end, not a spent balance): a paid account's."""
    up = envelope.get('upgrade') if isinstance(envelope, dict) else None
    if not _spent_notice(up) or (isinstance(up.get('line'), str) and up['line'].startswith(GIFT_LINE_PREFIX)):
        return None
    url = up.get('url')
    if isinstance(url, str) and _UPGRADE_URL.fullmatch(url):
        return '%s %s <%s>' % (_esc_line(PR_SPENT_WORDS), _esc_line(PR_SPENT_UPGRADE), url)
    return _esc_line(PR_SPENT_WORDS)


# Issue #3219: the plan as a positive fact, read from the account's `GET /v1/usage` after the check (the ruling of 18
# Oct 2026: the plan and the check credit stay out of the verdict). The names follow serve/api.py GIFT_PLAN_NAMES; an
# unknown tier id is named by its id. On Premium and Pro (`hosted/tiers.json` `credit: null`, issue #2767) the free
# check credit does not bound checks, and at zero checks still run. REFUTATION-r1 MEDIUM-2: what
# `charged: true` means is said on those two plans only (CHARGED_WORDS_TIERS), the plans the customer docs name; a
# Symbolia internal account's charge rows are left out of `checks` (serve/meter.py `internal`, #2856), so any other
# tier's checks line gives the count alone. REFUTATION-r2 (#5688 MEDIUM-1): an account on Premium or Pro can carry
# the `internal` flag too, and `GET /v1/usage` does not say so, so CHECKS_PAID_LINE names that exception itself.
PLAN_NAMES = {'free': 'Free', 'usd_200': 'paid', 'enterprise': 'Enterprise', 'internal': 'Internal', 'pro': 'Pro',
              **RETIRED_PLAN_NAMES}
PLAN_LOG_LINE = 'Assure: plan %s (%s)'
PLAN_LINE = 'Plan: %s (%s).'
CHECKS_FREE_LINE = 'Checks: %d on this account; check credit USD %.4f of USD %.2f left.'
CHECKS_PAID_LINE = ('Checks: %d on this account; on this plan, `charged: true` means this check is counted in '
                    'these checks, except on a Symbolia internal account, whose checks are not counted here. The free '
                    'check credit does not limit checks on this plan: at zero, checks still run.')
CHECKS_COUNT_LINE = 'Checks: %d on this account.'
CHARGED_WORDS_TIERS = ('usd_20', 'usd_200')
_PLAN_ID = re.compile(r'[a-z0-9_]{1,32}')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def plan_of(usage_doc):
    """Issue #3219: (name, tier id) of a `GET /v1/usage` document's `tier` (the server's `Keys.tier`), or None (no
    document, or a server whose document names no tier)."""
    tier = usage_doc.get('tier') if isinstance(usage_doc, dict) else None
    if not isinstance(tier, str) or not _PLAN_ID.fullmatch(tier):
        return None
    return PLAN_NAMES.get(tier, tier), tier


def _checks_of(usage_doc):
    n = usage_doc.get('checks')
    return n if isinstance(n, int) and not isinstance(n, bool) and n >= 0 else None


def plan_log_lines(usage_doc):
    """Issue #3219: ["Assure: plan Premium (usd_20)"], or [] (`plan_of`). On the free plan the check credit line
    follows it, "Assure: Checks: N on this account; check credit USD C of USD S left.", when the document counts checks
    and states the credit: in the log and the comment footer (`footer_plan_lines`), not the summary, so a free API run's
    summary still equals the local one."""
    plan = plan_of(usage_doc)
    if plan is None:
        return []
    credit = _free_credit_line(usage_doc) if plan[1] == 'free' else None
    return [PLAN_LOG_LINE % plan] + (['Assure: ' + credit] if credit is not None else [])


def _free_credit_line(usage_doc):
    """CHECKS_FREE_LINE for a document that counts checks and states the credit and its start, else None."""
    n, limits = _checks_of(usage_doc), usage_doc.get('limits')
    credit = usage_doc.get('credit_usd')
    start = limits.get('starting_credit_usd') if isinstance(limits, dict) else None
    if n is None or not _num(credit) or not _num(start):
        return None
    return CHECKS_FREE_LINE % (n, credit, start)


def plan_lines(usage_doc):
    """Issue #3219: on a tier other than free, the plan line, then the checks line (when the document counts checks),
    for the job summary and the comment footer: on Premium and Pro (CHARGED_WORDS_TIERS) it says what `charged: true`
    means there, on any other tier it gives the count alone. [] on the free plan (`plan_log_lines` states it in the
    log) and when `plan_of` is None."""
    plan = plan_of(usage_doc)
    if plan is None or plan[1] == 'free':
        return []
    n = _checks_of(usage_doc)
    line = CHECKS_PAID_LINE if plan[1] in CHARGED_WORDS_TIERS else CHECKS_COUNT_LINE
    return [PLAN_LINE % plan] + ([line % n] if n is not None else [])


def footer_plan_lines(usage_doc):
    """Render the account's check count and current plan words for a pull request."""
    plan = plan_of(usage_doc)
    lines = [PLAN_LINE % plan] if plan is not None and plan[1] in ('free', 'pro', 'enterprise', 'internal') else []
    if plan is not None and plan[1] == 'free':
        credit = _free_credit_line(usage_doc)
        if credit is not None:
            return lines + [credit]
    count = _checks_of(usage_doc) if isinstance(usage_doc, dict) else None
    return lines + ([CHECKS_COUNT_LINE % count] if count is not None else [])


# Issue #4576 (launch, conversion; the Director, 18 Oct 2026, "conversion mechanisms front and centre"): one fixed
# template line, never model text, for every free account's comment from its first run. The link is the server's own
# upgrade url (serve/api.py `upgrade_for`: the Payment Link with the account's `client_reference_id`). The comment
# footer appends the line through `free_upgrade_line`, so the words live here only. PLAN-GATES-OUT-1 (the Director,
# 29 Nov 2026: the hosted service returns what a self-hosted core returns, on every plan): the line said the proof tree
# was on Pro; every plan reads the tree, so it says what the link does, the words of serve/api.py UPGRADE_LINE.
FREE_UPGRADE_WORDS = 'Add prepaid credit to this account here:'
# serve/api.py GIFT_LINE's fixed start: a gifted Premium or Pro plan receives no Free promotion.
# A complete ending-gift block has its separate renewal notice and link. Render ships in the Action without the API;
# a test holds this prefix equal to the producer's.
GIFT_LINE_PREFIX = 'To keep it, upgrade at '


def _comment_upgrade_markdown(envelope):
    """A gift comment carries its complete renewal notice; Free blocks keep their summary validation."""
    up = envelope.get('upgrade') if isinstance(envelope, dict) else None
    if isinstance(up, dict) and isinstance(up.get('line'), str) and up['line'].startswith(GIFT_LINE_PREFIX):
        notice, url = up.get('notice'), up.get('url')
        if not (isinstance(notice, str) and notice.strip() and not _CONTROL.search(notice)
                and len(notice) <= CAP and '://' not in notice and not _UPGRADE_URL.search(notice)
                and isinstance(url, str) and up['line'] == GIFT_LINE_PREFIX + url):
            return ''
    return upgrade_markdown(envelope).rstrip('\n')


def _free_upgrade_url(block):
    """The upgrade url of a free account's `upgrade` block ({url, line} from `upgrade_for`), or None: a url that is the
    server's buy.stripe.com link (`_UPGRADE_URL`) on a block whose line is not a gifted plan's."""
    if not isinstance(block, dict):
        return None
    url, line = block.get('url'), block.get('line')
    if not (isinstance(url, str) and _UPGRADE_URL.fullmatch(url)):
        return None
    if isinstance(line, str) and line.startswith(GIFT_LINE_PREFIX):
        return None
    return url


# The footer reads the account from the server's `upgrade` block (`_free_upgrade_url`): a free account carries
# `upgrade_for`'s; a paid account none, but a gifted plan in its last 30 days carries `gift_upgrade_for`'s, read as paid.
# Launch scope (the Director, 12081, MUST item 3: readable and converting): every free comment ends with this sentence,
# then the upgrade line: the server's own (`upgrade.line`, escaped as the summary prints it); a malformed line prints
# no closing link (#4577's pin). Paid accounts and gifts read neither Free-promotion line (`_free_upgrade_url`, #4611);
# a complete ending-gift block can instead carry its separate renewal notice and link.
PR_VERIFY_MORE = 'Verify more of your requirements.'



def premium_case_line(envelope, decided):
    """The comment's grounded additional-checks line, omitted without evidence.

    The check must have read this app. Live-looking row metadata alone cannot
    promise a decision after input refusal or a no-verdict outcome.
    """
    env = envelope if isinstance(envelope, dict) else {}
    return additional_checks_line(env) if decided else None


def pr_verify_more(envelope):
    """['', PR_VERIFY_MORE, '', <the upgrade line>] for a verdict or failure envelope carrying a free account's
    `upgrade` block (at the top, or in a failure's `detail`), else []."""
    env = envelope if isinstance(envelope, dict) else {}
    block = env.get('upgrade')
    url = _free_upgrade_url(block)
    if url is None and 'upgrade' not in env and isinstance(env.get('detail'), dict):   # a malformed top-level block wins (#4577)
        block = env['detail'].get('upgrade')
        url = _free_upgrade_url(block)
    if url is None:
        return []
    line = block.get('line')
    words = line[:-len(url)].rstrip() if isinstance(line, str) and line.endswith(' ' + url) else ''
    if not words or _CONTROL.search(words) or len(words) > CAP or '://' in words:
        return []           # #4577's pin: render's own checks on `upgrade` hold; a malformed line prints no price
    return ['', PR_VERIFY_MORE, '', '%s <%s>' % (_esc_line(words), url)]


def free_upgrade_line(envelope):
    """'Add prepaid credit to this account here: <url>' (FREE_UPGRADE_WORDS) for a verdict or failure envelope that
    carries a free account's `upgrade` block (at the top, or in a failure's `detail`), else None: a paid account
    (no block), a gifted plan, a url that is not the server's payment link. One fixed line for the PR comment and the
    readable report alike (issue #4576's `premium_tree_line`, renamed by PLAN-GATES-OUT-1 with its words)."""
    env = envelope if isinstance(envelope, dict) else {}
    url = _free_upgrade_url(env.get('upgrade'))
    if url is None and isinstance(env.get('detail'), dict):
        url = _free_upgrade_url(env['detail'].get('upgrade'))
    return None if url is None else '%s <%s>' % (FREE_UPGRADE_WORDS, url)


def _pr_spent_rows(env):
    """True when #2315's `requirements_compilation` block says the lines were not read because the free balance was
    spent: status `refused`, refusal `allowance_exhausted`, and the verdict carries the server's spent notice
    (`upgrade.notice`, a free account whose once-only balance is spent). False otherwise: the block absent or saying
    anything else, a paid account's spent month (no `upgrade`), a server with no payment link, balance left."""
    block = env.get('requirements_compilation')
    return (isinstance(block, dict) and block.get('status') == 'refused'
            and block.get('refusal') == 'allowance_exhausted' and _spent_notice(env.get('upgrade')))


def _pr_unread_row(r):
    """A requirement row the compiler would have read and did not (`requirements_compiler.candidates`, with no
    `compiled` reading): not established, a candidate reason class, a sentence."""
    return (r.get('state') == 'not_established' and r.get('reason_class') in _PR_COMPILE_CANDIDATES
            and isinstance(r.get('sentence'), str) and bool(r['sentence'].strip()) and 'compiled' not in r)


# Issue #2651: the footer's link to the check's proof tree, served by the API (`GET /v1/trees/{id}?exp=&sig=`, or,
# issue #4326, `GET /v1/checks/{id}/tree`; `tree_url_ok` below). The suffix is where layer 2 appends its formal-model
# status (" · formal model current"); layer 1 writes none.
PR_TREE_LINE = 'Proof tree: %d of %d checks hold%s →'
# SERIES 2 mend 2 (the meaning reader's point 3, its words): the checks that hold on named assumptions, when any do, so
# a tree whose checks all hold on assumptions does not read as empty (the tree dict's `assumed`, proof_tree.on_assumptions)
PR_TREE_ASSUMED = ', %d on named assumptions'
# Issue #1226 (launch slice): the line a Premium check's comment carries while its repository's formal model is being
# built (the verdict's `formal_model_status`, serve/upgrade_build.py `building`; a test holds the two lines equal).
PR_BUILDING_LINE = ('Formal model: Assure is building it from this check. It appears in this comment on your next '
                    'Assure run, a few minutes from now.')


# Issue #4321: the line for a build that was released (formalised nothing, charge 0): why, and what happens next
# (serve/upgrade_build.py `RELEASED_LINE`; a test holds the two lines equal).
PR_RELEASED_LINE = ('Formal model: Assure did not build it from this repository\'s check: the build was released '
                    '(`%s`) and nothing was charged. The monthly remodel tries again at the start of your next '
                    'monthly period (%s), from your account\'s newest check, now this repository\'s.')
# REFUTATION-r1 HIGH-1: the account's newest check is another repository's, so the remodel builds that one
# (serve/upgrade_build.py `RELEASED_ELSEWHERE_LINE`, `remodel_period`)
PR_RELEASED_ELSEWHERE_LINE = ('Formal model: Assure did not build it from this repository\'s check: the build was '
                              'released (`%s`) and nothing was charged. The monthly remodel at the start of '
                              'your next monthly period (%s) builds one model for your account, from its newest '
                              'check, now another repository\'s: this repository is tried again only when its check '
                              'is your account\'s newest.')
_PR_RELEASE_REASON = re.compile(r'[a-z][a-z0-9_]{0,63}')
_PR_PERIOD = re.compile(r'[0-9]{4}-(?:0[1-9]|1[0-2])')


def pr_formal_model_status_line(env):
    """The comment's line for a verdict whose `formal_model_status` is `released` (issue #4321), formatted here from
    its reason and retry period (or, with none, its remodel period: REFUTATION-r1 HIGH-1), each checked for shape;
    None for any other status."""
    st = env.get('formal_model_status') if isinstance(env, dict) else None
    if not isinstance(st, dict) or st.get('state') != 'released':
        return None
    retry = 'retry_period' in st
    reason, period = st.get('reason'), st.get('retry_period' if retry else 'remodel_period')
    if not (isinstance(reason, str) and _PR_RELEASE_REASON.fullmatch(reason)
            and isinstance(period, str) and _PR_PERIOD.fullmatch(period)):
        return None
    return (PR_RELEASED_LINE if retry else PR_RELEASED_ELSEWHERE_LINE) % (reason, period)


def pr_building(env):
    """True when the verdict says its repository's formal model is being built (`formal_model_status.state`)."""
    st = env.get('formal_model_status') if isinstance(env, dict) else None
    return isinstance(st, dict) and st.get('state') == 'building'


# Issue #4348: the line a Premium check's comment carries when the build its upgrade owes was not admitted on money
# (the verdict's `formal_model_status` {state: not_built, reason}, serve/upgrade_build.py `NOT_BUILT_LINES`; a test
# holds the two tables equal). The comment prints its own line for the reason, never the status's string.
PR_NOT_BUILT_LINES = {
    'job_ceiling': ('Formal model: not built, because its quote is above this account\'s job ceiling; nothing ran and '
                    'nothing was charged. Next month\'s pass tries the build again: a job ceiling Symbolia raises at '
                    'your request counts from that pass, not this month.'),
    'allowance_exhausted': ('Formal model: not built, because its quote is past what is left of this month\'s pool and '
                            'top-up; nothing ran and nothing was charged. Next month\'s pass tries the build again '
                            'against the renewed pool: a top-up counts from that pass, not this month.'),
    'refused_this_month': ('Formal model: not built this month, because this month\'s pass refused its quote on money '
                           '(the job ceiling, or the pool and top-up); nothing ran and nothing was charged. The refusal '
                           'stands until next month\'s pass, which tries the build again: a top-up or a raised job '
                           'ceiling counts from that pass, not this month.'),
}


def pr_not_built_line(env):
    """The line for a verdict whose `formal_model_status` is {state: not_built, reason} with a known reason, else
    None."""
    st = env.get('formal_model_status') if isinstance(env, dict) else None
    if not isinstance(st, dict) or st.get('state') != 'not_built' or not isinstance(st.get('reason'), str):
        return None
    return PR_NOT_BUILT_LINES.get(st['reason'])
TREE_URL_PATH = re.compile(r'/v1/trees/[0-9a-f]{32}\?exp=[1-9][0-9]{0,11}&sig=[0-9a-f]{64}')
CHECK_TREE_PATH = re.compile(r'/v1/checks/[0-9a-f]{32}/tree')   # issue #4326: the FREEZE's per-promise link
_TREE_BASE = re.compile(r'https://[A-Za-z0-9.-]{1,253}(?::[0-9]{1,5})?|http://(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?')


def tree_url_ok(url, bases=()):
    """True when `url` is '<base>/v1/trees/<32 hex>?exp=<unix>&sig=<64 hex>' (the signed page) or, issue #4326, the
    FREEZE's per-promise link '<base>/v1/checks/<32 hex>/tree' (the JSON route, opened with the API key) for one of
    `bases` (each an https origin, or http on a loopback host), nothing else in it; the only shapes the comment links
    to."""
    if not isinstance(url, str):
        return False
    for base in bases:
        base = str(base or '').rstrip('/')
        if _TREE_BASE.fullmatch(base) and url.startswith(base) and (TREE_URL_PATH.fullmatch(url[len(base):])
                                                                     or CHECK_TREE_PATH.fullmatch(url[len(base):])):
            return True
    return False



# PRE-PIN-WORDS-1 (the Director's row 31, 2026-11-30T21:08:59Z: "Stored methods: say plainly, on the surface and in the
# notes, that they are not evaluated at v0.2.0"): the one source of the sentence every surface says where a stored
# method would have been evaluated on a check this release's own core answered: the verdict's warning
# (serve.envelope.stored_unevaluated), the comment's formal model line (`pr_formal_model_line`) and the proof tree's
# layer 2 (serve.proof_tree.formal_model). `ids`, the requirements a stored method states; none on a surface that names
# no requirement.
STORED_ONE = ('A method for requirement %s is stored in your saved model; this release does not evaluate stored methods, '
              'so nothing in this answer rests on it.')
STORED_MANY = ('Methods for requirements %s are stored in your saved model; this release does not evaluate stored '
               'methods, so nothing in this answer rests on them.')
STORED_NONE_NAMED = 'This release does not evaluate stored methods, so nothing in this answer rests on them.'


def stored_methods_sentence(ids=()):
    ids = list(ids or ())
    if not ids:
        return STORED_NONE_NAMED
    if len(ids) == 1:
        return STORED_ONE % ids[0]
    return STORED_MANY % (', '.join(ids[:-1]) + ' and ' + ids[-1])


def pr_tree_line(tree, bases=()):
    """'[Proof tree: X of Y checks hold →](<url>)' for `tree` {url, proven, total[, assumed][, suffix]} whose url
    passes `tree_url_ok` for `bases` and whose counts are integers with 0 <= X <= Y and Y > 0 (issue #3174: never "0 of
    0"); None otherwise (no line). SERIES 2 mend 2: an integer `assumed` N above zero with X + N <= Y adds
    ", N on named assumptions" after "hold" (PR_TREE_ASSUMED); with none the line is as it was."""
    t = tree if isinstance(tree, dict) else {}
    x, y = t.get('proven'), t.get('total')
    if type(x) is not int or type(y) is not int or not 0 <= x <= y or y == 0 or not tree_url_ok(t.get('url'), bases):
        return None
    n = t.get('assumed')
    assumed = PR_TREE_ASSUMED % n if type(n) is int and 0 < n <= y - x else ''
    counts = formal_model_counts(t.get('formal_model'))
    suffix = '' if counts is None else FORMAL_MODEL_SUFFIX % counts[:2]
    return '[%s](%s)' % (PR_TREE_LINE % (x, y, assumed + suffix), t['url'])


# Issue #3881: the verdict's `formal_model` ({model_id, built_at, sentences: [{sentence, state}]}) in the comment.
FORMAL_MODEL_SUFFIX = ' · formal model: %d of %d sentences modelled'
FORMAL_MODEL_STATES = {'stated': 'modelled', 'not_stated': 'not modelled yet'}     # note 8: modelled vs satisfied
FORMAL_MODEL_LINES = 10


def formal_model_counts(fm):
    """(stated, all, sentences) for a well-formed `formal_model` (each sentence a string, each state 'stated' or
    'not_stated', at least one sentence), None otherwise."""
    rows = fm.get('sentences') if isinstance(fm, dict) else None
    if not isinstance(rows, list) or not rows:
        return None
    for r in rows:
        if not (isinstance(r, dict) and isinstance(r.get('sentence'), str) and r.get('state') in FORMAL_MODEL_STATES):
            return None
    return sum(r['state'] == 'stated' for r in rows), len(rows), rows


PR_SCOPE_HEAD = '### Written for another check'


def _pr_scope_lines(env):
    """Note 3: on a comment that read no app, each requirement row tagged for another check still says so, under one
    heading; [] when there is none."""
    out = []
    for r in requirement_rows(env) or ():
        words = _pr_scope_words(env, r)
        if words is not None:
            lab, name = _pr_label(env, r, None)
            out.append('- %s: %s' % (_pr_rule(lab, name), esc(words)))
    return [PR_SCOPE_HEAD, ''] + out + [''] if out else []


# Note 8 (chief 5629): a sentence with no stated method that holds through a catalogue check is labelled by that check,
# apart from the customer's modelled promises.
FORMAL_MODEL_CATALOGUE = {'holds': 'satisfied by %s', 'other': 'checked by %s'}


def _formal_model_state(row, env):
    """The label for one formal-model sentence: FORMAL_MODEL_STATES, or for a sentence with no stated method whose
    requirement row (by id or sentence) matches catalogue checks, FORMAL_MODEL_CATALOGUE naming them."""
    if row['state'] == 'not_stated' and isinstance(env, dict):
        for req in requirement_rows(env) or ():
            if row['sentence'] not in (req.get('id'), req.get('sentence')):
                continue
            ids = [m.get('id') for m in req.get('matched_obligations') or ()
                   if isinstance(m, dict) and isinstance(m.get('id'), str) and _PR_NAME.fullmatch(
                       m['id'].replace('-', '_'))]
            if ids:
                plain = req.get('state') == 'holds' and not assumed_grades(req)          # S2-1
                return FORMAL_MODEL_CATALOGUE['holds' if plain else 'other'] % ', '.join(
                    dict.fromkeys(ids))
    return FORMAL_MODEL_STATES[row['state']]


def pr_formal_model_line(tree, bases=(), env=None):
    """'Formal model: <sentence> (modelled); ...' (`_formal_model_state`) naming up to FORMAL_MODEL_LINES sentences with their state, then
    'and K more'; None when the tree line is not written or `tree` carries no well-formed `formal_model`."""
    counts = formal_model_counts(tree.get('formal_model') if isinstance(tree, dict) else None)
    if counts is None or pr_tree_line(tree, bases) is None:
        return None
    rows = counts[2]
    parts = ['%s (%s)' % (esc(r['sentence']).rstrip('.'), _formal_model_state(r, env))
             for r in rows[:FORMAL_MODEL_LINES]]
    if len(rows) > FORMAL_MODEL_LINES:
        parts.append('and %d more' % (len(rows) - FORMAL_MODEL_LINES))
    line = 'Formal model: ' + '; '.join(parts)
    # PRE-PIN-WORDS-1: on a check this release's own core answered, a modelled sentence's stored method is not evaluated
    return line + '. ' + stored_methods_sentence() if counts[0] and _kernel_road(env) else line


# Issue #6055 ("Refresh my model"; the Director, 23 Oct 2026): when the saved formal model predates this code (the
# verdict's `model_refresh`, serve/api.py `model_refresh`), one line says both facts apart and how to refresh. No link.
PR_MODEL_REFRESH_LINE = ("This check's result stands; your saved formal model predates this code. Refresh it with "
                         '`%s` (USD %s %s).')
# refutation-pr6142-001 MEDIUM-2: the amount is what is paid (the hold's draw), named by where it comes from
PR_MODEL_REFRESH_METERED = {'allowance': 'from your allowance', 'overage': 'in additional charges'}
# issue #6259: a split draw (part allowance, part overage) names both parts; the overage part is `overage_usd`
PR_MODEL_REFRESH_SPLIT = '%s from your allowance + USD %s'      # then 'as overage'
_PR_REFRESH_ROUTE = 'POST /v1/premium/recheck'


def _usd_amount(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) and v >= 0


def pr_model_refresh_line(env):
    """The one refresh line (PR_MODEL_REFRESH_LINE) for a verdict whose `model_refresh` reads {state: drifted, route:
    the recheck route, quote_usd >= 0, metered: allowance | overage}; None otherwise (a free account's verdict carries
    none). Metered `overage` with an `overage_usd` above 0 and below `quote_usd` is a split draw (issue #6259): the line
    names the allowance part (quote_usd - overage_usd) and the overage part."""
    r = env.get('model_refresh') if isinstance(env, dict) else None
    if not isinstance(r, dict) or r.get('state') != 'drifted' or r.get('route') != _PR_REFRESH_ROUTE \
            or r.get('metered') not in PR_MODEL_REFRESH_METERED:
        return None
    q = r.get('quote_usd')
    if not _usd_amount(q):
        return None
    o = r.get('overage_usd')
    if r['metered'] == 'overage' and _usd_amount(o) and 0 < round(o * 100) < round(q * 100):
        cents = round(q * 100) - round(o * 100)
        return PR_MODEL_REFRESH_LINE % (_PR_REFRESH_ROUTE, PR_MODEL_REFRESH_SPLIT % ('%d.%02d' % divmod(cents, 100),
                                                                                    '%.2f' % o), PR_MODEL_REFRESH_METERED['overage'])
    return PR_MODEL_REFRESH_LINE % (_PR_REFRESH_ROUTE, '%.2f' % q, PR_MODEL_REFRESH_METERED[r['metered']])


# Issue #6240: the saved model's own status (the verdict's `formal_model.state`, `proof_tree.drift_of` against this
# run's files), kept apart from this run's results. It states what changed and nothing about a refresh.
PR_MODEL_DRIFTED = ('This check is from this run. Your saved formal model is older than this code: %s%s it read %s '
                    'changed since.')
PR_MODEL_CURRENT = 'Your saved formal model is current with this code.'
_PR_MODEL_BUILT = re.compile(r'\d{4}-\d{2}-\d{2}')


def pr_model_status_line(tree):
    """PR_MODEL_DRIFTED (the built date, the count of changed files) for a `formal_model` whose `state` is 'drifted';
    PR_MODEL_CURRENT for 'current'; None for 'unknown', for a block without `state` (older stored verdicts) or a
    malformed count, and when `tree` carries no well-formed `formal_model`."""
    fm = tree.get('formal_model') if isinstance(tree, dict) else None
    if formal_model_counts(fm) is None:
        return None
    if fm.get('state') == 'current':
        return PR_MODEL_CURRENT
    n = fm.get('changed_count')
    if fm.get('state') != 'drifted' or type(n) is not int or n < 1:
        return None
    built = fm.get('built_at')
    built = ('built %s, and ' % built[:10]) if isinstance(built, str) and _PR_MODEL_BUILT.match(built) else ''
    return PR_MODEL_DRIFTED % (built, '%d file' % n if n == 1 else '%d files' % n, 'has' if n == 1 else 'have')


class _PrMachines:
    """Issue #3221: each machine in the profile's own words (the envelope's `machine_words`, the profile row's machine
    table) the first time the comment names it, 'M6 (security-definer functions)'; plain 'M6' after that, and always
    for a machine the table does not name. Plain text: the caller escapes it."""

    _LABEL = re.compile(r'(.+) on (M[0-9]{1,3})', re.S)

    def __init__(self, env):
        table = env.get('machine_words') if isinstance(env.get('machine_words'), dict) else {}
        self.words = {k: _clip(v) for k, v in table.items() if isinstance(k, str) and isinstance(v, str) and v.strip()}
        self.seen = set()

    def __call__(self, machine):
        m = _clip(machine)
        if m in self.words and m not in self.seen:
            self.seen.add(m)
            return '%s (%s)' % (m, self.words[m])
        return m

    def label(self, text):
        """An obligation label '<id> on <machine>' (`_pr_obligation_text`) with its machine named; other text as is."""
        found = self._LABEL.fullmatch(text) if isinstance(text, str) else None
        return '%s on %s' % (found.group(1), self(found.group(2))) if found else text


def _pr_and(parts):
    return parts[0] if len(parts) == 1 else '%s and %s' % (', '.join(parts[:-1]), parts[-1])


def _pr_machine_order(items):
    """`items` in the order `_pr_by_machine` lists them: by machine as first listed, each machine's items in order."""
    order = []
    for it in items:
        if it.get('machine') not in order:
            order.append(it.get('machine'))
    return [it for m in order for it in items if it.get('machine') == m]


def _pr_named(it):
    """'<short name> (<id>)' for an item with the profile's words (#4281, the id after the words as the broken heading
    has it); the id alone for one without. Escaped."""
    ob_id = it.get('id') or it.get('label')
    name = it.get('name')
    if not name:
        return esc(ob_id)
    if str(name).rstrip().endswith('(%s)' % ob_id):       # a generated name that ends with its id (the CVE rows)
        return esc(name)
    return '%s (%s)' % (esc(name), esc(ob_id))


def _pr_by_machine(items, names, words=False):
    """Escaped '<id>, <id> and <id> on <machine>' per machine of `items` (each {id, machine}), machines in the order
    first listed, each named by `names` (`_PrMachines`); ids alone for items with no machine shown. With `words`
    (#4281) each item is named by its short name, the id after it ('<name> (<id>); <name> (<id>) on <machine>')."""
    order = []
    for it in items:
        if it.get('machine') not in order:
            order.append(it.get('machine'))
    out = []
    for m in order:
        its = [it for it in items if it.get('machine') == m]
        ids = '; '.join(_pr_named(it) for it in its) if words else _pr_and([esc(it.get('id') or it.get('label'))
                                                                          for it in its])
        out.append('%s on %s' % (ids, esc(names(m))) if m else ids)
    return out


def _pr_names(items):
    """'<name>; <name>; <name>' for a group whose every item has the profile's words (#4281): the first MAX_PR_GROUP
    names, then 'and <n> more'. Escaped; the names are already bounded (`_pr_label`)."""
    shown = [esc(it['name']) for it in items[:MAX_PR_GROUP]]
    more = len(items) - len(shown)
    return '; '.join(shown) + (' and %d more' % more if more else '')


def _pr_groups(items, key):
    """`items` in groups of the same `key` (a key of None is a group of its own), each group where its first item was."""
    groups, at = [], {}
    for it in items:
        k = key(it)
        if k is None:
            groups.append([it])
        elif k in at:
            at[k].append(it)
        else:
            at[k] = [it]
            groups.append(at[k])
    return groups


def _pr_details(summary, lines, indent=''):
    """A <details> block (issue #3221: a list longer than MAX_PR_GROUP), its `lines` as a list under `summary`."""
    return (['%s<details><summary>%s</summary>' % (indent, summary), '']
            + ['%s- %s' % (indent, x) for x in lines] + ['', '%s</details>' % indent])


def _pr_plain_label(names, item):
    """An obligation item's label for a line its rule's words follow (#4281): '<id> on M<n>', the machine id plain, so
    the heading or cell reads '<words> (<id> on M<n>)' or '**<id> on M<n>** <words>' and never nests the machine's
    words in brackets; the machine is named in words (`_PrMachines`, issue #3221) at its first id-only label or in the
    closing line. An item with no words, or a customer rule's item, keeps `names.label`."""
    if item.get('name') and item.get('requirement') is None:
        return item['label']
    return names.label(item['label'])


def _pr_holds_rows(env, holds, names):
    """The "What holds" table rows. Issue #3221: off the python-* profiles, the obligations that share what was
    checked are one row, '**<n> checks, <ids> on <machine>**', the ids in <details> past MAX_PR_GROUP; each customer
    rule keeps its own row."""
    static = _pr_static(env)
    out = []
    # #4281: a group whose every rule has the profile's words names each rule after the bold label, as a single row
    # does ('**<n> checks, <ids> on <machine>** <name>; <name>'); a group with a rule that has none keeps the form above
    for group in _pr_groups(holds, lambda h: None if static or h.get('requirement') is not None or not h.get('id')
                            or h.get('basis_clause') else h['checked']):
        h = group[0]
        if len(group) == 1:
            out.append('| %s | %s%s |' % (_pr_rule(_pr_plain_label(names, h), h['name'], h.get('mapped', False)),
                                          esc(h['checked']),
                                          BASIS_JOIN + esc(h['basis_clause']) if h.get('basis_clause') else ''))
            continue
        group = _pr_machine_order(group)
        words = all(x.get('name') for x in group)
        n = _plural(len(group), 'check', 'checks')
        if len(group) <= MAX_PR_GROUP:
            cell = '**%s, %s**' % (n, '; '.join(_pr_by_machine(group, names)))
            if words:
                cell += ' ' + _pr_names(group)
        else:       # fb-20261016-c4058a55234428ca: the machines in words stay visible beside the count
            machines = [m for m in dict.fromkeys(h.get('machine') for h in group) if m]
            label = ' on %s' % _pr_and([esc(names(m)) for m in machines]) if machines else ''
            which = '; '.join(_pr_by_machine(group, names, words=words))
            cell = '**%s%s** %s<details><summary>Which %d</summary>%s</details>' % (
                n, label, _pr_names(group) + ' ' if words else '', len(group), which)
        out.append('| %s | %s |' % (cell, esc(h['checked'])))
    return out


def _pr_unchecked_lines(env, unchecked, names):
    """The "Not checked yet" lines. Issue #3221: off the python-* profiles, the checks that share one reason are one
    line, '**<n> checks, <ids> on <machine>:** <reason>.', the ids in <details> past MAX_PR_GROUP; each customer rule
    keeps its own line."""
    static = _pr_static(env)
    out = []
    # #4281: a group whose every rule has the profile's words is labelled by their short names, as a single line is,
    # with the count and the ids (each machine in words) on the line under it; a group with a rule that has no words
    # keeps the form below
    groups = _pr_groups(unchecked, lambda u: None if static or (env.get('profile') == pg_nextsteps.PROFILE and u.get('cls') == 'needs_intent')
                        or u['requirement'] is not None or u['words'] is None
                        or not u.get('id') else u['words'])
    selected = [g for i, g in enumerate(groups) if i < MAX_ANNOTATIONS or
                (env.get('profile') == pg_nextsteps.PROFILE and g[0].get('cls') == 'needs_intent')]
    for group in selected:
        u = group[0]
        if len(group) > 1:
            group = _pr_machine_order(group)
            n = _plural(len(group), 'check', 'checks')
            which = _pr_by_machine(group, names)
            if all(x.get('name') for x in group):
                out.append('- **%s:** %s.' % (_pr_names(group), esc(u['words'])))
                if len(group) <= MAX_PR_GROUP:
                    out.append('  - %s: %s' % (n, '; '.join(which)))
                else:
                    out += _pr_details('Which %d' % len(group), _pr_by_machine(group, names, words=True), indent='  ')
            elif len(group) <= MAX_PR_GROUP:
                out.append('- **%s, %s:** %s.' % (n, '; '.join(which), esc(u['words'])))
            else:
                out.append('- **%s:** %s.' % (n, esc(u['words'])))
                out += _pr_details('Which %d' % len(group), which, indent='  ')
            continue
        if u['words'] is None:                  # issue #3146: the reason is the unread line, said once above
            out.append('- %s' % (_pr_rule(u['label'], u['name'], u.get('mapped', False)) if u['requirement'] is not None
                                 else '**%s**' % esc(u['name'] or names.label(u['label']))))
            continue
        if u['requirement'] is not None:
            rule = '%s:' % _pr_rule(u['label'], u['name'], u.get('mapped', False))
        else:
            rule = '**%s:**' % esc(u['name'] or names.label(u['label']))
        out.append('- %s %s.' % (rule, esc(u['words'])))
    return out


def _pr_skipped_lines(env, skipped, names):
    """The one line for the checks a run that sent no requirements.md chose to skip (issue #3221: said once, never per
    row). #4281: when every skipped check has the profile's words, the line names each by its short name with the id
    after it (PR_SKIPPED_INTENT_WHICH), or lists them in <details> under the line past MAX_PR_GROUP; a check with no
    words keeps the counted line."""
    http = env.get('profile') == HTTP_PROFILE
    n = _plural(len(skipped), 'check', 'checks')
    verb = 'depends' if len(skipped) == 1 else 'depend'
    if not all(u.get('name') for u in skipped):
        return [(PR_SKIPPED_INTENT_HTTP if http else PR_SKIPPED_INTENT).format(n=n, verb=verb)]
    skipped = _pr_machine_order(skipped)
    which = _pr_by_machine(skipped, names, words=True)
    if len(skipped) <= MAX_PR_GROUP:
        return [(PR_SKIPPED_INTENT_HTTP_WHICH if http else PR_SKIPPED_INTENT_WHICH).format(
            n=n, verb=verb, which='; '.join(which))]
    return ([(PR_SKIPPED_INTENT_HTTP if http else PR_SKIPPED_INTENT).format(n=n, verb=verb)]
            + _pr_details('Which %d' % len(skipped), which))


def _pr_objects_lines(objects):
    """Issue #3221: a deviation's objects under its bullet, most roles first, one per object with its roles inside:
    '<n> objects, most roles first: a (roles x, y), ... and <k> more', then every object in <details> past
    MAX_PR_GROUP."""
    if not objects:
        return []

    def one(name, roles):
        return '%s (%s %s)' % (esc(name), 'role' if len(roles) == 1 else 'roles', ', '.join(esc(r) for r in roles))
    n = _plural(len(objects), 'object', 'objects')
    if len(objects) <= MAX_PR_GROUP:
        return ['  - %s: %s' % (n, ', '.join(one(*o) for o in objects))]
    head = '  - %s, most roles first: %s and %d more' % (
        n, ', '.join(one(*o) for o in objects[:MAX_PR_GROUP]), len(objects) - MAX_PR_GROUP)
    return [head] + _pr_details('All %d objects' % len(objects), [one(*o) for o in objects], indent='  ')


PR_MODEL_RELEASE_LINE = 'Model: built by the remodel of release %s.'
PR_MODEL_NO_RELEASE_LINE = 'Model: not built by a release\'s remodel.'


def pr_model_release_line(env):
    """Issue #3850: one line naming the release whose remodel built the model the check's `shadow` block reads
    (`model_release`), or saying no release's remodel built it when the block reads a model with no release; None
    when the envelope carries no shadow block or the block reads no model."""
    block = env.get('shadow') if isinstance(env, dict) else None
    if not isinstance(block, dict) or block.get('model_commit') is None:
        return None
    tag = block.get('model_release')
    if isinstance(tag, str) and tag:
        return PR_MODEL_RELEASE_LINE % esc(tag)
    return PR_MODEL_NO_RELEASE_LINE


# ---------- assure-on-itself-001 (the Director, 17 Oct 2026; night read of #3843, H1) ----------
# The comment states no model provenance until a verdict carries it (#3870's served remodel data): `engine` names the
# engine that ran the check, so a Premium or Pro comment (one carrying the proof-tree link the server adds for those
# plans, serve/api.py `_with_tree`) names that engine and nothing more. A free comment is unchanged.
_PR_ENGINE = re.compile(r'[0-9a-f]{40}')


def pr_engine_line(env):
    """'Assure engine `<7 hex>`.' from the verdict's `engine.commit` (40 hex), else None."""
    eng = env.get('engine') if isinstance(env, dict) else None
    c = eng.get('commit') if isinstance(eng, dict) else None
    return 'Assure engine `%s`.' % c[:7] if isinstance(c, str) and _PR_ENGINE.fullmatch(c) else None


def _pr_listed_unchecked(env, rd):
    """The "Not checked yet" rows the comment lists (issue #3150)."""
    written = bool(requirement_rows(env))
    return [u for u in rd['unchecked'] if u['requirement'] is not None or u.get('coverage')
            or (env.get('profile') == pg_nextsteps.PROFILE and u.get('cls') == 'needs_intent')
            or not (written or u.get('quiet'))]


def _pr_sections(env, rd, repository=None, commit=None, requirements_file=None, names=None, setup=False):
    """The comment's sections in words, shared by the readable job summary (issue #4580), then the one
    `vacuous_footer` line when a row is vacuous (issue #6423).
    Keep a comment's machine names shared with its footer; a standalone summary starts fresh names. F10 (#4994): `setup`
    (the pull request adds Assure's own workflow) leads each broken rule with 'Found in your code:'.
    """
    names = _PrMachines(env) if names is None else names
    out = []
    def named(item):
        """An obligation's item with its machine named (a customer rule's item is labelled by the rule)."""
        if item.get('requirement') is not None:
            return item
        lab = names.label(item['label'])
        return dict(item, label=lab, text=lab if item['text'] == item['label'] else names.label(item['text']))
    for item in rd['broken'][:MAX_ANNOTATIONS]:
        # #4281: a broken rule named in words keeps its machine id plain in the brackets (`_pr_plain_label`)
        out += _pr_broken(item if item.get('name') and item.get('requirement') is None else named(item),
                          repository, commit, requirements_file, setup)
    if rd['deviations']:
        out += ['### Deviations', '', 'A deviation differs from the baseline; it is not a broken rule.', '']
        for item, red in rd['deviations'][:MAX_ANNOTATIONS]:
            # #5204: a deviation named in words keeps its machine id plain in the brackets, as a broken rule does
            out += _pr_bullet(item if item.get('name') and item.get('requirement') is None else named(item), 'Reading')
            out += _pr_objects_lines(item.get('objects'))      # issue #3221: the objects, most roles first
            if red:
                out.append('  - Your fail-on names deviates, so it stops the job.')
        out.append('')
    if rd['others']:
        out += ['### Other findings', '']
        words = {k: w for k, _, w in PR_OTHER_KINDS}
        for kind, item in rd['others'][:MAX_ANNOTATIONS]:
            out.append('- **%s**: %s.' % (_pr_worded_text(item if item.get('name') and item.get('requirement') is None
                                                           else named(item)), words[kind]))
        out.append('')
    if rd['holds']:
        out += ['### What holds', '', '| Rule | What Assure read |', '| --- | --- |']
        out += _pr_holds_rows(env, rd['holds'][:MAX_ANNOTATIONS], names)
        out.append('')
        out += _limits_block(rd['holds'][:MAX_ANNOTATIONS])
        out += _held_block(rd['holds'][:MAX_ANNOTATIONS])
    # issue #3150: "Not checked yet" lists the rules the customer wrote that Assure could not decide, and a check on a
    # machine it could not read; a check they did not write as a rule stays in the proof tree, and with no rules
    # written so does one that needs nothing from anyone and has nothing to check (nothing declared, or Symbolia's gap)
    unchecked = _pr_listed_unchecked(env, rd)   # the same rows the templated status line counts (#5006)
    undecided = [u for u in unchecked if u.get('cls') == NOT_DECIDED]      # UNREAD-SENTENCE-1: their own heading
    unchecked = [u for u in unchecked if u.get('cls') != NOT_DECIDED]
    if undecided:
        out += ['### %s' % NOT_DECIDED_HEADING, '']
        out += _pr_unchecked_lines(env, undecided, names) + ['']
    # issue #3221: a run that sent no requirements.md (`requirements: none`, or none named) chose to skip the checks
    # that depend on what the system is for; the comment says so once instead of asking on every row
    skipped = [u for u in unchecked if u['requirement'] is None and u.get('cls') == 'needs_intent'] \
        if requirement_rows(env) is None and not _pr_static(env) and env.get('profile') != pg_nextsteps.PROFILE else []
    unchecked = [u for u in unchecked if not any(u is x for x in skipped)]
    if unchecked or skipped:
        out += ['### Not checked yet', '']
        if unchecked:
            out += _pr_unchecked_lines(env, unchecked, names) + ['']
            if env.get('profile') == pg_nextsteps.PROFILE and pg_nextsteps.declared_model_lines(env) and any(
                    u.get('cls') == 'needs_intent' and pg_nextsteps.DECLARATION_PATH in (u.get('words') or '')
                    for u in unchecked):          # remodel 37423 R1: where a committed declaration is read, once
                out += [pg_nextsteps.COMMITTED_LINE, '']
        if skipped:
            out += _pr_skipped_lines(env, skipped, names) + ['']
    vacuous = vacuous_footer(env)                 # issue #6423: the vacuous rows, never listed above, said once
    if vacuous is not None:
        out += [vacuous, '']
    reg = _PREMISE_REG.get()
    return _premise_list(out, reg) if reg else out


def pr_comment_markdown(*args, **kwargs):
    """serving 12498: the render with its own premise registry, so adapter-level premises are numbered P1, P2 ... once
    per comment and listed under its sections (`_with_premise`, `_premise_list`)."""
    token = _PREMISE_REG.set({})
    try:
        return _pr_comment_markdown_body(*args, **kwargs)
    finally:
        _PREMISE_REG.reset(token)


def _pr_comment_markdown_body(envelope, commit=None, repository=None, tree=None, tree_bases=(), requirements_file=None,
                        setup=False, plan=(), pg_starter=False):
    """The one pull request comment for a verdict envelope (issue #2189), from `pr_reading`: the marker the Action
    finds it by; the heading (`pr_heading`); for no reading, the summary's words for why; then the sections that have
    entries, each headed in words: one "Broken: <rule>" per broken rule (what the reading says the change does, each
    file:line linked to the commit's blob on GitHub when `repository` ('owner/name') and `commit` are known, the
    requirement as quoted with the file `requirements_file` names (issue #3149, `pr_requirements_file`), the fix), Deviations (each says whether your fail-on stops on it; a deviation is never
    called broken), Other findings (not proven, not resolved under strict, stopped by your choice), What holds (a
    table: the rule, labelled by its requirement id, and what Assure checked for it), Not checked yet (one plain
    sentence per remaining rule for its reason class, "nothing for you to do" when the class is Symbolia's; only the
    rules the customer wrote when they wrote any, and never a check with nothing to check or only Symbolia's gap,
    issue #3150); then a
    rule, the proof tree's line when `tree` carries a validated tree_url (`pr_tree_line`, issue #2651),
    the checked scope and the OpenPremise footer. A requirement row the spent balance left unread says so on its "Not
    checked yet" row (PR_SPENT_ROW). Issue #3221: each machine is named in the profile's words the first time it appears
    (`_PrMachines`); off the python-* profiles, rows sharing one reason are one line with a count (`_pr_holds_rows`,
    `_pr_unchecked_lines`), a list past MAX_PR_GROUP in <details>; a deviation lists its objects, most roles first
    (`_pr_objects_lines`); and a run that sent no requirements.md says once that the intent-dependent checks were
    skipped (PR_SKIPPED_INTENT) instead of asking on each row. Deterministic: closed templates over the envelope's own
    words, each escaped and bounded with `esc`; the one link is built from the validated repository, commit and
    locator. F10: `setup` (the pull request adds Assure's own workflow) heads the rules 'broken in your code' and leads
    each with 'Found in your code:'; nothing else changes. Issue #3219: `plan` (`footer_plan_lines`) adds the plan and
    checks lines to the footer, above the rule."""
    env = envelope if isinstance(envelope, dict) else {}
    rd = pr_reading(env)
    names = _PrMachines(env)                   # issue #3221: each machine in words the first time it is named
    header = credit_header(env)
    out = [PR_COMMENT_MARKER] + ([header, ''] if header else []) + ['## %s' % _esc_line(pr_heading(rd, setup)), '']
    out += pr_warning_lines(env)              # STORED-COMMENT-LINE-1: the stored-method warning, as the summary says it
    out += bridge_premise_lines(env)          # assure.adapter-bridge/v1: never a bridged reading without its premises
    out += kernel_premise_lines(env)
    out += django_token_action_lines(env)
    out += config_default_premise_lines(env)  # keep source env assumptions before the unread early return too
    if rd['unread']:                          # issue #3146: the lines it could not read, linked
        out += [_pr_unread_words(rd['unread'], lambda loc: _pr_where(loc, repository, commit)), '']
        if rd['app_unread']:                  # issue #3174: one next step, then the footer (`_pr_footer`)
            step = adapter_step(env)
            config_next = _pr_config_next_step(env)
            if config_next is not None:
                library, at = step.get('library'), step.get('at')
                target = (' for ' + esc(package_name(library))
                          if isinstance(library, str) and _ADAPTER_MODULE.fullmatch(library) else '')
                if target and isinstance(at, str) and len(at) <= _ADAPTER_AT_BYTES and _ADAPTER_AT.fullmatch(at) \
                        and not any(part in ('.', '..') for part in at.rsplit(':', 1)[0].split('/')):
                    target += ' at ' + esc(at)
                out += [config_next, '',
                        ('For any other refused hand-offs, review `declared_handoffs`. Request coverage%s only if '
                         'declared facts cannot express the gap, using `detail.coverage.template` with '
                         '`POST /v1/feedback` after consent. Sending a request changes no reading until a reader '
                         'ships.') % target, '']
            elif step is not None:
                out += [('**What to do:** Add a `declared_handoffs` entry in `.assure/declaration.json` for this '
                         'hand-off, stating its actual effect, review the stated facts in the one consent, and rerun. '
                         'A result resting on a fact says "premised: stated by you". '
                         'See [Declared hand-offs and config values]('
                         'https://github.com/Symbolia-Assurance/assure-action/blob/main/docs/'
                         'EXTEND-COVERAGE.md#declared-hand-offs-and-config-values).'), '',
                        ('Request coverage only if declared facts cannot express the gap, using '
                         '`detail.coverage.template` with `POST /v1/feedback` after consent. '
                         'Sending a request changes no reading until a reader ships.'), '']
            else:
                out += [_pr_rewrite_next(env, repository, commit, rd['unread']) or PR_UNREAD_NEXT, '']
            out += _pr_scope_lines(env)        # note 3: a requirement line written for another check, still said
            return '\n'.join(out + _pr_footer(env, commit, tree, tree_bases, read=False, names=names,
                                               decided=False, plan=plan,
                                               header=header is not None)) + '\n'
    elif rd['no_reading'] is not None:
        out += [esc(rd['no_reading']), '']

    out += _pr_sections(env, rd, repository, commit, requirements_file, names, setup)
    if pg_starter and env.get('profile') == pg_nextsteps.PROFILE and pg_nextsteps.declared_model_lines(env):
        out += [pg_nextsteps.STARTER_LINE, '']
    covered = coverage_line(env) if rd['no_reading'] is None and not rd['unread'] else None
    if covered is not None:                      # issue #4230: the rows a coverage proposal could decide, read runs only
        out += [esc(covered, COVERAGE_CAP), '']
    decided = rd['no_reading'] is None and not rd['unread']
    return '\n'.join(out + _pr_footer(env, commit, tree, tree_bases, names=names, decided=decided, plan=plan,
                                       header=header is not None)) + '\n'


def _pr_footer(env, commit, tree, tree_bases, read=True, names=None, decided=True, plan=(),
               header=False):
    """The comment's footer, the same lines whether or not the app was read (refs #3201 r4): the engine line, the spent
    line, the plan and checks lines (`plan`, issue #3219), the rule, the tree line, the formal-model line, the building
    line and the closing (`read` False: it claims nothing read, issue #3174)."""
    out = []
    # Premium and Pro only: a validated tree link marks the plan, even a 0-of-0 tree that writes no tree line (#4543)
    url = tree.get('url') if isinstance(tree, dict) else None
    engine = pr_engine_line(env) if tree_url_ok(url, tree_bases) else None
    if engine is not None:
        out += [engine, '']
    case = premium_case_line(env, decided) if read else None
    if case is not None and not header:
        out += [case, '']
    for x in plan:                               # issue #3219: the plan and checks lines (`footer_plan_lines`), each its
        out += [x, '']                           # own paragraph; fixed words, a checked id and numbers
    out.append('---')
    line = pr_tree_line(tree, tree_bases)       # issue #2651: only for a verdict that carries a validated tree_url
    if line is not None:
        out += [line, '']
        fm_line = pr_formal_model_line(tree, tree_bases, env)  # issue #3881: only with the verdict's formal_model
        if fm_line is not None:
            out += [fm_line, '']
            status = pr_model_status_line(tree)   # issue #6240: the saved model's status, its own paragraph
            if status is not None:
                out += [status, '']
        if pr_model_refresh_line(env) is not None:
            out += ["This check's result stands. Your saved formal model predates this code.", '']
    if pr_building(env):                          # issue #1226: the formal model is on the way
        out += [PR_BUILDING_LINE, '']
    released_line = pr_formal_model_status_line(env)
    if released_line is not None:                 # issue #4321: the build was released; why, and what next
        out += [released_line, '']
    not_built = pr_not_built_line(env)            # issue #4348: a money refusal says why and what next
    if not_built is not None:
        out += [not_built, '']
    model_line = pr_model_release_line(env)     # issue #3850: which release's remodel built the model read
    if model_line is not None:
        out += [model_line, '']
    out += ['', PR_OPENPREMISE_FOOTER, '', '<sub>%s</sub>' % _pr_closing(env, commit, read=read, names=names)]
    return out


# ---------- assure-on-itself-001 (the Director, 17 Oct 2026; requirements.md A2): the comment for a refused run ----------
PR_REFUSED_HEADING = 'Assure could not check this pull request'
PR_MAX_PROMISES = 100       # within GitHub's comment size at the requirements bounds' line length
PR_PROMISES_HEADING = 'Your requirements.md, promise by promise'
PR_UNREAD_PROMISES = ('The requirements file was not read: this run was refused before it, so no promise is listed.')
# issue #2174 (the Director, 18 Oct 2026): the Action reads the repository-root requirements.md by default
PR_NO_PROMISES = ('No requirements file was sent, so no promise is listed. Commit your promises as `requirements.md` at '
                  'the repository root; the Action reads it by default.')
# BILL-STRINGS-1 (REVIEW F8): true on every plan, including Free, whose verdicts carry no tree
PR_REFUSED_TREE = 'Proof tree: none for this run, because it was refused before a verdict.'
#: a promise line as serve/requirements.py `_parse` reads one: an optional list marker, an id holding a digit, an
#: optional [scope] tag, a colon, the sentence. For listing only: the server alone decides a promise.
_PR_PROMISE = re.compile(r'^\s*(?:[-*+]\s+|\d+[.)]\s+)?([A-Za-z][A-Za-z0-9_.-]{0,63})\s*(?:\[[^\]\n]*\])?\s*:\s*(\S.*?)\s*$')
_PR_OUTCOME = re.compile(r'[a-z][a-z_]{0,40}')


def pr_promises(text):
    """[(id, sentence)] for each line of requirements text that names a promise id (one holding a digit, as the server's
    parser requires), in file order; [] for no text."""
    out = []
    for line in (text or '').split('\n'):
        m = _PR_PROMISE.match(line)
        if m and re.search(r'[0-9]', m.group(1)):
            out.append((m.group(1), m.group(2)))
    return out


def pr_refusal_markdown(failure, requirements_text=None, step=None, commit=None, named=False, reason=True, *, job=None):
    """The one pull request comment for a refused run (a failure envelope): the marker; the heading; the refusal's
    outcome and reason; one next step (`step` when the Action has one, else `next_step`); each promise of the
    requirements text sent (`pr_promises`) reading `not established` with the refusal as its reason, or the line that
    names the input to send one; the proof tree's line (none for this run); the commit and the OpenPremise footer. Every
    customer-facing value is escaped with `esc`. With `reason=False`, the raw reason stays in the failure file while
    the comment retains the outcome and next step. A usable failure profile adds its profile/job owner line;
    an absent or unusable profile retains the unowned legacy output."""
    f = failure if isinstance(failure, dict) else {}
    outcome = f.get('outcome')
    header = credit_header(f)
    shown = 'spending_limit_reached' if outcome == 'overage_ceiling' else outcome
    word = '`%s`' % shown if isinstance(shown, str) and _PR_OUTCOME.fullmatch(shown) else esc(shown)
    reason_text = f.get('reason')
    if header == PR_HEADER_KEYLESS:
        step = 'Wait for the limit to reset or sign in at OpenPremise.'
        reason_text = 'This check exceeds the limit for requests without a key.'
    elif header:
        step = PR_HEADER_STEP
        reason_text = 'The available verification credit is insufficient.'
    elif outcome in ('overage_ceiling', 'allowance_exhausted'):
        step = 'Review the account limits in OpenPremise.'
        reason_text = 'The request exceeds an account spending limit.'
    elif outcome == 'tier_required':
        step = 'Review the available options in OpenPremise.'
        reason_text = 'This check needs a different plan.'
    out = [PR_COMMENT_MARKER] + ([header, ''] if header else []) + ['## %s' % PR_REFUSED_HEADING, '',
           'This run was refused (%s)%s' % (word, ': ' + esc(reason_text) if reason else '.'), '',
           '**Next step:** %s' % esc(step or next_step(f), step_cap(f, explicit=bool(step), text=step or next_step(f))), '']
    detail = f.get('detail') if isinstance(f.get('detail'), dict) else {}
    if identity_required_step(detail) is not None:
        out += _fault_lines(detail)
    if isinstance(detail.get('coverage'), dict):           # issue #4230: a shape no checker reads yet
        out += ['**Add coverage:** %s' % esc(coverage_words(detail['coverage'])), '']
    promises = pr_promises(requirements_text)
    if promises:
        why = 'nothing was checked: this run was refused (%s) before any promise was read' % word
        out += ['### %s' % PR_PROMISES_HEADING, '', 'Assure decides 0 of %d promises on this run.' % len(promises), '',
                '| Promise | Reading | Why |', '| --- | --- | --- |']
        out += ['| **%s** %s | not established | %s |' % (esc(pid), esc(sentence), why)
                for pid, sentence in promises[:PR_MAX_PROMISES]]
        if len(promises) > PR_MAX_PROMISES:
            out += ['', 'And %d more, each not established for the same reason.' % (len(promises) - PR_MAX_PROMISES)]
        out.append('')
    else:
        out += [PR_UNREAD_PROMISES if named else PR_NO_PROMISES, '']   # night read L1: named, refused before the read
    named = '`%s`' % commit[:7] if isinstance(commit, str) and _PR_COMMIT.fullmatch(commit) else 'not named'
    out += ['---'] + ([] if header else [pr_refused_tree(f), '']) + [PR_OPENPREMISE_FOOTER, '',
        '<sub>Assure reached no verdict on this run. Commit %s.</sub>' % named]     # #6045: no second plan line
    return pr_with_owner('\n'.join(out) + '\n', pr_comment_owner(f.get('profile'), job))

# ---------- readable-report-001 (the Director, 18 Oct 2026): the report leads the pull request comment ----------
# "the readable ... comments written by agents on the PR to tell humans on the PR what it found, what's recorded". A
# written report's first paragraph is the reviewer's summary under the comment's heading; the full report follows,
# folded; then the template trace line, never model text. The shared comment footer retains the free account's
# one Premium payment link. Everything else in the comment is unchanged.
PR_REPORT_FOLD = '<details><summary>The full report</summary>'
PR_TRACE_LINE = 'Open verdict file `%s` for the evidence from run `%s`.'
DEFAULT_VERDICT_FILE = 'assure-verdict.json'
_TRACE_FILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
_TRACE_CHECK = re.compile(r'[0-9a-f]{32}')


def report_paragraphs(record):
    """The paragraphs of a written report record's body, each rendered as `report_markdown` renders it; [] for a record
    that is not written (withheld, refused, running, absent)."""
    if not (isinstance(record, dict) and record.get('status') == 'written' and isinstance(record.get('body_md'), str)):
        return []
    return [p.strip() for p in re.split(r'\n\s*\n', report_markdown(record['body_md'])) if p.strip()]


def report_by_default(envelope):
    """True when the verdict says its account is on the free plan with its free balance not spent: `upgrade` carries
    the server's payment link (`_UPGRADE_URL`) and no `notice` (a spent balance and a gifted plan both carry one). The
    Action then asks for the report with the `report` input unset; a paid account stays opt-in."""
    up = envelope.get('upgrade') if isinstance(envelope, dict) else None
    return (isinstance(up, dict) and isinstance(up.get('url'), str) and bool(_UPGRADE_URL.fullmatch(up['url']))
            and not up.get('notice'))


def trace_line(envelope, verdict_file=None):
    """PR_TRACE_LINE for the verdict's check id and the verdict file's name (DEFAULT_VERDICT_FILE when the name given
    is not a plain file name), or None without a check id."""
    cid = envelope.get('check_id') if isinstance(envelope, dict) else None
    if not (isinstance(cid, str) and _TRACE_CHECK.fullmatch(cid)):
        return None
    name = verdict_file if isinstance(verdict_file, str) and _TRACE_FILE.fullmatch(verdict_file) \
        else DEFAULT_VERDICT_FILE
    return PR_TRACE_LINE % (name, cid)


PR_STATUS_WORDS = {'broken': 'is broken by this change', 'deviates': 'deviates from the baseline',
                   'holds': 'holds', 'unchecked': 'is not checked yet'}


def report_status_lines(envelope):
    """remodel lane 11937: the report's status, one line per rule the comment lists, from the verdict rows
    (`pr_reading`), never from the model: '- **<label>** <PR_STATUS_WORDS>.', or an other finding's kind words;
    broken, deviations, other findings, holds, then not checked yet."""
    env = envelope if isinstance(envelope, dict) else {}
    rd = pr_reading(env)
    kinds = {k: w for k, w, _ in PR_OTHER_KINDS}
    out = ['- **%s** %s%s.' % (esc(i['label']), label(i['conditional_grade']) if 'conditional_grade' in i else PR_STATUS_WORDS['broken'],
                               BASIS_JOIN + esc(i['basis_clause']) if i.get('basis_clause') else '')
           for i in rd['broken'][:MAX_ANNOTATIONS]]
    out += ['- **%s** %s.' % (esc(i['label']), PR_STATUS_WORDS['deviates']) for i, _ in rd['deviations'][:MAX_ANNOTATIONS]]
    out += ['- **%s** is %s.' % (esc(i.get('label') or i.get('text')), kinds[k]) for k, i in rd['others'][:MAX_ANNOTATIONS]]
    out += _kept_with_limits([('- **%s** %s%s.' % (esc(h['label']), PR_STATUS_WORDS['holds'],
                                                 BASIS_JOIN + esc(h['basis_clause']) if h.get('basis_clause') else ''),
                               _limit_lines(h) + _held_lines(h.get('held_at'))) for h in rd['holds']],
                              MAX_ANNOTATIONS)[0]
    out += ['- **%s** %s.' % (esc(u['label'] or u['name']), PR_STATUS_WORDS['unchecked'])
            for u in _pr_listed_unchecked(env, rd)[:MAX_ANNOTATIONS]]
    return out


def pr_with_report(body, record, envelope, verdict_file=None):
    """The comment `body` (`pr_comment_markdown`) with a written report under its heading: the report's first
    paragraph, then folded: each rule's status from the verdict (`report_status_lines`) and the full report; then the
    trace line. The shared footer retains the one payment link. A legacy body's existing top upgrade line stays before
    the report. `body` itself for any record that is not written."""
    paras = report_paragraphs(record)
    if not paras:
        return body
    lines = body.split('\n')
    # under the heading: line 3 of a plain body, two lines further when a credit header (#6045) leads it
    at = next((i + 2 for i, line in enumerate(lines) if line.startswith('## ')), 3)
    top = free_upgrade_line(envelope)              # preserve placement when given a legacy body with a top upgrade line
    if top is not None and lines[at:at + 2] == [top, '']:
        at += 2
    block = [paras[0], '', PR_REPORT_FOLD, ''] + report_status_lines(envelope) + ['', '\n\n'.join(paras), '',
                                                                                  '</details>', '']
    block += [line for line in (trace_line(envelope, verdict_file),) if line]
    block.append('')
    return '\n'.join(lines[:at] + block + lines[at:])



def pr_refused_tree(failure):
    """The refused comment's proof-tree notice (plans, prices and no verdict).
    The validated payment link belongs only to the final conversion block. Paid accounts and gifts get no Free
    proof-tree promotion here; a complete ending gift has its separate renewal notice and link."""
    return PR_REFUSED_TREE


# ---------- the release report (the Director, 18 Oct 2026: the launch customer journey) ----------
# On a `release: published` event (or a tag push) the Action writes one report of the release commit: every
# requirements.md promise decided or not, each broken one with its one-line fix, and, against the previous release,
# "Fixed since <tag>" (broken -> holds) and "Newly broken since <tag>" (any other known state -> broken). The report
# ends with one HTML comment holding the release's states, so the next release reads them from these notes.
RELEASE_MARKER = '<!-- assure:release-report -->'
RELEASE_END = '<!-- /assure:release-report -->'
_RELEASE_STATES = re.compile(r'<!-- assure:release-states (\{[^\n]{0,60000}?\}) -->')
_RELEASE_TAG = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/+-]{0,99}')
_RELEASE_ID = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,63}|req-[0-9a-f]{64}')
_RELEASE_STATE_WORDS = {'holds': 'holds', 'disproven': 'broken', 'not_established': 'not established'}
RELEASE_NO_PREVIOUS = 'No previous release to compare with.'
RELEASE_PREVIOUS_UNREAD = 'The previous release could not be read; no comparison was made.'


def _release_safe(text, pattern):
    return isinstance(text, str) and bool(pattern.fullmatch(text)) and '--' not in text


def _release_state_word(state):
    return _RELEASE_STATE_WORDS.get(state, 'not established')


def release_transitions(previous, rows):
    """(fixed, newly_broken): the ids of the requirement rows that went from disproven to holds, and those now disproven
    whose previous state is known and was anything else, in row order. `previous` maps id -> state."""
    prev = previous if isinstance(previous, dict) else {}
    fixed, newly = [], []
    for r in rows or ():
        rid, now = r.get('id'), r.get('state')
        if rid not in prev:
            continue
        if prev[rid] == 'disproven' and now == 'holds':
            fixed.append(rid)
        elif now == 'disproven' and prev[rid] != 'disproven':
            newly.append(rid)
    return fixed, newly


def _release_states_line(rows, tag, commit):
    # S2-1: the record's three words cannot carry an assumed grade, so a row that holds on one is not recorded, and the
    # next release compares it with nothing (as a new promise), never as a plain holds
    states = {r['id']: r.get('state') for r in rows
              if _release_safe(r.get('id'), _RELEASE_ID) and r.get('state') in _RELEASE_STATE_WORDS
              and not (r.get('state') == 'holds' and assumed_grades(r))}
    doc = {'commit': commit if isinstance(commit, str) and _PR_COMMIT.fullmatch(commit) else None,
           'tag': tag if _release_safe(tag, _RELEASE_TAG) else None, 'states': states}
    return '<!-- assure:release-states %s -->' % json.dumps(doc, sort_keys=True, separators=(',', ':'))


def release_states(text):
    """{commit, tag, states} from the last states line a release report left in `text` (release notes), or None."""
    found = _RELEASE_STATES.findall(text) if isinstance(text, str) else []
    if not found:
        return None
    try:
        doc = json.loads(found[-1])
    except ValueError:
        return None
    states = doc.get('states') if isinstance(doc, dict) else None
    if not isinstance(states, dict):
        return None
    return {'commit': doc.get('commit') if isinstance(doc.get('commit'), str) else None,
            'tag': doc.get('tag') if isinstance(doc.get('tag'), str) else None,
            'states': {k: v for k, v in states.items()
                       if _release_safe(k, _RELEASE_ID) and v in _RELEASE_STATE_WORDS}}


def release_body_with(body, report):
    """The release notes with the one report: an earlier report (between RELEASE_MARKER and RELEASE_END) is replaced in
    place; otherwise the report is added after the notes, or is the notes when there are none."""
    block = report.rstrip('\n')
    old = body if isinstance(body, str) else ''
    start = old.find(RELEASE_MARKER)
    end = old.find(RELEASE_END, start) if start >= 0 else -1
    if start >= 0 and end >= 0:
        return old[:start] + block + old[end + len(RELEASE_END):]
    if not old.strip():
        return report
    return old.rstrip('\n') + '\n\n' + report


def release_report_markdown(envelope, tag, repository=None, commit=None, previous=None, previous_unread=False):
    """The release report: the marker; '## Assure release report: <tag>'; the promise count (decided, holding, broken,
    not established); the comparison with the previous release ({tag, states}) when there is one, else
    RELEASE_NO_PREVIOUS (a failed read instead names RELEASE_PREVIOUS_UNREAD); Fixed since and Newly broken since
    (`release_transitions`); Broken (`pr_reading`'s broken
    rules, each with where and its fix, and a disproof on an assumed grade with what it assumed beneath it); Holds; each
    group of promises that hold on an assumed grade, headed by its grades in the tree's words, each promise with its
    assumptions beneath it (S2-1: counted there and never as a hold; a fixed one reads "broken → <its grades>", its
    assumptions under its group; SERIES 2 mend 2, rule 2: `assumption_lines`, in the words of the summary's "Named
    assumptions"); Not established (the comment's plain reason); the states line; the end marker. Deterministic: closed
    templates over the envelope's own words, each escaped with `esc` (an assumption line as the summary escapes it)."""
    env = envelope if isinstance(envelope, dict) else {}
    rows = requirement_rows(env) or []
    by = {r.get('id'): r for r in rows}
    shown_tag = esc(tag) if isinstance(tag, str) and tag else 'this release'
    out = [RELEASE_MARKER, '## Assure release report: %s' % shown_tag, '']
    # S2-1: a promise that holds on an assumed grade is counted and listed under its grades in the tree's words
    # (`_held_on_assumed`, `grades_words`), as the Disproofs below name an assumed disproof's, never as a hold
    n_hold = sum(1 for r in rows if r.get('state') == 'holds' and not assumed_grades(r))
    assumed = _held_on_assumed(rows)
    n_assumed = sum(len(held) for _, held in assumed)
    n_broken = sum(1 for r in rows if r.get('state') == 'disproven')
    if rows:
        out += ['requirements.md: %s. Decided %d: %d %s%s, %d broken. Not established %d.' % (
            _plural(len(rows), 'promise', 'promises'), n_hold + n_assumed + n_broken, n_hold,
            'holds' if n_hold == 1 else 'hold', ''.join(', %d %s' % (len(held), grades_words(g)) for g, held in assumed),
            n_broken, len(rows) - n_hold - n_assumed - n_broken), '']
    else:
        out += [PR_NO_PROMISES, '']

    def rule(rid):
        lab, name = _pr_label(env, by[rid], None)
        return _pr_rule(lab, name)
    prev = previous if isinstance(previous, dict) and isinstance(previous.get('states'), dict) else None
    if previous_unread:
        out += [RELEASE_PREVIOUS_UNREAD, '']
    elif prev is None:
        out += [RELEASE_NO_PREVIOUS, '']
    elif not prev['states']:
        out += ['%s has no stored reading of these promises to compare with.' % (
            esc(prev.get('tag')) if isinstance(prev.get('tag'), str) and prev.get('tag') else 'The previous release'), '']
    else:
        ptag = esc(prev.get('tag')) if isinstance(prev.get('tag'), str) and prev.get('tag') else 'the previous release'
        fixed, newly = release_transitions(prev['states'], rows)
        out += ['Compared with %s: %d fixed, %d newly broken.' % (ptag, len(fixed), len(newly)), '']
        if fixed:
            out += ['### Fixed since %s' % ptag, '']
            out += _kept_with_limits([('- %s: broken → %s' % (rule(rid), grades_words(assumed_grades(by[rid])) or 'holds'),
                                       _limit_lines(_limits_members(
                _basis_accounting_rows(env, by[rid]))) + _held_lines(_held_of(_basis_accounting_rows(env, by[rid]))))
                for rid in fixed], MAX_ANNOTATIONS)[0] + ['']
        if newly:
            out += ['### Newly broken since %s' % ptag, '']
            out += ['- %s: %s → broken' % (rule(rid), _release_state_word(prev['states'][rid]))
                    for rid in newly[:MAX_ANNOTATIONS]] + ['']
    rd = pr_reading(env)
    if rd['no_reading'] is not None:
        out += [esc(rd['no_reading']), '']
    if rd['broken']:
        out += ['### Disproofs' if any('conditional_grade' in item for item in rd['broken']) else '### Broken', '']
        for item in rd['broken'][:MAX_ANNOTATIONS]:
            line = '- %s' % _pr_rule(item['label'], item['name'])
            if 'conditional_grade' in item:
                line += ' — ' + label(item['conditional_grade'])
            where = ', '.join(_pr_where(x, repository, commit) for x in item['locators'])
            clause = item.get('basis_clause')
            if item['what']:
                line += ': %s%s.' % (esc(str(item['what']).rstrip('.')), BASIS_JOIN + esc(clause) if clause else '')
            elif clause:
                line += '%s.' % (BASIS_JOIN + esc(clause))
            if where:
                line += ' Where: %s.' % where
            if item['fix']:
                line += ' **Fix:** %s' % esc(item['fix'])
            out.append(line)
            # rule 2 (SERIES 2 mend 2): a disproof on an assumed grade lists what it assumed, as the summary's "Named
            # assumptions" say it (`assumption_lines` over its requirement row, else its reading: pr_reading)
            out += ['  - ' + _esc_line(x) for x in item.get('assumes') or ()]
        out.append('')
    holds = [r for r in rows if r.get('state') == 'holds' and not assumed_grades(r)]
    if holds:
        out += ['### Holds', ''] + _kept_with_limits([('- %s%s' % (rule(r.get('id')), BASIS_JOIN + esc(basis_clause_of(
            _basis_accounting_rows(env, r))) if basis_clause_of(_basis_accounting_rows(env, r)) else ''),
            _limit_lines(_limits_members(_basis_accounting_rows(env, r))) +
            _held_lines(_held_of(_basis_accounting_rows(env, r)))) for r in holds], MAX_ANNOTATIONS)[0] + ['']
    for grades, held in assumed:
        # rule 2 (SERIES 2 mend 2, M3): each promise's assumptions beneath it, from every obligation it matched
        # (`assumption_lines`), in the words the summary's "Named assumptions" print
        out += ['### %s' % grades_words(grades).capitalize(), ''] + [
            line for r in held[:MAX_ANNOTATIONS]
            for line in ['- %s' % rule(r.get('id'))] + ['  - ' + _esc_line(x) for x in assumption_lines(r)]] + ['']
    unsettled = [r for r in rows if r.get('state') not in ('holds', 'disproven')]
    if unsettled:
        out += ['### Not established', '']
        out += ['- %s: %s.' % (rule(r.get('id')), esc(_pr_unchecked_words(env, r.get('reason_class'))))
                for r in unsettled[:MAX_ANNOTATIONS]] + ['']
    named = '`%s`' % commit[:7] if isinstance(commit, str) and _PR_COMMIT.fullmatch(commit) else 'not named'
    footer = ('<sub>Release commit %s.</sub>' if rd['no_reading'] is not None
              else '<sub>Release commit %s, read with the same check as every pull request.</sub>')
    out += [footer % named, '', _release_states_line(rows, tag, commit), RELEASE_END]
    return '\n'.join(out) + '\n'

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.
