---
name: formalise-requirements
description: "Synthesize deterministic shadow models and formal .oppack specifications for requirements.md claims, gated fail-closed by deterministic oracles."
---

# Formalise Requirements

Use this skill to translate natural-language claims in `requirements.md` into deterministic formal models, `.oppack` specifications, and Lean 4.35.0 proofs.

## 1. Run deterministic Pass 1 first

Submit `requirements.md` and screened source files to `POST /v1/checks/{id}/formalisation?mode=shadow` (or `assure-mcp` `assure_check`). Record which claims already evaluate to `HOLDS` or `DISPROVEN` deterministically and isolate only `NOT ESTABLISHED` or drifted clauses.

## 2. Synthesize formal specs only for uncovered clauses

For each remaining `NOT ESTABLISHED` clause:

- Map the claim to an explicit canonical shadow query, general AST/CFG invariant, or `.oppack` pack rule with exact source locators.
- Never hardcode repository-specific symbol names inside general engine modules; keep target bindings in declarative specs or `.oppack` data.
- Never persist raw customer source code on disk; operate strictly in ephemeral memory or `0o700` scratch wiped on exit.

## 3. Gate every proposal with deterministic oracles (fail closed)

Every synthesized artifact must pass deterministic validation before it can produce a `HOLDS` reading:

- Shadow queries and AST/CFG provers must evaluate live against the target code (`assure.shadow_compose` / `assure.shadow_analysis`).
- `.oppack` specifications and Lean modules must pass `assure-kernel` and `lake --wfail` with zero warnings and zero `sorry`.
- Any unvalidated, malformed, or model-asserted claim is rejected fail-closed and remains `NOT ESTABLISHED`.

## 4. Hand off to continuous maintenance

Once claims are formalised and deterministically established, cache only the structured artifact keyed by content digest and hand off to the `maintain-assurance` skill.
