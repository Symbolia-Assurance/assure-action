---
name: formalise-requirements
description: "Synthesize deterministic shadow models and formal .oppack specifications for requirements.md claims, gated fail-closed by deterministic oracles."
---

# Formalise Requirements

Use this skill to translate natural-language claims in `requirements.md` into deterministic formal models, `.oppack` specifications, and Lean 4.35.0 proofs.

## 1. Run deterministic Pass 1 first

Submit `requirements.md` and screened source files to `POST /v1/checks/{id}/formalisation?mode=shadow` (or `assure-mcp` `assure_check`). Record which claims already evaluate to `HOLDS` or `DISPROVEN` deterministically and isolate only `NOT ESTABLISHED` or drifted clauses.

## 2. Synthesize formal specs only for uncovered clauses

Use high reasoning for a cold start. Decompile tests in bounded directory chunks covering the whole test tree. Recheck oracle rejections. For cached maintenance use medium reasoning and reuse verified results.

For each remaining `NOT ESTABLISHED` clause:

- Map each bullet to `1..32` atomic canonical shadow queries (`canonical_claims: [...]`, decomposing compound, multi-route, multi-constant, and guard-list bullets into behavioral Python CFG/branch/integer-literal/refusal/precedence claims or JS behavioral claims instead of omitting them), general AST/CFG invariants, or `.oppack` pack rules with exact source locators. Every verified atomic sub-claim is gated fail-closed (`HOLDS` iff `>=1` sub-claim holds and `0` are disproven; `DISPROVEN` if any sub-claim is disproven).
- Respect language oracle boundaries: use multi-language behavioral fact patterns (`Every call ... is preceded ...`, `No ... exists`, `A call/branch named ... exists [under <owner>]`, `route`, `dispatcher`, `import`, package manifest dependencies) for `.js`/`.mjs`/`.cjs`/`.jsx` files and Python AST/CFG/bytecode patterns only for `.py` files.
- Anti-weak-claim rule (`.py` + `.js` bare-function guard): on `.py` guard/auth/limit/isolation bullets, never downgrade to bare existence (`.get()` or standalone call) — use behavioral CFG guard, cut, conditional rejection, ordering, dataflow, or bound patterns. On `.js`/`.mjs`/`.cjs`/`.jsx`/`.ts`/`.tsx` auth/role/expiry/redaction/limit/credit/crypto bullets, bare function/class existence, `ReturnStatement` exits, and bare calls to non-enforcing local helpers or factories (no branch or `ThrowStatement`) are rejected alone; pair calls with `IfStatement`, `ThrowStatement`, external calls, `is preceded in the same block`, or `No ... exists`.
- Never hardcode repository-specific symbol names inside general engine modules; keep target bindings in declarative specs or `.oppack` data.
- Never persist raw customer source code on disk; operate strictly in ephemeral memory or `0o700` scratch wiped on exit.

## 3. Gate every proposal with deterministic oracles (fail closed)

Every synthesized artifact must pass deterministic validation before it can produce a `HOLDS` reading:

- Shadow queries and AST/CFG provers must evaluate live against the target code (`assure.shadow_compose` / `assure.shadow_analysis`).
- `.oppack` specifications and Lean modules must pass `assure-kernel` and `lake --wfail` with zero warnings and zero `sorry`.
- Any unvalidated, malformed, or model-asserted claim is rejected fail-closed and remains `NOT ESTABLISHED`.

## 4. Three backends can decide one bullet

A bullet in `requirements.md` can be decided by any mix of three backends. The model only proposes which ones apply; a program decides every verdict.

- `shadow_analysis` checks claims about your own code: functions, routes, constants, guards and call order.
- `assure_kernel` runs the pinned Assure kernel. It checks post-quantum cryptography and transport settings, and framework access-control rules when your repository commits a declaration file.
- `oppack_local` runs a rule pack your repository carries as a `<slug>.oppack` folder. It is checked only where the pack toolchain is installed; elsewhere the bullet reads `NOT ESTABLISHED` and the reason says so.

A bullet may use more than one backend. If any result is `DISPROVEN`, the bullet is `DISPROVEN`; if no result decides, it is `NOT ESTABLISHED`.

Verdict words:

- `HOLDS`: the check passed with nothing left open.
- `HOLDS under named premises`: the check passed, resting on premises it names but does not prove.
- `HOLDS (proved under named premises)`: the check passed and rests on a Lean theorem, under the named premises.
- `DISPROVEN`: the check found a counterexample in your code.
- `NOT ESTABLISHED`: nothing was decided; the reason says why.

Each sub-claim reports its `backend`, the profile or pack it used, its premise grade, and the Lean theorem reference where one exists.

## 5. Hand off to continuous maintenance

Once claims are formalised and deterministically established, cache only the structured artifact keyed by content digest and hand off to the `maintain-assurance` skill.
