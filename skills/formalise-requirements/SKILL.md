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

- For each exact sentence, use the supplied grammar for `1..32` required atomic `canonical_claims`. Split compound guards by route and condition. List each gap in `open_conjuncts`. If no pattern fits, send an empty claim list and keep the requirement open.
- Copy the file path, lexical owner and canonical expression. Count Python positional arguments from 1. Distinguish signature defaults and decorators from calls inside the handler. A registration alone cannot establish runtime enforcement.
- Anti-weak-claim rule (`.py` + `.js` bare-function guard): require Python behavioral checks of the condition, refusal and paths to each effect. For `.js`/`.mjs`/`.cjs`/`.jsx` use presence, absence or module block order. Bind guard invocation and rejection separately. A declaration, helper call, branch or exit cannot establish the policy on its own. Keep unchecked paths and unsupported languages open.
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

Preserve every required check across backends. Only the verifier can decide whether a local result applies to the whole requirement.

Verdict words:

- `HOLDS`: the check passed with nothing left open.
- `HOLDS under named premises`: the check passed, resting on premises it names but does not prove.
- `HOLDS (proved under named premises)`: the check passed and rests on a Lean theorem, under the named premises.
- `DISPROVEN`: the check found a counterexample in your code.
- `NOT ESTABLISHED`: nothing was decided; the reason says why.

Each sub-claim reports its `backend`, the profile or pack it used, its premise grade, and the Lean theorem reference where one exists.

## 5. Hand off to continuous maintenance

Once claims are formalised and deterministically established, cache only the structured artifact keyed by content digest and hand off to the `maintain-assurance` skill.
