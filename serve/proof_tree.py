"""The proof tree of one check (issue #2651, layer 1): goals, then the checks under each goal, then the evidence.

`build(verdict, companion=None, requirements_text=None, ...)` gives the tree as JSON; `render_html(tree)` gives one
self-contained static HTML page. Deterministic and standard library only: no model, no network, nothing written anew.

Every state is the verdict's own:
- a check that is a requirement row reads the row's `state` (holds, disproven, not_established); S2-1 (KEY-RAILS node
  3) and ruling T: a row that holds on an assumed grade (`render.assumed_grades`), and an obligation reading one that
  no requirement row names, keep the machine state `not_established` (read by `_goal_state`, `_open` and the node's
  class) and carry `assumed_grades`: they are counted under their grade (`_counts`), left out of "Not decided yet", and
  their pill and evidence lead with the grade's words and its assumption (`render.assumption_lines`), what was read
  kept; a goal whose every check holds plainly or on a grade carries the grades (`_held_grades`);
- a check that is an obligation reading no requirement row names reads `disproven` when the job summary lists it as a
  disproof (`render.red_findings`), `holds` when its status is `holds` on a machine that was read, and
  `not_established` otherwise: the sets the pull request comment decides from (`render.pr_reading`);
- a goal's roll-up is the job summary's (`declare_proposal.rollup`, issue #1186) over its children's requirement
  states (`rollup`, its copy, when no drafter module is given: the server's kept goal map). Without goals (no companion
  or no drafter module, and no goals given) each requirement row stands as its own goal with the row's state and no
  roll-up of its own;
- every count is a count of those nodes.

The words are render.py's: the requirement's sentence, the profile's plain words (`obligation_words`: short name,
plain_checked, the fix filled from the witness), the plain sentence for each reason class, the checker's own reason,
its witness and the row's establishing action. The one link kind is a file:line at the commit's blob on GitHub, built
by `render.blob_url` from validated parts only.

The page (`render_html`) follows render.py's contract: words only (no tick, cross or coloured symbol), every string
escaped, no script, no external font, stylesheet or image. Everything is collapsed to the goals; each goal opens to
its checks and each check to its evidence (`<details>`). Light and dark colours follow the reader's setting.
The page shows and does not justify (the Director, 16 Oct 2026; the Born brief): its colours and type are custom
properties in the one block that opens the stylesheet (light, then dark), one accent for links and controls only,
and the three state words in restrained colour, never filled badges. The register is the approved one (one column of
about 520px, serif headings, hairlines). A goal or check that does not hold opens by default; Expand all and Collapse
are links to the page's own fragments: Expand all shows every node's content (`::details-content`, no script), Collapse
returns the page to its default (a node opened by hand stays open; with no script the page cannot close it).

Layer 2 (Premium, `formal_model`; the Director's design of 14 and 16 Oct 2026): the formal model, built on remodel,
dated and drift-watched. Its inputs are given, never fetched: `tier` (the account's tier name), `model` (the shadow
model `runner/tools/codeauth/maintain.construct` returns under `model`: its `repo_digests`, the file digests it was
built from, its `read_set`, and `verified_utc`, its build time, or `built_at`), `repository_files` (this run's
raw/REPOSITORY.json, or its {path: sha256} map), `budget` ({allowance_usd, overage_usd, spent_usd}: the plan's
allowance, the customer's overage budget and what is spent), `remodel_quote_usd` (the modelled cost of a remodel) and
`remodel_parts` ([{id, usd}]: the cost per model part, in the order a remodel covers them). A caller that names no
tier gets no layer 2 and the layer-1 page unchanged; a tier without the formal model (`FORMAL_MODEL_TIERS`) or no
model gets one line. The JSON can carry a validated payment URL for compatibility. The page never
renders a payment link here. The model's pinned digests are compared with this run's as `maintain.recheck` compares them: a
path added, removed or changed counts only when it is inside the model's read set (`_in_read_set`, the checker's
rule); none is "current", any is "drifted", and no file list for this run or no read set in the model is "unknown"
(drift is not claimed either way). A drifted model offers the remodel as the API call (`REMODEL_ROUTE`, served since issue #6055), with
its cost against the remaining budget; a remodel that does not fit names the parts it cannot cover (when costs per
part are given) and quotes the extension. The page never acts: nothing runs or is charged until the person makes the
call.

execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false;
physical_validation false; simulation true; self_approved false."""
from __future__ import annotations

import html
import json
import math
import re

from . import render

SCHEMA = 'assure.proof-tree/v1'
STATES = ('holds', 'not_established', 'disproven')
STATE_WORDS = {'holds': 'holds', 'not_established': 'not established', 'disproven': 'disproven'}
MAX_FACTS = 6
MAX_NAMED = 5
PREMISE_LABEL = 'Premise'
PREMISES_NOT_SHOWN = 'not shown'
BASIS_LABEL = 'Basis'
UNPROVED_LABEL = 'Unproved'
THEOREM_LABEL = 'Theorem'
LIMIT_LABEL = 'Limit'
HELD_LABEL = 'Held at'
HELD_PAIR = "release %s; the run was made at release %s and carried here by a read of the server's source"
ASSUMED_HOLDS = render.ASSUMED_HOLDS                 # the grades a holding child may rest on, for `rollup`
GOALS_FROM_ROWS = ('Each requirement row stands as its own goal: the goal sentences of requirements.md were not '
                   'stored with this check, only the typed checks they were sent as.')
# a typed goal row as the Action sends it (declare_proposal.typed_text): '- G1.1 [postgres]: <statement>'
TYPED_GOAL_LINE = re.compile(r'(?m)^- G[1-9][0-9]{0,5}\.[1-9][0-9]{0,5} \[')
LEDE = 'Each goal is a line of requirements.md.'
# PR #2662 round 3 (LOW-3): the lede of a tree whose goals are the requirement rows (GOALS_FROM_ROWS)
LEDE_ROWS = 'Each goal is a requirement row the check read.'
FOOTER = 'Assure'
# Layer 2 (Premium): the tiers whose plan includes the formal model (hosted/tiers.json `formal_heads`; a test holds the
# two equal), the remodel call (issue #1228's on-demand recheck route, so the page and the API agree; served since
# issue #6055, so `route_planned` is false) and the lines a page carries without a model
FORMAL_MODEL_TIERS = ('usd_20', 'usd_200', 'usage', 'enterprise')
PRO_LINE = 'The run report includes any separately checked interpretations.'
REMODEL_ROUTE = 'POST /v1/premium/recheck'
UPGRADE_LINE = 'No saved model is available for this check.'      # BILL-STRINGS-1: no plan sold
NOT_BUILT_LINE = 'Your formal model is being built; it shows here when it is ready.'
# issue #6391: the profiles the Premium runner builds a model for (serve/premium_runner.py SERVES `profiles`; a test
# holds the two equal), and the line a paid check of another profile carries without a model
MODEL_PROFILES = ('python-auth-declared-model',)
NOT_OFFERED_LINE = 'No formal model is built for this profile, so none shows here.'
# issue #5160: a tree past the 30-day retention with no model (swept, or never built: serve/store.py release-tree-keep
# keeps a release account's verdict, not its model, and nothing kept says whether a model was built)
NOT_HELD_LINE = ('No formal model is held for this check: a model is kept for 30 days after its check, '
                 'and this check is older.')
MAX_CHANGED = 50
_BUILT = re.compile(r'\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?(?:Z|[+-]\d{2}:\d{2})?)?')
_BLOB = re.compile(r'https://github\.com/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}/blob/'
                   r'[0-9a-f]{7,40}/[A-Za-z0-9_./@+-]{1,512}#L[1-9][0-9]{0,6}')


def _text(value):
    """Plain, bounded text (render's clip and format space); None for nothing."""
    if value is None:
        return None
    t = render.format_space(render._clip(value)).strip()
    return t or None


def _whole(value, bound=1024):
    if not isinstance(value, str) or len(value.encode('utf-8', 'surrogatepass')) > bound:
        return None
    t = render.format_space(render._clip(value, len(value))).strip()
    return t or None


def _named(values, cap=MAX_NAMED):
    vals = [v for v in dict.fromkeys(_text(v) for v in values) if v]
    if not vals:
        return None
    more = len(vals) - cap
    return ', '.join(vals[:cap]) + (' and %d more' % more if more > 0 else '')


def _row_state(env, row, disproven, read):
    if (row.get('machine'), row.get('id')) in disproven:
        return 'disproven'
    if row.get('status') == 'holds' and row.get('machine') in read:
        return 'holds'
    return 'not_established'


def _locators(env, req, row, repository, commit):
    return [{'text': loc, 'href': render.blob_url(loc, repository, commit)}
            for loc in render._pr_locators(env, req, row)]


def _evidence_facts(req, row, readings=None):
    """The facts a check read, from the verdict: the premises, the declaration entry and the gaps a requirement row's
    evidence names, then the checker's own reason for the reading (STEP-WORDS-1: never the kernel's reason code on the
    new core's road, `render.reason_code` over the verdict's `readings`: a code is not a fact the check read)."""
    facts = []
    ev = [e for e in (req.get('evidence') if isinstance(req, dict) else None) or () if isinstance(e, dict)]
    premises = [p.get('premise_id') or p.get('id') for e in ev for p in e.get('premise_pins') or ()
                if isinstance(p, dict)]
    if _named(premises):
        facts.append('premises read: %s' % _named(premises))
    decl = [e.get('policy_declaration') for e in ev if render._scalar(e.get('policy_declaration'))]
    if _named(decl):
        facts.append('declaration entry: %s' % _named(decl))
    gaps = [g for e in ev for g in e.get('gap_ids') or () if render._scalar(g)]
    if _named(gaps):
        facts.append('not visible to the check: %s' % _named(gaps))
    if isinstance(row, dict) and _text(row.get('reason')) and render.reason_code(readings, row) is None:
        facts.append('the checker read: %s' % _text(row['reason']))
    return facts[:MAX_FACTS]


def _shown(value):
    return value if isinstance(value, str) else json.dumps(value, sort_keys=True, separators=(',', ':'))


def _premises(row):
    out, left = [], 0
    for p in row.get('premises') if isinstance(row.get('premises'), list) else ():
        key = 'premise_id' if isinstance(p, dict) and p.get('premise_id') else 'id'
        pid = p.get(key) if isinstance(p, dict) else None
        if isinstance(pid, str) and _text(pid):
            out.append({'id': _text(pid), 'members': [[_text(k), _text(_shown(p[k]))] for k in sorted(p) if k != key]})
        else:
            left += 1
    return out, left


def _bound(req):
    ev = [e for e in (req.get('evidence') if isinstance(req, dict) else None) or () if isinstance(e, dict)]
    scopes = [(e.get('native_machine_bounds') or {}).get('scope') for e in ev
              if isinstance(e.get('native_machine_bounds'), dict)]
    return _named(scopes)


def _entry(env, row):
    """The verdict's not-established entry for an obligation row, or {}."""
    for e in env.get('not_established') or ():
        if isinstance(e, dict) and e.get('id') == row.get('id') and e.get('machine') == row.get('machine'):
            return e
    return {}


def _check(env, cid, req, row, state, waypoint, *, repository, commit, source_line=None):
    """One check node: its id, waypoint, state, what was checked and its evidence. `source_line` maps the row's
    `line` (a line of the text the matcher read) to the requirements.md line it came from (`_source_lines`)."""
    row = row if isinstance(row, dict) else {}
    lab, name = render._pr_label(env, req, row)
    # S2-1, ruling T: a requirement that holds on an assumed grade (render.assumed_grades), and an obligation reading
    # one no requirement row names (`_obligation_grades`), keep `_row_state`'s machine state, not_established, and
    # carry their grades: their pill, counts and evidence read the grade's words (decided, on an assumption)
    if req is not None:
        grades = render.assumed_grades(req) if req.get('state') == 'holds' else ()
    else:
        grades = _obligation_grades(env, row)
    # PRE-PIN-WORDS-1 part I (the meaning reader's follow-on on series 2): a requirement disproven on an assumed grade
    # keeps its machine state, disproven, and its count; its pill and evidence read the grade (render.assumed_grades)
    # and the lines beneath it (render.assumption_lines)
    disproven_on = ([g for g in render.assumed_grades(req) if g in render.ASSUMED_DISPROVEN]
                    if req is not None and req.get('state') == 'disproven' else [])
    node = {'id': _text(cid), 'label': lab, 'waypoint': _text(waypoint) or name or lab, 'state': state,
            'status': row.get('status'), 'obligation': row.get('id'), 'machine': row.get('machine'),
            'plain_checked': render._pr_checked(env, req, row if req is None else None),
            'requirement': None, 'evidence': {}, **({'assumed_grades': list(grades)} if grades else {}),
            **({'disproven_grades': disproven_on} if disproven_on else {})}
    if req is not None:
        line = req.get('line') if type(req.get('line')) is int else None
        node['requirement'] = {'id': _text(req.get('id')),
                               'line': source_line(line, req.get('id')) if source_line is not None and line is not None
                               else line,
                               'sentence': _text(req.get('sentence'))}
        sm = req.get('stored_method')
        if isinstance(sm, dict) and isinstance(sm.get('claim'), str):   # issue #4213: read by the Premium model's method
            node['stored_method'] = {'claim': _text(sm['claim']), 'route': _text(sm.get('route'))}
    ev = {'facts': _evidence_facts(req, row, env.get('readings')),
          'locators': _locators(env, req, row, repository, commit)}
    if state == 'disproven':
        item = render._pr_item(env, ('disproven', row.get('id'), row), *render._pr_requirements(env))
        ev['what'] = _text(item.get('what'))
        ev['witness'] = _text(re.sub(r'^witness(?:es)?: ', '', render.witness_text(env, row) or '')) if row else None
        ev['remedy'] = _text(item.get('fix'))
        ev['locators'] = [{'text': loc, 'href': render.blob_url(loc, repository, commit)}
                          for loc in item.get('locators') or ()] or ev['locators']
        if disproven_on:
            ev['assumes'] = [t for t in (_whole(x) for x in render.assumption_lines(req)) if t]
    elif state == 'holds' or grades:
        ev['bound'] = None if grades else _bound(req)       # "holds within" is said of a plain holds alone
        if isinstance(row.get('basis'), str) and _text(row['basis']):
            ev['basis'] = _text(row['basis'])
        if isinstance(row.get('unproved'), list):
            whats = [_whole(u.get('what')) if isinstance(u, dict) else None for u in row['unproved']]
            if any(whats):
                ev['unproved'] = [w for w in whats if w]
            if not all(whats):
                ev['unproved_not_shown'] = whats.count(None)
        th = row.get('theorem')
        if isinstance(th, dict) and _whole(th.get('name')) and _whole(th.get('file')):
            ev['theorem'] = {'name': _whole(th['name']), 'file': _whole(th['file'])}
        if isinstance(row.get('limits'), list):
            limits = [_whole(x.get('what')) if isinstance(x, dict) else None for x in row['limits']]
            if any(limits):
                ev['limits'] = [x for x in limits if x]
            if not all(limits):
                ev['limits_not_shown'] = limits.count(None)
        elif row.get('limits') is not None:
            ev['limits_not_shown'] = 1
        pairs, not_shown = render._held_members(row.get('held_at'))
        if pairs:
            ev['held_at'] = [{'release': a, 'from': b} for a, b in pairs]
        if not_shown:
            ev['held_at_not_shown'] = not_shown
        if grades:                                  # what was read stays; its grade, and the one line beneath it
            ev['reason_class'] = ev['cause'] = (req.get('reason_class') if req is not None
                                                else render._pr_reason_class(env, row))
            ev['reason'] = render.grades_words(grades)
            ev['action'] = _text(req.get('establishing_action') if req is not None else _entry(env, row).get('action'))
            # rule 2 (SERIES 2 mend 2, S2-3): a requirement's lines are every obligation's it matched, each once, in
            # order (render.assumption_lines over its details), never its first matched reading's alone
            ev['assumes'] = [t for t in (_whole(x) for x in render.assumption_lines(req if req is not None else row)) if t]
    else:
        cls = (req.get('reason_class') if req is not None else None) or render._pr_reason_class(env, row)
        entry = _entry(env, row) if req is None else {}
        ev['reason_class'] = cls
        ev['cause'] = entry.get('reason_class') or cls      # the class the verdict's undecided_by_cause groups by
        ev['reason'] = render._pr_unchecked_words(env, cls, row=row if req is None else None)     # STEP-WORDS-1
        ev['action'] = _text(req.get('establishing_action') if req is not None else entry.get('action'))
    shown, left = _premises(row)
    if shown:
        ev['premises'] = shown
    if left:
        ev['premises_not_shown'] = left
    node['evidence'] = ev
    return node


def _goal_line(english, requirements_text):
    """The 1-based line of '- <english>' in requirements.md, or None."""
    if not isinstance(requirements_text, str):
        return None
    for n, line in enumerate(requirements_text.split('\n'), 1):
        stripped = line.strip()
        if stripped.startswith(('- ', '* ', '+ ')) and stripped[2:].strip() == english:
            return n
    return None


# a list marker as the drafter strips it (declare_proposal._MARKER) and a Markdown heading the matcher never reads
_MARKER = re.compile(r'(?:[-*+]\s+|\d+[.)]\s+)')
_HEADING = re.compile(r'#{1,6}(?:\s|$)')


def _source_lines(requirements_text, goals, typed_stored=False):
    """(map, goal lines). `map(n)` is the requirements.md line that line `n` of the text the matcher read came from,
    or None; `goal lines` is {goal id: its requirements.md line}. PR #2662 round 2 (HIGH-1): with goals sent, the
    matcher read the typed text (`declare_proposal.typed_text`), where each goal line became its children's rows, so
    its numbering is not requirements.md's. The goal lines are found as typed_text finds them (outside code fences,
    never a heading, list marker stripped, each goal once); a row of a goal names the goal's line, any other line its
    own line less the rows the goals above it added. A goal not found in the text, or goals without the text, name no
    line. `typed_stored` (the API's stored text, which holds typed rows and never requirements.md): no line."""
    if typed_stored:
        return (lambda n, rid=None: None), {}
    if not goals:
        return (lambda n, rid=None: n), {}
    if not isinstance(requirements_text, str):
        return (lambda n, rid=None: None), {}
    by_english = {}
    for g in goals:
        by_english.setdefault(g.get('english'), g)
    spans, fenced, seen = [], False, set()
    for n, line in enumerate(requirements_text.split('\n'), 1):
        stripped = line.strip()
        if stripped.startswith(('```', '~~~')):
            fenced = not fenced
            continue
        if fenced or not stripped or _HEADING.match(stripped):
            continue
        marker = _MARKER.match(stripped)
        g = by_english.get(stripped[marker.end():] if marker else stripped)
        if g is not None and id(g) not in seen:
            seen.add(id(g))
            spans.append((n, g))
    if len(spans) != len(goals):
        return (lambda n, rid=None: None), {}
    row_line = {rid: n for n, g in spans for rid, _s, _w in g['rows']}

    def source(t, rid=None):
        if rid in row_line:                  # a goal's row: the goal's line, when the numbering agrees
            return row_line[rid] if _span_of(t) == row_line[rid] else None
        n = _span_of(t)
        return None if n in row_line.values() else n

    def _span_of(t):
        shift = 0
        for n, g in spans:
            start = n + shift
            if t < start:
                break
            if t < start + len(g['rows']):
                return n
            shift += len(g['rows']) - 1
        return t - shift if 0 < t - shift <= requirements_text.count('\n') + 1 else None
    return source, {g.get('id'): n for n, g in spans}


def _kept_lines(typed_text, goals):
    """`_source_lines` for the server's kept goal map (`goals_of`) and the typed text it stored. Each goal names the
    requirements.md line the map carries (`goal_map` takes it from requirements.md as read, or None). Each goal's
    rows sit as one run of typed rows (`- G1.1 [`...) in the stored text: a goal's row names its goal's line, and any
    other row its own line less the rows the goals above it added. A goal whose rows are not one run in the text, or
    no text, leaves every row without a line."""
    goal_lines = {g.get('id'): g.get('line') for g in goals if type(g.get('line')) is int and g.get('line') > 0}
    none = (lambda n, rid=None: None), goal_lines
    if not isinstance(typed_text, str) or not goals:
        return none
    lines = typed_text.split('\n')
    first = {}
    for n, line in enumerate(lines, 1):
        m = re.match(r'- (G[1-9][0-9]{0,5}\.[1-9][0-9]{0,5}) \[', line)
        if m:
            first.setdefault(m.group(1), n)
    spans, row_goal = [], {}
    for g in goals:
        ids = [rid for rid, _s, _w in g['rows']]
        at = [first.get(rid) for rid in ids]
        if not ids or None in at or at != list(range(at[0], at[0] + len(ids))):
            return none
        spans.append((at[0], len(ids), g))
        row_goal.update((rid, (at[0], len(ids), g)) for rid in ids)
    spans.sort(key=lambda s: s[0])
    last = len(lines) - sum(k - 1 for _a, k, _g in spans)

    def source(t, rid=None):
        if rid in row_goal:
            a, k, g = row_goal[rid]
            return goal_lines.get(g.get('id')) if a <= t < a + k else None
        if any(a <= t < a + k for a, k, _g in spans):
            return None
        s = t - sum(k - 1 for a, k, _g in spans if a + k <= t)
        return s if 0 < s <= last else None
    return source, goal_lines


def _obligation_grades(env, row):
    """(status,) for an obligation reading that holds on an assumed grade on a machine that was read (not kept on a
    refused one, not turned), as the pull request comment's conditional section reads it; else ()."""
    if (row.get('status') in render.ASSUMED_HOLDS and row.get('machine') in render._read_set(env)
            and not render.kept_on_refused(env, row) and not render.turned(row)):
        return (row['status'],)
    return ()


def _held_grades(checks):
    """S2-1 ruling T: the grades, in ASSUMED_GRADES order, of `checks` when every one holds plainly or on an assumed
    grade and one does (a goal then shows them on its pill, never "not established"); None otherwise."""
    held_on = [c for c in checks if c.get('assumed_grades')]
    if not held_on or not all(c['state'] == 'holds' or c.get('assumed_grades') for c in checks):
        return None
    return [g for g in render.ASSUMED_GRADES if any(g in c['assumed_grades'] for c in held_on)]


def _counts(checks):
    """{holds, not_established, disproven, checks} of `checks`; S2-1 ruling T: a check standing on an assumed grade
    is counted once under its (first) grade, present only when one does, never as not established."""
    out = {s: 0 for s in STATES}
    for c in checks:
        key = c['assumed_grades'][0] if c.get('assumed_grades') else c['state']
        if key in out or c.get('assumed_grades'):
            out[key] = out.get(key, 0) + 1
    out['checks'] = len(checks)
    return out


def _goal_state(states):
    if 'disproven' in states:
        return 'disproven'
    return 'holds' if states and all(s == 'holds' for s in states) else 'not_established'


def build(verdict, companion=None, requirements_text=None, *, proposal=None, goals=None, repository=None,
          commit=None, goals_unstored=False, goals_kept=False, tier=None, model=None, repository_files=None,
          budget=None, remodel_quote_usd=None, remodel_parts=None, upgrade_url=None, model_retention_over=False):
    """The proof tree of `verdict` (module docstring) as a JSON-ready dict:
    {schema, header, counts, goals, checks, other_checks, not_decided, no_reading, note}.

    `companion` (assure-requirements-typed.json) with `requirements_text` (the requirements.md the check sent) and
    `proposal` (the drafter module: action/declare_proposal.py in the Action, assure/declare_proposal.py here) give
    the goals (`proposal.typed_text`); `goals`, the expanded goals the Action already holds (or the server's kept goal
    map, `goals_of`, rolled up by `rollup`), may stand in for them.
    `repository` ('owner/name') and `commit` make the blob links; each is validated before it is used.
    `goals_unstored` (the API's stored check, whose requirements text holds typed goal rows and not the sentences
    they came from) adds the note that each requirement row stands as its own goal. `goals_kept` (the server's kept
    goal map, `goals_of`): each goal node names the line the map carries, which `goal_map` takes from requirements.md
    as read and never from the companion or the typed text; its rows name no requirements.md line (`_source_lines`:
    goals without the text they came from).
    `tier`, `model`, `repository_files`, `budget`, `remodel_quote_usd`, `remodel_parts`, `upgrade_url` and
    `model_retention_over` give layer 2,
    `formal_model` (`formal_model`, module docstring); without `tier` it is None."""
    env = verdict if isinstance(verdict, dict) else {}
    reading = render.pr_reading(env)
    rows = [r for r in render._obligation_rows(env) if not render.is_machine_refusal(r)]
    read = render._read_set(env)
    disproven = {(r.get('machine'), r.get('id')) for kind, _, r in render.red_findings(env)
                 if kind == 'disproven' and isinstance(r, dict)}
    by_id, by_ob = render._pr_requirements(env)
    reqs = [r for r in render.requirement_rows(env) or () if isinstance(r, dict)]
    if goals is None and proposal is not None and companion is not None and isinstance(requirements_text, str):
        try:
            goals = proposal.typed_text(requirements_text, companion)[2]
        except Exception:                    # a companion that does not check changes nothing
            goals = None
    goals = [g for g in goals or () if isinstance(g, dict) and isinstance(g.get('rows'), list)]
    waypoints = {rid: w for g in goals for rid, _s, w in g['rows']}
    source_line, goal_lines = (_kept_lines(requirements_text, goals) if goals_kept
                               else _source_lines(requirements_text, goals, goals_unstored))

    checks, matched, req_states = [], set(), {}
    for req in reqs:
        ms = [m for m in req.get('matched_obligations') or () if isinstance(m, dict)]
        row = next((r for r in rows if any(r.get('machine') == m.get('machine') and r.get('id') == m.get('id')
                                           for m in ms)), None)
        matched.update((m.get('machine'), m.get('id')) for m in ms)
        state = req.get('state') if req.get('state') in STATES else 'not_established'
        grades = render.assumed_grades(req) if state == 'holds' else ()
        req_states[req.get('id')] = grades[0] if grades else state      # the roll-up counts it under its grade
        if grades:
            state = 'not_established'               # S2-1: `_row_state`'s machine state for an assumed grade
        words = render._pr_words(env, row.get('id'), 'short_name') if row else None
        checks.append(_check(env, req.get('id'), req, row, state,
                             waypoints.get(req.get('id')) or words or req.get('sentence'),
                             repository=repository, commit=commit, source_line=source_line))
    others = []
    for r in rows:
        key = (r.get('machine'), r.get('id'))
        if key in matched or (r.get('machine') not in read and not render.kept_on_refused(env, r)):
            continue
        cid = render._pr_obligation_text(env, r)
        name = render._pr_words(env, r.get('id'), 'short_name') or render._pr_phrase(env, r.get('id')) or cid
        others.append(_check(env, cid, None, r, _row_state(env, r, disproven, read), name,
                             repository=repository, commit=commit))

    states = {c['id']: c['state'] for c in checks}
    out_goals = []
    if goals:
        roll = proposal.rollup if proposal is not None else rollup
        for g in goals:
            ids = [rid for rid, _s, _w in g['rows']]
            held = _held_grades([c for c in checks if c['id'] in ids])
            out_goals.append({'id': _text(g.get('id')), 'sentence': _text(g.get('english')),
                              'line': goal_lines.get(g.get('id')) or (None if goals_kept else
                                                                       _goal_line(g.get('english'), requirements_text)),
                              'rollup': _text(roll(g, {r.get('id'): req_states.get(r.get('id')) for r in reqs})),
                              'state': _goal_state([states.get(i) for i in ids if i in states]),
                              'checks': [i for i in ids if i in states], **({'assumed_grades': held} if held else {})})
        grouped = {i for g in out_goals for i in g['checks']}
        for c in checks:                     # a row no goal names stands as its own goal
            if c['id'] not in grouped:
                out_goals.append(_row_goal(c))
        note = None
    else:
        out_goals = [_row_goal(c) for c in checks]
        note = GOALS_FROM_ROWS if (companion is not None or goals or goals_unstored) and checks else None

    every = checks + others
    counts = _counts(every)
    not_decided = {}
    for c in every:
        if c['state'] != 'not_established' or c.get('assumed_grades'):     # ruling T: decided, on an assumption
            continue
        g = not_decided.setdefault(c['evidence']['reason'], {'reason': c['evidence']['reason'], 'checks': []})
        g['checks'].append({'id': c['id'], 'waypoint': c['waypoint'], 'action': c['evidence']['action'],
                            'cause': c['evidence']['cause']})
    for g in not_decided.values():
        # the action every check of the group shares; else the verdict's own action for the class most of them are in
        # (`undecided_by_cause`), each check keeping its own action beside it
        actions = [x['action'] for x in g['checks']]
        g['action'] = actions[0] if all(a == actions[0] for a in actions) else None
        if g['action'] is None:
            causes = [x['cause'] for x in g['checks']]
            top = max(dict.fromkeys(causes), key=causes.count)
            g['action'] = next((_text(u.get('action')) for u in env.get('undecided_by_cause') or ()
                                if isinstance(u, dict) and u.get('class') == top), None)
    header = _header(env, repository, commit)
    layer2 = formal_model(tier, model, repository_files, budget=budget, remodel_quote_usd=remodel_quote_usd,
                          remodel_parts=remodel_parts, checks=checks, upgrade_url=upgrade_url,
                          model_retention_over=model_retention_over, profile=env.get('profile'),
                          obligation_words={k: render._pr_words(env, k, 'short_name')
                                            for k in env.get('obligation_words') or ()
                                            if isinstance(env.get('obligation_words'), dict)},
                          core=render._kernel_road(env))       # PRE-PIN-WORDS-1: the base's one predicate
    return {'schema': SCHEMA, 'check_id': header['check_id'],
            'header': header, 'counts': counts, 'goals': out_goals, 'checks': checks,
            'other_checks': others, 'formal_model': layer2,
            'not_decided': sorted(not_decided.values(), key=lambda g: (-len(g['checks']), g['reason'])),
            'no_reading': reading['no_reading'], 'note': note}

# ---------- layer 2: the formal model (Premium) ----------
def _usd(value):
    """A finite, non-negative dollar amount as a float, or None."""
    if type(value) not in (int, float) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        return None
    return float(value)


def _cents(value):
    return None if value is None else round(value + 0.0, 2)


def _up_to_cent(value):
    return math.ceil(round(value * 100, 6)) / 100


def _digests(value):
    """{path: sha256} from a REPOSITORY.json dict ({files: [{path, sha256}]}) or a digest map; None when it is
    neither."""
    if isinstance(value, dict) and isinstance(value.get('files'), list):
        out = {}
        for f in value['files']:
            if not (isinstance(f, dict) and isinstance(f.get('path'), str)):
                return None
            out[f['path']] = f.get('sha256')
        return out
    if isinstance(value, dict) and all(isinstance(k, str) and (v is None or isinstance(v, str))
                                       for k, v in value.items()):
        return dict(value)
    return None


_READ_SET_LISTS = ('files', 'roots', 'root_suffixes', 'probe_dirs', 'probe_names', 'compiled_suffixes',
                   'template_dirs', 'template_suffixes', 'loaded')


def _read_set_body(value):
    """The model's read set body (`readset._body`: the wrapper record's `read_set`, else the body itself), or None
    when it is not one: every list the membership rule reads, when present, is a list of strings."""
    rs = value.get('read_set') if isinstance(value, dict) and isinstance(value.get('read_set'), dict) else value
    if not isinstance(rs, dict) or not rs:
        return None
    for k in _READ_SET_LISTS:
        if k in rs and not (isinstance(rs[k], list) and all(isinstance(x, str) for x in rs[k])):
            return None
    return rs


def _under(path, roots):
    return any(r.rstrip('/') in ('.', '') or path == r or path.startswith(r.rstrip('/') + '/') for r in roots)


def _probe_hit(rs, path):
    dirs, names, compiled = rs.get('probe_dirs', []), rs.get('probe_names', []), rs.get('compiled_suffixes', [])
    d, _s, base = path.rpartition('/')
    if base == '__init__.py':
        d2, _s, name = d.rpartition('/')
        return d2 in dirs and name in names
    stem, dot, _rest = base.partition('.')
    return bool(dot) and d in dirs and stem in names and (base == stem + '.py' or base.rsplit('.', 1)[-1] in compiled)


def _in_read_set(read_set, path):
    """`readset.in_read_set` of the python-auth checker (the rule `maintain.recheck` decides relevance by), copied
    because the page is standard library only; a test holds the two equal. A listed file; under an app root with a
    root suffix; a shadow probe; a file under a template directory; or a loaded path."""
    rs = _read_set_body(read_set) or {}
    return (path in rs.get('files', [])
            or (_under(path, rs.get('roots', [])) and path.endswith(tuple(rs.get('root_suffixes', []))))
            or _probe_hit(rs, path)
            or any(path.startswith(d) and path.endswith(tuple(rs.get('template_suffixes', ['']))) for d in
                   rs.get('template_dirs', []))
            or path in rs.get('loaded', []))


def _budget(budget):
    """{allowance_usd, overage_usd, spent_usd, remaining_usd} with each a valid amount, or None when any is not;
    remaining is the allowance plus the overage budget less what is spent, never below zero."""
    b = budget if isinstance(budget, dict) else {}
    vals = {k: _usd(b.get(k)) for k in ('allowance_usd', 'overage_usd', 'spent_usd')}
    if None in vals.values():
        return None
    vals['remaining_usd'] = _cents(max(0.0, vals['allowance_usd'] + vals['overage_usd'] - vals['spent_usd']))
    return {k: _cents(v) for k, v in vals.items()}


def _remodel(budget, quote_usd, parts, words):
    """The Remodel control's facts: the planned call, the cost, the remaining budget, whether the remodel fits and,
    when it does not, the parts it cannot cover (from the costs per part, covered in their order while the remaining
    budget lasts) and the extension that covers it (rounded up to the cent). The page never acts on it."""
    b = _budget(budget)
    q = _usd(quote_usd)
    out = {'route': REMODEL_ROUTE, 'route_planned': False, 'quote_usd': _cents(q), 'allowance_usd': None, 'overage_usd': None,
           'spent_usd': None, 'remaining_usd': None, 'fits': None, 'uncovered': [], 'extend_usd': None}
    if b is not None:
        out.update(b)
    if q is None or b is None:
        return out
    out['fits'] = q <= b['remaining_usd'] + 1e-9
    if out['fits']:
        return out
    out['extend_usd'] = _up_to_cent(q - b['remaining_usd'])
    left, covering = b['remaining_usd'], True
    for part in parts if isinstance(parts, list) else ():
        cost = _usd(part.get('usd')) if isinstance(part, dict) else None
        pid = _text(part.get('id')) if isinstance(part, dict) and isinstance(part.get('id'), str) else None
        if cost is None or pid is None:
            out['uncovered'] = []           # a malformed list names nothing
            break
        if covering and cost <= left + 1e-9:
            left -= cost
            continue
        covering = False
        out['uncovered'].append({'id': pid, 'words': words.get(pid) or pid, 'usd': _cents(cost)})
    return out


def _drift(m, repository_files):
    """(state, changed paths) of a model against this run's files (module docstring: `maintain.recheck`'s rule), or
    None for a model without its pinned digests."""
    pinned = _digests(m.get('repo_digests'))
    if not pinned:
        return None
    current = _digests(repository_files)
    read_set = _read_set_body(m.get('read_set'))
    if current is None or read_set is None:
        return 'unknown', []
    changed = [p for p in sorted(set(pinned) | set(current)) if pinned.get(p) != current.get(p)   # maintain.recheck
               and _in_read_set(read_set, p)]
    return ('drifted' if changed else 'current'), changed


def drift(model, repository_files=None):
    """Issue #6055: 'current', 'drifted' or 'unknown' for a saved model against this run's files (as layer 2 reads
    it), or None for no model (or one without its pinned digests): the API's refresh route and the verdict's
    `model_refresh` read the same state the page shows."""
    found = _drift(model, repository_files) if isinstance(model, dict) else None
    return None if found is None else found[0]


def drift_of(model, repository_files=None):
    """Issue #6240: (state, changed paths) of a saved model against this run's files, the one comparison the page
    (`formal_model`) and the PR comment (`api.formal_model_of`) both read: `_drift`'s, with 'unknown' and [] where it
    finds no model or no pinned digests (the comment makes no claim either way)."""
    found = _drift(model, repository_files) if isinstance(model, dict) else None
    return ('unknown', []) if found is None else found


def formal_model(tier, model, repository_files=None, *, budget=None, remodel_quote_usd=None, remodel_parts=None,
                 checks=(), obligation_words=None, upgrade_url=None, model_retention_over=False, profile=None,
                 core=False):
    """Layer 2 of the tree (module docstring), or None when no tier is named. A named profile outside MODEL_PROFILES
    with no model: {state: 'not_offered', line} on every plan. A tier without the formal model:
    {state: 'upgrade', line}. No model (or one without its pinned digests): {state: 'not_built', line},
    or {state: 'not_held', line} with `model_retention_over` (issue #5160: the check is past the 30 days a model is
    kept for, so none is held, whether or not one was built), or {state: 'not_offered', line} when `profile` (the
    verdict's) is a named profile outside MODEL_PROFILES (issue #6391: no model is ever built for it). Otherwise
    {state: current | drifted | unknown, model_id, built_at, model_commit, scope, changed_files, changed_count,
    branches, remodel}: each branch is a requirement row of the model, headed by the customer's words for it (the
    layer-1 check's waypoint, else the requirement sentence) with the model's own state, and opens to `checks`: the
    model's reading of the obligation the row matched ({id, words, state, routes}: the profile's short name for it,
    its state and the routes its reading names; none when the row matched no obligation or the model carries no
    obligation readings). `remodel` only when drifted. PRE-PIN-WORDS-1: with `core` (the verdict came from this
    release's own core) and a model whose paid build stated a method, `not_evaluated` is the one sentence
    (render.stored_methods_sentence) that this release does not evaluate stored methods."""
    if tier is None:
        return None
    # Prepaid Pro runs a separate request after the primary check. A signed primary
    # link conveys neither the result of that request nor access to a stored model.
    if tier == 'pro':
        return {'state': 'separate', 'line': PRO_LINE}
    m = model if isinstance(model, dict) and tier in FORMAL_MODEL_TIERS else {}
    found = _drift(m, repository_files)
    # PLAN-GATES-OUT-1: a profile no model is built for reads the same on every plan, before any plan is named
    if found is None and isinstance(profile, str) and profile and profile not in MODEL_PROFILES:
        return {'state': 'not_offered', 'line': NOT_OFFERED_LINE}
    if tier not in FORMAL_MODEL_TIERS:
        out = {'state': 'upgrade', 'line': UPGRADE_LINE}
        if isinstance(upgrade_url, str) and render._UPGRADE_URL.fullmatch(upgrade_url):
            out['url'] = upgrade_url
        return out
    if found is None:
        return {'state': 'not_held', 'line': NOT_HELD_LINE} if model_retention_over else \
            {'state': 'not_built', 'line': NOT_BUILT_LINE}
    state, changed = found
    words, stated = {}, {}
    for c in checks or ():
        if isinstance(c, dict) and c.get('id'):
            words[c['id']] = c.get('waypoint') or (c.get('requirement') or {}).get('sentence')
            if isinstance(c.get('stored_method'), dict) and c['stored_method'].get('claim'):
                stated[c['id']] = c
    branches = []
    readings = m.get('readings') if isinstance(m.get('readings'), dict) else {}
    obs = readings.get('obligations') if isinstance(readings.get('obligations'), dict) else {}
    ob_words = obligation_words if isinstance(obligation_words, dict) else {}
    for row in readings.get('rows') or ():
        if not (isinstance(row, (list, tuple)) and len(row) >= 4 and isinstance(row[0], str)):
            continue
        rid, line = _text(row[0]), row[1] if type(row[1]) is int and row[1] > 0 else None
        fallback = 'requirement line %d' % line if line is not None else 'a requirement row'
        kids = []
        oid, ob = row[2], obs.get(row[2]) if isinstance(row[2], str) else None
        if isinstance(ob, (list, tuple)) and len(ob) >= 3:
            kids.append({'id': _text(oid), 'words': _text(ob_words.get(oid)) or 'the check of this line',
                         'state': ob[0] if ob[0] in STATES else 'not_established',
                         'routes': [_text(r) for r in ob[2] if isinstance(r, str)] if isinstance(ob[2], list) else []})
        bstate = row[3] if row[3] in STATES else 'not_established'
        c = stated.get(rid)
        if c is not None:                    # issue #4213: this check read the model's stated method for the row
            bstate = c['state'] if c.get('state') in STATES else 'not_established'
            kids = [{'id': 'stated-method', 'words': c['stored_method']['claim'], 'state': bstate,
                     'routes': [c['stored_method']['route']] if c['stored_method'].get('route') else []}]
        branches.append({'id': rid, 'words': _text(words.get(rid)) or fallback, 'line': line,
                         'state': bstate, 'checks': kids})
    built = m.get('built_at') if isinstance(m.get('built_at'), str) else m.get('verified_utc')
    commit = m.get('commit') if isinstance(m.get('commit'), str) and render._PR_COMMIT.fullmatch(m['commit']) \
        else None
    out = {'state': state, 'model_id': _text(m.get('model_id')) if isinstance(m.get('model_id'), str) else None,
           'built_at': built if isinstance(built, str) and _BUILT.fullmatch(built) else None,
           'model_commit': commit,
           'scope': [_text(x) for x in m.get('scope') or () if isinstance(x, str) and _text(x)]
           if isinstance(m.get('scope'), list) else [],
           'changed_files': [_text(p) or '' for p in changed], 'changed_count': len(changed),
           'branches': branches, 'remodel': None}
    if state == 'drifted':
        out['remodel'] = _remodel(budget, remodel_quote_usd, remodel_parts, words)
    paid = m.get('paid') if isinstance(m.get('paid'), dict) else {}
    if core and isinstance(paid.get('stored_methods'), list) and paid['stored_methods']:
        out['not_evaluated'] = render.stored_methods_sentence()
    return out


def rollup(goal, states):
    """One goal's reading from its children's requirement states: `declare_proposal.rollup`, word for word, for the
    server, which holds no drafter module (a test holds the two equal). S2-1 ruling T: a child that holds on an assumed
    grade (its state given as the grade, `build`) is counted under the grade's words, never as not decided. SERIES 2
    mend 2: the sentence is render.rollup_words's, the one builder the compiler's roll-up says too."""
    broken = [waypoint for rid, _statement, waypoint in goal['rows'] if states.get(rid) == 'disproven']
    if broken:
        return 'broken: ' + ' '.join(broken)
    return render.rollup_words([states.get(rid) for rid, _statement, _w in goal['rows']], undecided=True)


def goal_map(goals, requirements_text=None):
    """The goal map the Action sends beside the typed requirements (`requirement_goals`) and the server keeps with the
    check: for each goal sent (`declare_proposal.typed_text`), {id, english, line, rows: [[child id, waypoint]]}. The
    line is the goal's line in `requirements_text` (the requirements.md as read), else None; the typed
    statements and every provenance stay out. [] for no goals."""
    out = []
    # PR #2662 round 2: the line is requirements.md's own (as `build` finds it), or None: never the companion's
    # compiled line, which an edit may have moved
    lines = _source_lines(requirements_text, [g for g in goals or () if isinstance(g, dict)
                                              and isinstance(g.get('rows'), list)])[1]
    for g in goals or ():
        if not (isinstance(g, dict) and isinstance(g.get('rows'), list)):
            continue
        line = lines.get(g.get('id')) or _goal_line(g.get('english'), requirements_text)
        out.append({'id': g.get('id'), 'english': g.get('english'), 'line': line if type(line) is int else None,
                    'rows': [[rid, waypoint] for rid, _statement, waypoint in g['rows']]})
    return out


def goals_of(goal_map_value):
    """`build`'s goals ({id, english, line, rows: [(id, None, waypoint)]}) from a kept goal map (`goal_map`), or None
    when it is not one (anything malformed reads as no goals)."""
    if not isinstance(goal_map_value, list) or not goal_map_value:
        return None
    out = []
    for g in goal_map_value:
        try:
            rows = [(rid, None, w) for rid, w in g['rows']]
            if not (isinstance(g['id'], str) and isinstance(g['english'], str) and rows
                    and all(isinstance(r, str) and isinstance(w, str) for r, _s, w in rows)
                    and (g['line'] is None or type(g['line']) is int)):
                return None
        except (KeyError, TypeError, ValueError):
            return None
        out.append({'id': g['id'], 'english': g['english'], 'line': g['line'], 'rows': rows})
    return out


def _row_goal(check):
    return {'id': check['id'], 'sentence': (check['requirement'] or {}).get('sentence') or check['waypoint'],
            'line': (check['requirement'] or {}).get('line'), 'rollup': None,
            'state': check['state'], 'checks': [check['id']],
            **({'assumed_grades': check['assumed_grades']} if check.get('assumed_grades') else {}),
            **({'disproven_grades': check['disproven_grades']} if check.get('disproven_grades') else {})}


def _header(env, repository, commit):
    engine = env.get('engine') if isinstance(env.get('engine'), dict) else {}
    m = render._machines(env)
    refused = [{'machine': _text(r.get('machine')), 'reason': _text(r.get('reason'))}
               for r in (m['refused'] if m else ()) if isinstance(r, dict)]
    repo_ok = render.blob_url('a:1', repository, commit or '0000000') is not None
    return {'profile': _text(env.get('profile')) if isinstance(env.get('profile'), str) else None,
            'check_id': env.get('check_id') if isinstance(env.get('check_id'), str)
            and re.fullmatch(r'[0-9a-f]{32}', env['check_id']) else None,
            'repository': repository if repo_ok else None,
            'commit': commit if isinstance(commit, str) and render._PR_COMMIT.fullmatch(commit) else None,
            'engine': {'commit': _text(engine.get('commit')), 'release': _text(engine.get('release_sha256'))},
            'first_checked_at': _text(env.get('first_checked_at')),
            'colour': env.get('colour') if env.get('colour') in render.COLOURS else None,
            'verdict_line': _text(render.verdict_line(env) or render.first_line(env)),
            'bounds': render._bounds_words(env), 'machines': _text(render.first_line(env)),
            'machines_refused': refused, 'read': _text(render._pr_closing(env, commit).replace('`', ''))}


# ---------- the page ----------
CSS = """:root{--bg:#fbfaf8;--ink:#1d1c1a;--muted:#625d56;--faint:#69635c;--line:#dedad3;--code-bg:#efece6;
--accent:#2f5d8a;--holds:#2e684f;--ne:#805c21;--dis:#9b3b34;
--font-text:-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,Roboto,"Helvetica Neue",Arial,sans-serif;
--font-display:ui-serif,"New York",Georgia,"Times New Roman",serif;
--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--measure:712px;--size-body:16px;--size-title:36px;--size-root:22px;--size-h2:19px;--size-small:14px;
--size-label:12.5px;--size-code:12px;--size-body-sm:15px;--size-title-sm:29px}
@media (prefers-color-scheme: dark){:root{--bg:#141412;--ink:#ece9e3;--muted:#beb8ae;--faint:#ada79e;--line:#363431;
--code-bg:#26241f;--accent:#8fb4dc;--holds:#a3b296;--ne:#c9b07e;--dis:#e0918a}}
*{box-sizing:border-box}html,body{margin:0}
body{overflow-wrap:anywhere;background-color:var(--bg);color:var(--ink);font-family:var(--font-text);
font-size:var(--size-body);line-height:1.65;-webkit-font-smoothing:antialiased}
main{max-width:var(--measure);margin:0 auto;padding:56px 16px 72px}
h1{font-family:var(--font-display);font-size:var(--size-title);line-height:1.2;margin:0 0 12px;font-weight:300}
.lede{margin:8px 0}.context{font-size:var(--size-small);color:var(--muted);margin:0 0 18px}
.tools{display:flex;gap:18px;margin:18px 0 0;font-size:var(--size-small)}
.tools a{color:var(--muted)}.tools a:hover{color:var(--accent);text-decoration:none}
header{margin-bottom:24px}
section{border-top:1px solid var(--line);padding:20px 0}
section h2{font-family:var(--font-display);font-size:var(--size-root);font-weight:400;margin:0 0 8px}
.group>summary{padding:10px 0 10px 20px;font-weight:550}
.group>summary::before{top:1.2em}
.group .group>summary,.evidence>summary{font-size:var(--size-small);font-weight:400;color:var(--accent)}
.group .sum{margin-left:20px}.note strong{color:var(--ink)}
.callout{border-left:3px solid var(--dis);padding-left:14px}
.context strong{letter-spacing:.04em;color:var(--ink)}
.sum{color:var(--muted);margin:6px 0 0;font-size:var(--size-small)}
.row{display:flex;align-items:baseline;column-gap:16px;flex-wrap:wrap}
.row .t{flex:1 1 60%;order:1}.row .w{order:2;margin-left:auto}.row .tag{order:3;flex-basis:100%}
.w{font-size:var(--size-small)}
.w-holds{color:var(--holds)}.w-not_established{color:var(--ne)}.w-disproven{color:var(--dis)}
.t{overflow-wrap:anywhere;min-width:0}
.tag{color:var(--faint);font-family:var(--font-mono);font-size:var(--size-label)}
.roll{color:var(--muted);font-size:var(--size-small)}
ul{list-style:none;margin:0;padding:0}
ul.tree{margin:12px 0 0}
ul.tree>li{padding:12px 0;border-top:1px solid var(--line)}ul.tree>li:first-child{border-top:0}
ul.tree ul.tree{margin:4px 0 8px 3px;padding-left:16px;border-left:1px solid var(--line)}
ul.tree ul.tree>li{padding:9px 0;font-size:var(--size-small)}
details>summary{cursor:pointer;list-style:none;position:relative;padding-left:18px}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:'';position:absolute;left:0;top:.62em;width:6px;height:6px;
border-right:1px solid var(--faint);border-bottom:1px solid var(--faint);transform:rotate(-45deg)}
details[open]>summary::before{transform:rotate(45deg)}
details>summary:hover .t,details>summary:hover .roll{color:var(--accent)}
details>summary:focus-visible{outline:1px solid var(--accent);outline-offset:4px}
details[open]>summary{margin-bottom:6px}
main:has(#expand-all:target) details::details-content{content-visibility:visible}
main:has(#expand-all:target) details>summary::before{transform:rotate(45deg)}
ul.ev{margin:4px 0 4px 18px;padding-left:16px;border-left:1px solid var(--line);color:var(--muted);
font-size:var(--size-small)}ul.ev li{padding:3px 0}
ul.ev b{color:var(--ink);font-weight:500}
li.n-disproven>details>summary .t,li.n-disproven>.row .t{color:var(--ink)}
code{font-family:var(--font-mono);font-size:var(--size-code);background-color:var(--code-bg);color:var(--ink);
padding:1px 6px;border-radius:3px;overflow-wrap:anywhere}
a{color:var(--accent);text-decoration:none}a code{color:var(--accent)}a:hover{text-decoration:underline;text-underline-offset:3px}
a:focus-visible{outline:1px solid var(--accent);outline-offset:3px}
q{color:var(--ink)}
.note{color:var(--muted);font-size:var(--size-small);margin:20px 0 0}
dl.facts{display:grid;grid-template-columns:max-content 1fr;gap:6px 20px;margin:0;font-size:var(--size-small)}
dl.facts dt{color:var(--muted)}dl.facts dd{margin:0;overflow-wrap:anywhere}
footer{color:var(--faint);font-size:var(--size-label);padding-top:20px;border-top:1px solid var(--line)}
.l2-drifted ul.tree{opacity:.55}
.remodel{border-top:1px solid var(--line);margin-top:24px;padding-top:18px;font-size:var(--size-small)}
.remodel p{margin:0 0 10px}
@media (max-width:720px){body{font-size:var(--size-body-sm)}h1{font-size:var(--size-title-sm)}
main{padding:32px 18px 48px}dl.facts{grid-template-columns:1fr}dl.facts dd{margin-bottom:6px}
.row .t{flex-basis:100%}.row .w{margin:0}.row .tag{flex-basis:auto}}"""
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'; form-action 'none'"


def _e(value):
    return html.escape('' if value is None else str(value), quote=True)


def _pill(state, grades=None):
    """A state's pill; S2-1: a node standing on an assumed grade (`assumed_grades`) reads its grades in the tree's
    words (render.grades_words) on its state's pill, never holds."""
    state = state if state in STATES else 'not_established'
    words = render.grades_words(grades) if grades else STATE_WORDS[state]
    return '<span class="w w-%s">%s</span>' % (state, _e(words))


def _loc(loc):
    text = '<code>%s</code>' % _e(loc.get('text'))
    href = loc.get('href')
    if isinstance(href, str) and _BLOB.fullmatch(href):
        return '<a href="%s">%s</a>' % (_e(href), text)
    return text


def _evidence_html(c):
    ev, items = c.get('evidence') or {}, []
    req = c.get('requirement')
    grades = c.get('assumed_grades') or c.get('disproven_grades')
    if grades:     # S2-1 ruling T (and PRE-PIN-WORDS-1 part I): it leads with its grade's words and the line beneath
        words = _e(render.grades_words(grades).capitalize())
        items.append('<b>%s:</b> %s' % (words, _e('; '.join(ev['assumes']))) if ev.get('assumes') else '<b>%s</b>' % words)
    if c['state'] == 'disproven':
        if ev.get('what'):
            items.append('<b>What the change does:</b> %s' % _e(ev['what']))
        if ev.get('witness'):
            items.append('<b>Counterexample:</b> %s' % _e(ev['witness']))
    elif c.get('plain_checked') and (c['state'] == 'holds' or c.get('assumed_grades')) and (
            c.get('obligation') not in _ADMISSION_NAMES or c['plain_checked'] != c.get('waypoint')):
        items.append('<b>What was read:</b> %s' % _e(c['plain_checked']))
    if ev.get('locators'):
        items.append('at %s' % ', '.join(_loc(x) for x in ev['locators']))
    for f in ev.get('facts') or ():
        items.append(_e(f))
    records = []
    for p in ev.get('premises') or ():
        record = '<b>%s:</b> <code>%s</code>%s' % (_e(PREMISE_LABEL), _e(p['id']),
                   ''.join('; %s: %s' % (_e(k), _e(v)) for k, v in p['members']))
        if re.fullmatch(r'[0-9a-f]{64}', p['id']):
            fields = dict(p['members'])
            statement = fields.get('statement') or fields.get('label')
            if statement:
                items.append('<b>Assumption</b> &middot; %s' % _e(statement))
            records.append(record)
        else:
            items.append(record)
    if ev.get('premises_not_shown'):
        items.append('<b>%s:</b> %d %s' % (_e(PREMISE_LABEL), ev['premises_not_shown'], _e(PREMISES_NOT_SHOWN)))
    if c['state'] == 'holds' or c.get('assumed_grades'):
        if ev.get('basis'):
            items.append('<b>%s:</b> %s' % (_e(BASIS_LABEL), _e(ev['basis'])))
        for w in ev.get('unproved') or ():
            items.append('<b>%s:</b> %s' % (_e(UNPROVED_LABEL), _e(w)))
        if ev.get('unproved_not_shown'):
            items.append('<b>%s:</b> %d %s' % (_e(UNPROVED_LABEL), ev['unproved_not_shown'], _e(PREMISES_NOT_SHOWN)))
        if ev.get('theorem'):
            items.append('<b>%s:</b> <code>%s</code> in <code>%s</code>' % (
                _e(THEOREM_LABEL), _e(ev['theorem']['name']), _e(ev['theorem']['file'])))
        for x in ev.get('limits') or ():
            items.append('<b>%s:</b> %s' % (_e(LIMIT_LABEL), _e(x)))
        if ev.get('limits_not_shown'):
            items.append('<b>%s:</b> %d %s' % (_e(LIMIT_LABEL), ev['limits_not_shown'], _e(PREMISES_NOT_SHOWN)))
        for x in ev.get('held_at') or ():
            items.append('<b>%s:</b> %s' % (_e(HELD_LABEL), _e(HELD_PAIR % (x['release'], x['from']))))
        if ev.get('held_at_not_shown'):
            items.append('<b>%s:</b> %d %s' % (_e(HELD_LABEL), ev['held_at_not_shown'], _e(PREMISES_NOT_SHOWN)))
    if ev.get('bound'):
        items.append('holds within: %s' % _e(ev['bound']))
    if c['state'] == 'not_established' and not c.get('assumed_grades'):
        if ev.get('reason_class') == 'line_not_matched':
            items.append('Assure has no matching check for this requirement. Review it separately.')
        else:
            items.append('<b>Not decided:</b> %s' % _e(ev.get('reason')))
            if ev.get('action'):
                items.append('<b>Next:</b> %s' % _e(ev['action']))
    if req and req.get('sentence') and (c.get('obligation') not in _ADMISSION_NAMES or req['sentence'] != c.get('waypoint')):
        where = 'requirement %s%s' % (_e(req.get('id')), ', <code>requirements.md:%d</code>' % req['line']
                                      if type(req.get('line')) is int else '')
        items.append('%s: <q>%s</q>' % (where, _e(req['sentence'])))
    if c['state'] == 'disproven' and ev.get('remedy'):
        items.append('<b>Fix:</b> %s' % _e(ev['remedy']))
    if records:
        items.append('<details class="evidence"><summary>Assumption records and identifiers</summary>%s</details>'
                     % '<br>'.join(records))
    return '<ul class="ev">%s</ul>' % ''.join('<li>%s</li>' % i for i in items)


def _open(state):
    """Keep counterexamples visible."""
    return '<details open>' if state == 'disproven' else '<details>'


def _check_html(c):
    return ('<li class="n n-%s">%s<summary><div class="row">%s<span class="t">%s</span><span class="tag">%s'
            '</span></div></summary>%s</details></li>' % (c['state'], _open(c['state']),
                                                         _pill(c['state'], c.get('assumed_grades')
                                                               or c.get('disproven_grades')),
                                                         _e(c['waypoint']),
                                                         _e(c['id']), _evidence_html(c)))


def _sum(counts):
    """The counts in words; S2-1 ruling T: each assumed grade's count after the holds, in the grade's words."""
    graded = ''.join(' &middot; %d %s' % (counts[g], _e(render.label(g))) for g in ASSUMED_HOLDS if counts.get(g))
    return ('%d hold%s &middot; %d not established &middot; %d disproven &middot; %d checks'
            % (counts['holds'], graded, counts['not_established'], counts['disproven'], counts['checks']))


def _money(value):
    return '$%.2f' % value


def _plural(n, one, many):
    return '%d %s' % (n, one if n == 1 else many)


def _branch_html(b):
    """One part of the model: its row, opening to the model's reading of the check that reads it (when it has one)."""
    row = '<div class="row">%s<span class="t">%s</span><span class="tag">%s%s</span></div>' % (
        _pill(b['state']), _e(b['words']), _e(b['id']),
        ' &middot; requirements.md:%d' % b['line'] if type(b.get('line')) is int else '')
    kids = b.get('checks') or []
    if not kids:
        return '<li class="n n-%s">%s</li>' % (b['state'], row)
    items = []
    for k in kids:
        ev = ''
        if k['state'] == 'disproven' and k.get('routes'):
            ev = '<ul class="ev"><li><b>Counterexample:</b> %s</li></ul>' % ', '.join(
                '<code>%s</code>' % _e(r) for r in k['routes'][:MAX_NAMED])
        items.append('<li class="n n-%s"><div class="row">%s<span class="t">%s</span><span class="tag">%s</span></div>%s'
                     '</li>' % (k['state'], _pill(k['state']), _e(k['words']), _e(k['id']), ev))
    return ('<li class="n n-%s">%s<summary>%s</summary><ul class="tree">%s</ul></details></li>'
            % (b['state'], _open(b['state']), row, ''.join(items)))


def _model_html(fm):
    """Layer 2's section (`formal_model`): one line without a model; else the model's date, whether it is current
    against this run's code, the files changed since it was modelled, its parts and, when it drifted, the Remodel
    control: the planned call with its cost against the remaining budget. Words only; the page never acts."""
    out = ['<section aria-labelledby="s-model">', '<h2 id="s-model">Formal model</h2>']
    if fm.get('state') not in ('current', 'drifted', 'unknown'):
        line = UPGRADE_LINE if fm.get('state') == 'upgrade' else fm.get('line')
        return out + ['<p class="note">%s</p>' % _e(line), '</section>']
    out.append('<div class="l2 l2-%s">' % _e(fm['state']))
    when = ' on %s' % _e(fm['built_at'][:10]) if fm.get('built_at') else ''
    at = ' from commit %s' % _e(fm['model_commit'][:7]) if fm.get('model_commit') else ''
    scope = ', covering %s' % _e(', '.join(fm['scope'])) if fm.get('scope') else ''
    if fm['state'] == 'current':
        out.append('<div class="root"><p class="t">Current for this run; every file the model read is unchanged since '
                   'it was modelled.</p><p class="sum">Modelled%s%s%s.</p></div>' % (when, at, scope))
    elif fm['state'] == 'drifted':
        n = fm.get('changed_count') or 0
        out.append('<div class="root"><p class="t">%s since this was modelled</p><p class="sum">Modelled%s%s%s. The '
                   'parts below read the earlier code until it is remodelled.</p></div>'
                   % (_plural(n, 'file changed', 'files changed'), when, at, scope))
        names = fm.get('changed_files') or []
        more = len(names) - MAX_CHANGED
        out.append('<details><summary><span class="roll">The changed files</span></summary><ul class="ev">%s%s</ul>'
                   '</details>' % (''.join('<li><code>%s</code></li>' % _e(x) for x in names[:MAX_CHANGED]),
                                   '<li>and %d more</li>' % more if more > 0 else ''))
    else:
        out.append('<div class="root"><p class="t">Modelled%s%s%s</p><p class="sum">This run\'s file list was not '
                   'read, so whether the code changed since is not established.</p></div>' % (when, at, scope))
    if isinstance(fm.get('not_evaluated'), str):      # PRE-PIN-WORDS-1: stored methods are not evaluated here
        out.append('<p class="note">%s</p>' % _e(fm['not_evaluated']))
    branches = fm.get('branches') or []
    if branches:
        rows = ''.join(_branch_html(b) for b in branches)
        out.append('<details><summary><span class="roll">%s of the model</span></summary><ul class="tree">%s</ul>'
                   '</details>' % (_plural(len(branches), 'part', 'parts'), rows))
    r = fm.get('remodel')
    if fm['state'] == 'drifted' and isinstance(r, dict):
        out.append('<div class="remodel"><p><b>Remodel:</b> make the call <code>%s</code>%s. It quotes the cost '
                   'before anything runs.</p>' % (_e(r.get('route')), ' (the planned route)'
                                                  if r.get('route_planned') is not False else ''))
        if r.get('quote_usd') is not None:
            out.append('<p>A remodel is modelled at %s.</p>' % _money(r['quote_usd']))
        if r.get('remaining_usd') is not None:
            out.append('<p>Remaining budget: %s (the %s allowance plus your %s spending limit, less %s '
                       'spent).</p>' % (_money(r['remaining_usd']), _money(r['allowance_usd']),
                                        _money(r['overage_usd']), _money(r['spent_usd'])))
        if r.get('fits') is True:
            out.append('<p>The remodel fits within the remaining budget.</p>')
        elif r.get('fits') is False:
            out.append('<p>The remodel does not fit the remaining budget.%s Raising the spending limit by %s covers '
                       'it.</p>' % (' Not covered within it: %s.' % '; '.join(
                           '%s (%s)' % (_e(u['words']), _money(u['usd'])) for u in r['uncovered'])
                                    if r.get('uncovered') else '', _money(r['extend_usd'])))
        out.append('<p>Nothing runs and nothing is charged until you make that call.</p></div>')
    return out + ['</div>', '</section>']


_ADMISSION_NAMES = {
    'ADMISSION-KEY': 'API key verification',
    'ADMISSION-SESSION': 'Browser session lookup',
    'ADMISSION-ANONYMOUS-HTTP': 'Anonymous trial requests',
    'ADMISSION-ANONYMOUS-MCP': 'Anonymous MCP requests',
}


def check_name(obligation, fallback):
    return _ADMISSION_NAMES.get(obligation, fallback)


def _goal_html(g, by_id):
    tag = _e(g.get('id')) + (' &middot; requirements.md:%d' % g['line'] if type(g.get('line')) is int else '')
    children = [by_id[i] for i in g.get('checks') or () if i in by_id]
    title = g.get('sentence')
    if len(children) == 1 and children[0]['id'] == g['id'] and g['state'] != 'disproven':
        title = check_name(children[0].get('obligation'), title)
    return ('<li class="g n-%s">%s<summary><div class="row">%s<span class="t">%s</span>'
            '<span class="tag">%s</span></div>%s</summary><ul class="tree">%s</ul></details></li>'
            % (g['state'], _open(g['state']), _pill(g['state'], g.get('assumed_grades') or g.get('disproven_grades')),
               _e(title), tag, '<div class="roll">%s</div>' % _e(g['rollup']) if g.get('rollup') else '',
               ''.join(_check_html(c) for c in children)))


def _proposal_state(row):
    if row.get('status') == 'DISPROVEN':
        return 'Contradicted'
    if row.get('oracle_verified') is True:
        if row.get('status') == 'HOLDS':
            return 'Supported'
        if row.get('status') in ('HOLDS under named premises', 'HOLDS (proved under named premises)'):
            return 'Supported under named assumptions'
    return 'Unresolved'


_PRO_RULE_PREFIX = re.compile(r'^([A-Za-z][A-Za-z0-9_.-]{0,24})(?:\s*\[[^\]\n]{1,40}\])?\s*:\s*(.*)$')


# Shared by the PR and HTML renderers. Never discard a different requirement at the same line.
def _pro_split_rule(sentence, fallback_id=None):
    """Split an optional leading rule ID (`R5:` or `B11 [auth]:`) without duplicating it."""
    text = str(sentence or '').strip()
    rid = str(fallback_id).strip() if isinstance(fallback_id, str) and fallback_id.strip() else ''
    match = _PRO_RULE_PREFIX.match(text)
    if match:
        head_id, rest = match.group(1), match.group(2).strip()
        if not rid or rid == head_id:
            return head_id, rest or text
    return rid, text


def _pro_same_requirement(goal, suggestion):
    """The proposed reading may keep the ID and scope in the sentence. Require the same line and exact words."""
    line, text = goal.get('line'), goal.get('sentence')
    source = suggestion.get('requirement_line')
    if type(line) is not int or type(source) is not int or line <= 0 or source != line:
        return False
    if not isinstance(text, str) or not text.strip():
        return False
    sentence = suggestion.get('sentence')
    if sentence == text:
        return True
    rid, tag = goal.get('id'), goal.get('tag')
    if not isinstance(rid, str) or not rid:
        return False
    if tag is None:
        return sentence == f'{rid}: {text}'
    return (isinstance(tag, dict) and set(tag) == {'profile'} and isinstance(tag['profile'], str)
            and sentence == f"{rid} [{tag['profile']}]: {text}")


def _pro_goal_matches(goal, row):
    """Match a direct check to a proposed interpretation for deduplication without relaxing strict `_pro_same_requirement`."""
    if _pro_same_requirement(goal, row):
        return True
    g_line, r_line = goal.get('line'), row.get('requirement_line')
    if type(g_line) is int and g_line > 0 and type(r_line) is int and r_line > 0 and g_line != r_line:
        return False
    g_text = str(goal.get('sentence') or '').strip()
    r_text = str(row.get('sentence') or '').strip()
    if not g_text or not r_text:
        return False
    if r_text == g_text:
        return True
    rid = goal.get('id')
    if isinstance(rid, str) and rid.strip():
        rid_clean = rid.strip()
        if r_text == f'{rid_clean}: {g_text}':
            return True
        tag = goal.get('tag')
        if isinstance(tag, dict) and isinstance(tag.get('profile'), str) and r_text == f"{rid_clean} [{tag['profile']}]: {g_text}":
            return True
        r_id, r_body = _pro_split_rule(r_text, row.get('id'))
        if r_id == rid_clean and r_body == g_text:
            return True
    return False


def _pro_witness_text(row):
    explicit_loc = ''
    path = row.get('path') or row.get('file') or row.get('location')
    line = row.get('code_line') if type(row.get('code_line')) is int else row.get('line')
    if isinstance(path, str) and path.strip():
        explicit_loc = '%s:%d' % (path.strip(), line) if type(line) is int and line > 0 else path.strip()

    def _extract(val):
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, dict):
            loc = ''
            p = val.get('path') or val.get('file')
            ln = val.get('line')
            if isinstance(p, str) and p.strip():
                loc = '%s:%d' % (p.strip(), ln) if type(ln) is int and ln > 0 else p.strip()
            for k in ('summary', 'message', 'detail', 'reason', 'snippet', 'evidence', 'explanation'):
                part = val.get(k)
                if isinstance(part, str) and part.strip():
                    return ('%s: %s' % (loc, part.strip())) if loc else part.strip()
            if loc:
                return loc
        return ''

    body = ''
    for k in ('witness', 'counterexample', 'finding', 'reading'):
        found = _extract(row.get(k))
        if found:
            body = found
            break
    if not body:
        for sub in row.get('sub_claims') or ():
            if isinstance(sub, dict) and sub.get('status') == 'DISPROVEN':
                for k in ('witness', 'counterexample', 'reason', 'evidence', 'canonical_claim'):
                    found = _extract(sub.get(k))
                    if found:
                        body = found
                        break
                if body:
                    break
        if not body:
            body = _extract(row.get('reason')) or _extract(row.get('canonical_claim'))
    if explicit_loc and body and not body.startswith(explicit_loc):
        return '%s — %s' % (explicit_loc, body)
    return body or explicit_loc or 'Contradicted by checked code.'


def _pro_row_html(entry):
    state = entry['state']
    pill = ('<span class="w w-disproven">disproven &middot; under named assumptions</span>'
            if state == 'disproven'
            else '<span class="w w-holds">holds &middot; under named assumptions</span>')
    rid = entry.get('id') or 'Requirement'
    line = entry.get('line')
    tag = _e(rid) + (' &middot; requirements.md:%d' % line if type(line) is int and line > 0 else '')
    title = entry.get('sentence') or 'Checked interpretation'
    ev = []
    if state == 'disproven' and entry.get('witness'):
        ev.append('<li><b>Counterexample:</b> %s</li>' % _e(entry['witness']))
    if entry.get('paired_core_holds'):
        ev.append('<li><b>Direct check conflict:</b> A direct check supported this requirement; verify before editing code.</li>')
    if entry.get('reading') and entry.get('reading') != entry.get('witness'):
        ev.append('<li><b>Reading:</b> %s</li>' % _e(entry['reading']))
    premises = entry.get('premises') or ()
    if premises:
        ev.append('<li><b>Assumptions about intent and observed behavior:</b> %s</li>' % _e('; '.join(premises)))
    else:
        ev.append('<li><b>Basis:</b> This result assumes the interpretation matches your intent and the observations are complete.</li>')
    opened = ' open' if state == 'disproven' else ''
    return ('<li class="g n-%s"><details%s><summary><div class="row">%s<span class="t">%s</span>'
            '<span class="tag">%s</span></div></summary><ul class="ev">%s</ul></details></li>'
            % (state, opened, pill, _e(title), tag, ''.join(ev)))


def _merge_pro_view(goals, pro):
    """Merge Core goals with Pro rows using the exact PR comment deduplication & fail-closed rules."""
    if not isinstance(pro, dict) or pro.get('status') not in ('ok', 'paused', 'credit_exhausted'):
        return None
    raw_rows = pro.get('requirements')
    if not isinstance(raw_rows, list) or not raw_rows:
        return None
    core_disproven = [g for g in goals if not g.get('assumed_grades') and g.get('state') == 'disproven']
    core_holds = [g for g in goals if not g.get('assumed_grades') and g.get('state') == 'holds']
    core_assumed = [g for g in goals if g.get('assumed_grades')]
    core_unresolved = [g for g in goals if not g.get('assumed_grades') and g.get('state') == 'not_established']

    pro_disproven = []
    pro_holds = []
    matched_unresolved = set()
    extra_unresolved = []

    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        pstate = _proposal_state(row)
        rid, sent = _pro_split_rule(row.get('sentence'), row.get('id'))
        req_line = row.get('requirement_line') if type(row.get('requirement_line')) is int else None
        premises = [p for p in (row.get('premises') or ()) if isinstance(p, str) and p.strip()]
        reading = _text(row.get('reading'))
        paired_holds = any(_pro_same_requirement(h, row) for h in core_holds)

        if pstate == 'Contradicted':
            if any(_pro_goal_matches(d, row) for d in core_disproven):
                continue
            for idx, ug in enumerate(core_unresolved):
                if idx not in matched_unresolved and _pro_goal_matches(ug, row):
                    matched_unresolved.add(idx)
                    if not rid and ug.get('id'):
                        rid = _text(ug.get('id'))
                    if req_line is None and type(ug.get('line')) is int:
                        req_line = ug['line']
                    if not sent and ug.get('sentence'):
                        sent = _text(ug.get('sentence'))
                    break
            pro_disproven.append({
                'state': 'disproven', 'id': rid, 'line': req_line, 'sentence': sent,
                'witness': _pro_witness_text(row), 'reading': reading, 'premises': premises,
                'paired_core_holds': paired_holds,
            })
            continue

        if pstate in ('Supported', 'Supported under named assumptions'):
            if any(_pro_goal_matches(h, row) for h in core_holds) or any(_pro_goal_matches(h, row) for h in core_assumed):
                continue
            if any(_pro_goal_matches(d, row) for d in core_disproven):
                continue
            for idx, ug in enumerate(core_unresolved):
                if idx not in matched_unresolved and _pro_goal_matches(ug, row):
                    matched_unresolved.add(idx)
                    if not rid and ug.get('id'):
                        rid = _text(ug.get('id'))
                    if req_line is None and type(ug.get('line')) is int:
                        req_line = ug['line']
                    if not sent and ug.get('sentence'):
                        sent = _text(ug.get('sentence'))
                    break
            pro_holds.append({
                'state': 'holds', 'id': rid, 'line': req_line, 'sentence': sent,
                'reading': reading, 'premises': premises, 'paired_core_holds': False,
            })
            continue

        if (any(_pro_goal_matches(h, row) for h in core_holds)
                or any(_pro_goal_matches(h, row) for h in core_assumed)
                or any(_pro_goal_matches(d, row) for d in core_disproven)
                or any(_pro_goal_matches(ug, row) for ug in core_unresolved)):
            continue
        extra_unresolved.append({
            'id': rid or 'Requirement', 'line': req_line, 'sentence': sent or 'Proposed interpretation',
            'state': 'not_established', 'checks': [],
            'rollup': reading or 'This interpretation has no verified result.',
        })

    n_core_holds = len(core_holds)
    n_core_assumed = len(core_assumed)
    n_pro_holds = len(pro_holds)
    n_disproven = len(core_disproven) + len(pro_disproven)
    n_overlap = sum(1 for item in pro_disproven if item.get('paired_core_holds'))
    n_holds = n_core_holds + n_core_assumed + n_pro_holds
    n_unresolved = (len(core_unresolved) - len(matched_unresolved)) + len(extra_unresolved)
    n_total = n_disproven + n_holds - n_overlap + n_unresolved
    return {
        'pro_disproven': pro_disproven,
        'pro_holds': pro_holds,
        'extra_unresolved': extra_unresolved,
        'matched_unresolved_ids': {id(core_unresolved[i]) for i in matched_unresolved},
        'n_disproven': n_disproven,
        'n_holds': n_holds,
        'n_core_holds': n_core_holds,
        'n_core_assumed': n_core_assumed,
        'n_pro_holds': n_pro_holds,
        'n_unresolved': n_unresolved,
        'n_total': n_total,
    }


def proposed_results(pro):
    """Count independently checked proposals, never as decisions on the original requirements."""
    if not isinstance(pro, dict) or pro.get('status') != 'ok':
        return None
    rows = pro.get('requirements')
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        return None
    states = [_proposal_state(r) for r in rows]
    conflicts = [r for r, state in zip(rows, states) if state == 'Contradicted']
    line = '%d supported, %d contradicted, %d unresolved.' % (
        states.count('Supported'), len(conflicts), states.count('Unresolved'))
    conditional = states.count('Supported under named assumptions')
    if conditional:
        line += ' %d more supported under named assumptions.' % conditional
    return line, conflicts


def _overview(t, by_id, pro, merged=None):
    goals, other = t.get('goals') or [], t.get('other_checks') or []
    h = t.get('header') or {}
    counts = _counts(goals or other) if goals or other else t.get('counts') or _counts([])
    noun = 'requirement' if goals else 'check'
    has_pro_decided = bool(merged)
    eff_disproven = merged['n_disproven'] if has_pro_decided else counts['disproven']
    eff_holds = merged['n_holds'] if has_pro_decided else counts['holds']
    eff_total = merged['n_total'] if has_pro_decided else counts['checks']
    title = '%d of %s supported' % (eff_holds, _plural(eff_total, noun, noun + 's'))
    if t.get('no_reading') or not eff_total:
        title = 'No result available'
    elif eff_disproven:
        title = '%s contradicted by the code' % _plural(eff_disproven, noun, noun + 's')
    scope = 'Authentication' if h.get('profile') == 'python-auth-declared-model' else 'Code check'
    context = [scope, h.get('repository'), (h.get('commit') or '')[:7]]
    out = ['<p class="context"><strong>Assure</strong> &middot; %s</p>'
           % ' &middot; '.join(_e(v) for v in context if v), '<h1>%s</h1>' % _e(title)]
    if has_pro_decided:
        hold_word = '1 holds' if eff_holds == 1 else '%d hold' % eff_holds
        parts = ['%d disproven' % eff_disproven]
        detail = []
        if merged['n_core_holds']:
            detail.append('%d direct' % merged['n_core_holds'])
        if merged['n_core_assumed']:
            detail.append('%d assumed' % merged['n_core_assumed'])
        if merged['n_pro_holds']:
            detail.append('%d under stated assumptions' % merged['n_pro_holds'])
        parts.append('%s (%s)' % (hold_word, ', '.join(detail)) if detail else hold_word)
        parts.append('%d not established' % merged['n_unresolved'])
        out.append('<p class="sum">%s</p>' % ' &middot; '.join(parts))
    elif goals:
        assumed = sum(bool(g.get('assumed_grades')) for g in goals)
        holds = sum(g.get('state') == 'holds' and not g.get('assumed_grades') for g in goals) + assumed
        pending = sum(g.get('state') == 'not_established' and not g.get('assumed_grades') for g in goals)
        out.append('<p class="sum">%d disproven &middot; %d hold &middot; %d not established</p>'
                   % (eff_disproven, holds, pending))
    if t.get('no_reading'):
        out.append('<p class="callout">%s</p>' % _e(t['no_reading']))
    if h.get('machines_refused'):
        out.append('<p class="callout">Assure could not read part of this change. See what Assure read below.</p>')
    if eff_disproven:
        out.append('<p class="callout">Review the evidence below before merging.</p>')
    if goals and any(c['state'] == 'disproven' for c in other):
        out.append('<p class="callout">A built-in check found a counterexample. Review it below.</p>')
    judged = sum(c['state'] == 'holds' and c['evidence'].get('basis') == 'judgement' for c in by_id.values())
    if judged:
        if all(c.get('obligation') in _ADMISSION_NAMES for c in by_id.values() if c['state'] == 'holds'):
            out.append('<p class="lede">These results depend on assumptions about Python and the account stores.</p>')
        else:
            out.append('<p class="lede">%s on judgement. Open a result to see the assumptions and limits.</p>'
                       % _plural(judged, 'check relies', 'checks rely'))
    conditional = sum(counts.get(k, 0) for k in ASSUMED_HOLDS)
    if conditional:
        grades = [k for k in ASSUMED_HOLDS if counts.get(k)]
        out.append('<p class="lede">%s only under named assumptions. %s</p>'
                   % (_plural(conditional, 'result holds', 'results hold'), _pill('not_established', grades)))
    pending = merged['n_unresolved'] if has_pro_decided else counts['not_established']
    if pending:
        if has_pro_decided:
            matched_ids = merged['matched_unresolved_ids']
            unmatched = sum(
                1 for g in goals
                if g.get('state') == 'not_established' and id(g) not in matched_ids
                and any(by_id.get(cid, {}).get('evidence', {}).get('reason_class') == 'line_not_matched'
                        for cid in (g.get('checks') or ()))
            )
        else:
            unmatched = sum(c['evidence'].get('reason_class') == 'line_not_matched' for c in by_id.values())
        if goals and pending == unmatched and all(g.get('checks') == [g['id']] for g in goals):
            out.append('<p class="lede">Assure found no matching check for %s. Review %s separately.</p>'
                       % (_plural(pending, 'requirement', 'requirements'), 'it' if pending == 1 else 'them'))
        else:
            out.append('<p class="lede">%s unresolved. Open the results below to see why.</p>'
                       % _plural(pending, noun + ' is', noun + 's are'))
    proposed = proposed_results(pro)
    if proposed:
        out.append('<details class="group"><summary>Inspect interpretations and their assumptions</summary>'
                   '<p>Each result below applies only to the suggested interpretation.</p><ul class="tree">')
        for row in sorted(pro['requirements'], key=lambda r: _proposal_state(r) != 'Contradicted'):
            reading = _text(row.get('reading')) or 'No further explanation was provided.'
            out.append('<li><details><summary><b>%s</b> &middot; %s</summary><p>%s</p></details></li>'
                       % (_proposal_state(row), _e(_text(row.get('sentence'))), _e(reading)))
        out.append('</ul></details>')
    elif (t.get('formal_model') or {}).get('state') == 'separate':
        out.append('<p class="note">%s</p>' % _e(t['formal_model'].get('line')))
    return out


def render_html(tree, *, pro=None):
    """The page for `tree` (module docstring): the header, the goals (each opening to its checks and evidence), the
    other checks the profile reads, what is not decided yet grouped by plain reason with the action that decides it,
    and what Assure read. One static document, no script, every value escaped."""
    t = tree if isinstance(tree, dict) else {}
    h, counts = t.get('header') or {}, t.get('counts') or {s: 0 for s in STATES + ('checks',)}
    by_id = {c['id']: c for c in t.get('checks') or ()}
    goals = t.get('goals') or []
    merged = _merge_pro_view(goals, pro)
    out = ['<!doctype html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="color-scheme" content="light dark">',
           '<title>Assure proof tree</title>', '<style>%s</style>' % CSS, '</head>', '<body>', '<main>',
           '<header>', *_overview(t, by_id, pro, merged=merged),
           '<p class="tools"><a id="expand-all" href="#expand-all">Expand all</a>'
           '<a id="collapse" href="#collapse">Collapse</a></p></header>']
    out += ['<section aria-labelledby="s-goals">', '<h2 id="s-goals">%s</h2>'
            % ('Your requirements' if goals else 'Results')]
    matched_ids = merged['matched_unresolved_ids'] if merged else set()
    pro_disproven = merged['pro_disproven'] if merged else []
    pro_holds = merged['pro_holds'] if merged else []
    groups = [('disproven', 'Contradicted by the code'), ('holds', 'Supported'),
              ('pro_holds', 'Supported under named assumptions'),
              ('assumed', 'Depends on named assumptions'), ('not_established', 'Unresolved')]
    for state, label in groups:
        if state == 'pro_holds':
            if not pro_holds:
                continue
            opened = ' open' if len(pro_holds) <= 5 else ''
            out += ['<details class="group"%s><summary>%s &middot; %d</summary>' % (opened, label, len(pro_holds)),
                    '<ul class="tree">%s</ul>' % ''.join(_pro_row_html(item) for item in pro_holds), '</details>']
            continue
        group = [g for g in goals
                 if ('assumed' if g.get('assumed_grades') else g['state']) == state
                 and not (state == 'not_established' and id(g) in matched_ids)]
        if merged and state == 'not_established':
            group.extend(merged['extra_unresolved'])
        extra_html = [_pro_row_html(item) for item in pro_disproven] if state == 'disproven' else []
        total_in_group = len(group) + len(extra_html)
        if not total_in_group:
            continue
        opened = ' open' if state == 'disproven' or (state == 'holds' and total_in_group <= 5) else ''
        out += ['<details class="group"%s><summary>%s &middot; %d</summary>' % (opened, label, total_in_group),
                '<ul class="tree">%s</ul>' % (''.join(_goal_html(g, by_id) for g in group) + ''.join(extra_html)),
                '</details>']
    if t.get('note'):
        out.append('<p class="note">%s</p>' % _e(t['note']))
    out.append('</section>')
    if t.get('other_checks'):
        oc = t['other_checks']
        n = _counts(oc)
        out += ['<section aria-labelledby="s-other"><details class="group"%s>'
                % (' open' if n['disproven'] or not goals else ''),
                '<summary id="s-other">Built-in checks &middot; %d</summary>' % len(oc),
                '<p class="sum">%s</p>' % _sum(n),
                '<ul class="tree">%s</ul>' % ''.join(_check_html(c) for c in oc), '</details></section>']
    if t.get('not_decided'):
        out += ['<section aria-labelledby="s-nd"><details class="group">',
                '<summary id="s-nd">Why some checks are unresolved</summary>', '<ul class="tree">']
        for g in t['not_decided']:
            if g['checks'] and all(x.get('cause') == 'line_not_matched' for x in g['checks']):
                g = dict(g, reason='No matching check', action='Review these requirements separately.',
                         checks=[dict(x, action=None) for x in g['checks']])
            rows = ''.join('<li><span class="t">%s</span> <span class="tag">%s</span>%s</li>' % (
                _e(x['waypoint']), _e(x['id']), '' if not x.get('action') or x['action'] == g.get('action')
                else ' &middot; next: %s' % _e(x['action'])) for x in g['checks'])
            out.append('<li><details><summary><div class="row"><span class="t">%s</span><span class="tag">%d %s'
                       '</span></div>%s</summary><ul class="ev">%s</ul></details></li>' % (
                           _e(g['reason'][:1].upper() + g['reason'][1:]), len(g['checks']),
                           'check' if len(g['checks']) == 1 else 'checks',
                           '<div class="roll"><b>Next:</b> %s</div>' % _e(g['action']) if g.get('action') else '',
                           rows))
        out += ['</ul>', '</details></section>']
    facts = [('Profile', h.get('profile')), ('Repository', h.get('repository')), ('Commit', h.get('commit')),
             ('Check', h.get('check_id')), ('First recorded', h.get('first_checked_at')),
             ('Reading', h.get('verdict_line')), ('Machines', h.get('machines')), ('Bounds', h.get('bounds')),
             ('Engine', ('commit %s, release %s' % ((h.get('engine') or {}).get('commit'),
                                                     (h.get('engine') or {}).get('release')))
                        if (h.get('engine') or {}).get('commit') else None)]
    facts += [('Not read', '%s: %s' % (r['machine'], r['reason'])) for r in h.get('machines_refused') or ()]
    if (isinstance(t.get('formal_model'), dict) and t['formal_model'].get('state') != 'separate'
            and not (t['formal_model'].get('state') == 'upgrade' and proposed_results(pro))):
        out += _model_html(t['formal_model'])
    out += ['<section aria-labelledby="s-read"><details class="group">',
            '<summary id="s-read">What Assure read</summary>',
            '<p class="lede">%s</p>' % _e(LEDE_ROWS if t.get('note') == GOALS_FROM_ROWS else LEDE) if goals else '',
            '<b>Underlying checks before combining requirements</b>', '<p class="sum">%s</p>' % _sum(counts), '<dl class="facts">']
    out += ['<dt>%s</dt><dd>%s</dd>' % (_e(k), _e(v)) for k, v in facts if v]
    out += ['</dl>', '<p class="note">%s</p>' % _e(h.get('read')) if h.get('read') else '', '</details></section>',
            '<footer>%s</footer>' % _e(FOOTER), '</main>', '</body>', '</html>', '']
    return '\n'.join(out)


def proven(tree):
    """(X, Y): the checks that hold and every check, from the tree's own counts."""
    c = (tree or {}).get('counts') or {}
    return int(c.get('holds') or 0), int(c.get('checks') or 0)


def on_assumptions(tree):
    """N: the checks that hold on a named assumption (the tree's counts of each ASSUMED_HOLDS grade, `_counts`), for the
    comment's "Proof tree: X of Y checks hold, N on named assumptions" (the meaning reader's point 3)."""
    c = (tree or {}).get('counts') or {}
    return sum(int(c.get(g) or 0) for g in ASSUMED_HOLDS)

# execution_authorized false; hardware_authorized false; industrial_release_authorized false; release_allowed false; physical_validation false; simulation true; self_approved false.
