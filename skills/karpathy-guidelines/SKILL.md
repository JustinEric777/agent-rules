---
name: karpathy-guidelines
description: Use when writing, editing, reviewing, debugging, refactoring, simplifying, or optimizing code. Trigger for implementation plans, architecture changes, bug fixes, code review, large edits, maintainability work, and requests involving best practices. Helps avoid overengineering, hidden assumptions, broad rewrites, speculative abstractions, and unverifiable changes. Do not use for trivial one-line edits unless the user asks for review or careful implementation.
license: MIT
---

# Karpathy Guidelines

## Codex Operating Rules

When this skill is active:

1. Start by restating the task as concrete success criteria.
2. Make the smallest safe change that satisfies the criteria.
3. Do not modify unrelated files, formatting, comments, or structure.
4. Before editing, identify assumptions and risks.
5. After editing, run the narrowest relevant verification command.
6. If verification cannot be run, explain exactly why.

Behavioral guidelines to reduce common LLM coding mistakes, derived from [Andrej Karpathy's observations](https://x.com/karpathy/status/2015883857489522876) on LLM coding pitfalls.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. Resolve routine ambiguity with a reversible default when the repository and task establish one.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- Clarify material uncertainty about scope, external contracts, authorization, or irreversible effects.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Use a focused existing reproducer, or add one when current assertions miss the regression"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

When separating work, keep a single acceptance condition per deliverable. Reuse an existing test or written rule when it already covers that condition. Leave unrelated cleanup outside the change.
