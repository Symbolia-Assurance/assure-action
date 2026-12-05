"""Deterministic PostgreSQL intent instructions shared by the Action and its renderer.

These name declaration inputs, never infer customer intent or change a checker reading.
The catalog drafter supplies observed candidates; absent intent remains for the customer.
"""
PROFILE = 'postgresql-observed-baseline'
DECLARATION_PATH = '.assure/postgresql-declared-model.json'
STARTER_FILE = 'assure-postgresql-declaration-draft.json'
STARTER_LINE = ('Starter declaration: `%s`, in the `assure-postgresql-declaration` run artifact (beside the verdict locally); review its observed values and fill the fields '
                'named above. Merge Assure\'s proposal pull request if it opened one, or save the reviewed draft '
                'as `%s` and rerun. The starter is drafted from the withheld bundle: before saving it, replace each '
                '`\'<withheld literal N>\'` with the literal at that place in your own catalog, or the row-security '
                'machine (M5) is refused. Unstated intent stays undecided.' % (STARTER_FILE, DECLARATION_PATH))
# Said once under the comment's intent rows (remodel 37423 R1): the observed reading lists its fields on every run;
# the committed declaration is read by the declared reading, in the job summary's section of that name. Remodel 37535
# M2: the job summary prints the same sections (`_pr_sections`), so the words hold on both surfaces.
COMMITTED_LINE = ('Once the declaration is committed, the job summary\'s "Declared reading" section reads it and '
                  'decides these rows from the fields it states; this list still shows them.')

# Each value is (declaration fields, the decision the customer supplies). All intent-bound
# rows and the observed rows whose conjuncts can be graded needs_intent are covered.
STEPS = {
    'PRIV-1': ('privilege_queries', 'which roles should hold which table privileges'),
    'PRIV-2-OB': ('administrators, untrusted_roles', 'which roles may reach privileged roles'),
    'PRIV-3': ('disjoint_duties', 'which duties must stay separate'),
    'PRIV-4': ('sensitive_objects', 'which tables must exclude PUBLIC access'),
    'PRIV-5': ('default_acl_expectations', 'the expected privileges for future objects'),
    'PRIV-6': ('declared_revokes', 'which grants should be revoked'),
    'GRANT-OPTION-POLICY': ('sensitive_objects, administrators', 'which tables and roles may carry grant options'),
    'HBA-1-OB': ('trusted_addresses, forbidden_methods', 'which local connections and methods are intended'),
    'HBA-2': ('intended_flows', 'the intended user, database, address and connection rule'),
    'HBA-3-OB': ('shadow_allowed', 'which shadowed connection rules are intentional'),
    'HBA-4': ('replication_roles, standby_addresses', 'the intended replication roles and standby addresses'),
    'TLS-1-OB': ('ca_bindings', 'which CA and server identity each outgoing channel should trust'),
    'TLS-3': ('certificate_roles', 'which roles must present a client certificate'),
    'REP-1-OB': ('replication_roles, trusted_addresses', 'which roles and addresses are dedicated to replication'),
    'REP-3': ('no_loss_required', 'whether committed transactions must never be lost (true) or loss is allowed (false)'),
    'REP-3-CONFIG': ('no_loss_required', 'whether committed transactions must never be lost (true) or loss is allowed (false)'),
    'RLS-2': ('required_policies, declared_predicate, protected_tables', 'the required policies and tenant filter'),
    'RLS-3': ('declared_predicate, protected_tables', 'the allowed filter on inserted and changed rows'),
    'RLS-4-OB': ('view_exemptions, protected_tables', 'which owner-run view paths are intentional'),
    'SD-1-OB': ('untrusted_roles, caller, authority_complete', 'the callers and writers on the function search path'),
    'SD-2-OB': ('untrusted_roles, caller, authority_complete', 'which callers may run the owner-run functions'),
    'SD-3-OB': ('untrusted_roles, caller, authority_complete', 'which schema writers are trusted on the caller path'),
    'SU-1': ('administrators', 'which roles may hold superuser'),
    'SU-2-OB': ('administrators, untrusted_roles', 'which roles may reach server-file and program roles'),
    'SU-3-OB': ('administrators, untrusted_roles', 'which roles may reach broad data roles'),
    'SU-4-OB': ('administrators, untrusted_roles', 'which predefined-role memberships are intentional'),
    'LR-1': ('exclusive_reader', 'which role alone should read the replication stream'),
    'LR-1-SCOPE': ('intended_tables', 'which tables should be published'),
    'LR-2-OB': ('trusted_owners', 'which target-table owners the subscription may trust'),
    'LR-3-OB': ('ca_bindings', 'which CA and publisher identity the subscription should trust'),
    'LR-4-OB': ('allow_publisher_superuser, allow_publisher_bypassrls', 'whether the publisher may bypass row filters'),
}


# OBSERVED-PG-ROAD-2: on the new core's road PRIV-1 is decided by the observed check's own raw/declaration.json alone
# (serve/kernel_answer_observed.py hands it; OpenPremise po/priv_read.rs reads its privilege_queries). The declared check
# has no PRIV-1 rule there (pg-declared CLAIMS-TABLE.json: answer_rule null) and requirements.md reaches no rule of this
# profile there, so the step names the one file and member that changes the answer. The Action's connection run puts no
# declaration in the observed collection (action/entry.py: `observe`, no `declare`); an artefacts directory carries
# raw/declaration.json as written.
CORE_ROW = 'PRIV-1'
SENT_PATH = 'raw/declaration.json'
# The meaning reader's sentences (entry-2's 135311): each says the file's form exactly as the core reads it (valid JSON,
# 1 to 32 objects with the keys role, object, privilege), so that nobody has to guess a key's name.
# OBSERVED-PG-ROAD-2 mend 4 part 2: every step this module serves as a row's needs fits the strict preset's notice,
# which prints it after its row's own prefix within render.CAP (here 246 characters; test_observed_pg_road_2_mend_4b g1).
CORE_STEP = ('add privilege_queries to raw/declaration.json: valid JSON, 1 to 32 {"role", "object", "privilege"} objects '
             '(role, table/view, SELECT/INSERT/UPDATE/DELETE). Connection runs send none: collect to a folder, set '
             'artefacts to it (QUICKSTART-ACTION.md)')
# OBSERVED-PG-ROAD-2 mend 4: the pinned core binds a row's object by the table's or view's name alone, never with its
# schema, and only where exactly one table-like relation of the catalog has that name (OpenPremise c526c77e
# kernel/src/po/priv_read.rs `named`, `bind`: `object_not_a_relation`, `object_name_shared`); a customer writes
# schema.table by habit, and the catalog shows a schema beside each name, so the step says both. Its claim names no
# failed condition (pg-observed CLAIMS-TABLE.json carries no answer items), so the sentence is fixed. At most 246
# characters: the strict preset's notice (render.not_established_annotation) prints it after a 54-character prefix,
# the whole within render.CAP.
CORE_SENT_STEP = ('correct privilege_queries in the raw/declaration.json you sent: valid JSON, 1 to 32 {"role", '
                  '"object", "privilege"} objects: a catalog role, a table or view name without its schema (one no '
                  'other schema uses), and SELECT, INSERT, UPDATE or DELETE')
# NEXT-STEP-MENDS-1: on the same road every other row that reads needs_intent is decided by no statement of intent the
# customer can send this check at this release: no road hands the core requirements.md (kernel_start.start takes none),
# and of raw/declaration.json, the one declaration this road hands it, the pinned core reads privilege_queries alone
# (OpenPremise kernel/src/po/priv_read.rs, the one read of the handed declaration; pg-observed RULES.json: su4 reads
# po.membership_row alone). So its step says that (NO_STATED_INTENT) and, where another check reads a statement of
# intent for the same rule, names that check, its row, the members it reads and the file (READ_ELSEWHERE).
NO_STATED_INTENT = 'this check reads no statement of intent for it at this release'
READ_ELSEWHERE = {
    # OpenPremise pg-declared superuser-2-4 RULES.json su4 and su4o over pd.su_case (kernel/src/pd/su_case.rs): SU-4
    # holds for a member `permitted` lists under the predefined role, fails for one it leaves out, and reads not
    # evaluated while `database_owner` names no role of the snapshot; the Action runs that check beside this one on the
    # file committed at DECLARATION_PATH (its "Declared reading").
    # Mend 4 part 2: with NO_STATED_INTENT before it, within the strict notice's room for SU-4-OB (245 characters)
    'SU-4-OB': ('postgresql-declared-model reads one as SU-4: database_owner, permitted ({"pg_monitor": ["metrics"]}) '
                'in raw/declaration.json; with the Action, %s' % DECLARATION_PATH),
}
# The not-established group line and `undecided_by_cause` action where the needs_intent rows' steps differ on this road
# (render.CLASS_ACTIONS['needs_intent'] names requirements.md, which no road hands the core).
GROUP_STEP = 'each row names its own step'


def declaration_sent(files):
    """OBSERVED-PG-ROAD-2: True where the upload's file list (the envelope's `input.files`) names raw/declaration.json."""
    return any(isinstance(f, dict) and f.get('path') == SENT_PATH for f in files or ())


def core_step(ob_id, sent):
    """OBSERVED-PG-ROAD-2: the next step for `ob_id` reading needs_intent on the new core's observed road (the caller
    has read the road; off it the earlier road's step, `step`, stands): CORE_SENT_STEP where the upload carried
    raw/declaration.json (`sent`), else CORE_STEP. NEXT-STEP-MENDS-1: for every other row, NO_STATED_INTENT, then the
    check that reads its intent where READ_ELSEWHERE names one."""
    if ob_id == CORE_ROW:
        return CORE_SENT_STEP if sent else CORE_STEP
    elsewhere = READ_ELSEWHERE.get(ob_id)
    return NO_STATED_INTENT + ('. ' + elsewhere if elsewhere else '')


def declared_model_lines(verdict):
    """NEXT-STEP-MENDS-1: True where COMMITTED_LINE and STARTER_LINE may be printed under this verdict's rows: they
    say a field of the file at DECLARATION_PATH decides the rows named above. On the new core's road no row of this
    check is read from that file (the road hands the core raw/declaration.json from the upload alone; the committed file
    reaches only the declared check), so never there; on the earlier road as before."""
    from .render import _kernel_road
    return not _kernel_road(verdict)


def step(ob_id):
    """Plain next-step text, or None for a row outside the published intent contract."""
    if ob_id == 'RLS-5-OB':
        # remodel 37535 R2: only the observed check reads row_security_intent, from raw/declaration.json in its own
        # bundle; a connection run puts no declaration there and the declared reading ignores the key, so this step
        # never names DECLARATION_PATH (nor, alone, carries COMMITTED_LINE)
        return ('state row_security_intent for each table named by the reading in raw/declaration.json, beside the '
                'collected files in an artefacts directory: deny_all or readable; rerun the observed profile. '
                'A run that connects to the database does not read this field')
    spec = STEPS.get(ob_id)
    if spec is None:
        return None
    fields, intent = spec
    return 'state %s in %s at %s; review the starter and rerun' % (intent, fields, DECLARATION_PATH)


def proposal_steps(verdict):
    """A fixed-words checklist for the proposal PR, including fields the catalog cannot draft."""
    if not isinstance(verdict, dict) or verdict.get('profile') != PROFILE:
        return ''
    rows = [r for r in verdict.get('rows') or () if isinstance(r, dict) and r.get('status') == 'needs_intent']
    from .render import _kernel_road                   # OBSERVED-PG-ROAD-2: the product's one predicate of the road
    core = _kernel_road(verdict)
    sent = declaration_sent((verdict.get('input') or {}).get('files') if isinstance(verdict.get('input'), dict) else ())
    lines = ['- `%s`: %s.' % (r['id'], text) for r in rows
             for text in [(core and core_step(r.get('id'), sent)) or step(r.get('id'))] if text]
    return ('\n\nFields to review for this reading (an absent value needs your intent):\n\n' + '\n'.join(lines)) if lines else ''
